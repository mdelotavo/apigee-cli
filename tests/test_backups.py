import asyncio
import io
import json
import sys
import zipfile
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from requests import HTTPError

from apigee.auth import generate_authentication
from apigee.backups.backups import Backups
from apigee.backups.config import BackupConfig, get_global_semaphore, set_global_semaphore
from apigee.backups.pagination import PaginationError, all_names, complete_kvm
from apigee.backups.registry import RESOURCE_REGISTRY
from apigee.backups.runner import BackupRunner
from apigee.types import APIGEE_API_CHOICES, empty_snapshot


BACKUP_MODES = ("sync", "async") if sys.version_info >= (3, 10) else ("sync",)
requires_async = unittest.skipUnless("async" in BACKUP_MODES, "Async backups require Python 3.10+")


class BackupTests(unittest.TestCase):

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(set_global_semaphore, get_global_semaphore())
        self.config = BackupConfig({"apis"}, generate_authentication(), ["test"], "org", None, temp.name, snapshot_data=empty_snapshot())

    def test_each_resource_persists_its_snapshot(self):
        self.assertEqual(set(RESOURCE_REGISTRY), APIGEE_API_CHOICES)
        for name, handler in RESOURCE_REGISTRY.items():
            with self.subTest(resource=name):
                data = ["item"] if isinstance(getattr(empty_snapshot(), name), list) else {"test": ["item"]}
                resource = handler(self.config)
                resource.save_snapshot(data)
                self.assertEqual(getattr(self.config.snapshot_data, name), data)
                files = list(resource.full_path("snapshots/" + name).rglob("*.json"))
                self.assertEqual(len(files), 1)
                self.assertIn(json.loads(files[0].read_text()), (data, ["item"]))

    @patch("apigee.backups.resources.apis.Apis")
    @requires_async
    def test_snapshot_continues_after_failed_proxy(self, client):
        client.return_value.list_api_proxies.return_value = ["broken"]
        client.return_value.get_api_proxy.side_effect = ValueError("invalid")
        asyncio.run(BackupRunner(self.config).run())
        self.assertEqual(self.config.snapshot_data.apis, {"broken": {}})

    @patch("apigee.backups.runner.console.echo")
    @requires_async
    def test_empty_and_unknown_selections(self, echo):
        self.config.api_choices.clear()
        asyncio.run(BackupRunner(self.config).run())
        echo.assert_called_once_with("No resources selected.")
        self.config.api_choices.add("missing")
        asyncio.run(BackupRunner(self.config).run())
        echo.assert_any_call("[WARN] No handler for missing")

    @patch("apigee.backups.base.console.echo")
    @patch("apigee.request.get")
    @requires_async
    def test_all_resources_handle_empty_inventory(self, get, echo):
        get.return_value.json.return_value = []
        self.config.api_choices = set(RESOURCE_REGISTRY)
        asyncio.run(BackupRunner(self.config).run())
        self.assertFalse([call for call in echo.call_args_list if "[ERROR]" in str(call)])
        self.assertEqual(self.config.total_items, 0)
        self.assertEqual(self.config.snapshot_data.caches, {"test": []})

    def test_default_snapshots_are_independent(self):

        def config():
            return BackupConfig(set(), generate_authentication(), [], "org", None, self.config.working_directory)

        first, second = config(), config()
        first.snapshot_data.apis["demo"] = {}
        self.assertEqual(second.snapshot_data.apis, {})

    @patch("apigee.request.get")
    def test_sync_and_async_download_all_resource_types(self, get):
        bundle = io.BytesIO()
        with zipfile.ZipFile(bundle, "w") as archive:
            archive.writestr("apiproxy/demo.xml", "<APIProxy/>")

        def response(url, *args, **kwargs):
            result = Mock(content=bundle.getvalue(), text='{"name":"demo"}')
            if url.endswith("/permissions"):
                result.json.return_value = {"resourcePermission": []}
            elif url.endswith("/apis/demo"):
                result.json.return_value = {"revision": ["1"]}
            else:
                result.json.return_value = ["demo"]
            return result

        get.side_effect = response
        for mode in BACKUP_MODES:
            with self.subTest(mode=mode):
                cfg = BackupConfig(APIGEE_API_CHOICES, generate_authentication(), ["test"], mode, None, self.config.working_directory)
                if mode == "sync":
                    Backups(cfg).run()
                    self.assertEqual(cfg.snapshot_size, 8)
                else:
                    asyncio.run(BackupRunner(cfg).run())
                    self.assertEqual(cfg.completed, 8)
                for resource in APIGEE_API_CHOICES:
                    files = list((cfg.working_org_directory / resource).rglob("*.*"))
                    self.assertTrue(files, resource)
                self.assertEqual((cfg.working_org_directory / "apis/demo/1/apiproxy/demo.xml").read_text(), "<APIProxy/>")
                self.assertFalse(list(cfg.working_org_directory.rglob("*.zip")))

    @patch("apigee.request.get")
    def test_missing_cache_is_logged_and_remaining_downloads_continue(self, get):
        self.config.api_choices = {"caches"}
        for mode in BACKUP_MODES:
            self.config.working_org_directory = self.config.working_org_directory / mode
            missing = HTTPError(response=Mock(status_code=404))
            inventory = Mock()
            inventory.json.return_value = ["missing", "bad", "ok"]

            def lookup(url, *args, **kwargs):
                if url.endswith("/missing"):
                    raise missing
                if url.endswith("/bad"):
                    raise ValueError("invalid")
                if url.endswith("/ok"):
                    return Mock(text="saved")
                return inventory

            get.side_effect = lookup
            with self.assertLogs(level="WARNING") as logs:
                if mode == "sync":
                    Backups(self.config).run()
                else:
                    asyncio.run(BackupRunner(self.config).run())
            self.assertIn("404", logs.output[0])
            self.assertEqual((self.config.working_org_directory / "caches/test/ok.json").read_text().strip(), "saved")

    @patch("apigee.request.get")
    def test_paged_backups_in_both_modes(self, get):
        first = [f"a{i:03}" for i in range(100)]
        entries = [{"name": f"k{i:04}", "value": str(i)} for i in range(1000)]

        def response(url, *args, params=None, **kwargs):
            if url.endswith(("/apiproducts", "/developers", "/apps")):
                if url.endswith("/apps") and "/developers/zdev/" not in url:
                    data = []
                else:
                    cursor = params["startKey"]
                    last = "zdev" if url.endswith("/developers") else "zitem"
                    data = first if not cursor else [cursor, last]
            elif url.endswith("/keyvaluemaps"):
                data = ["zmap"]
            elif url.endswith("/keyvaluemaps/zmap"):
                data = {"name": "zmap", "entry": entries, "encrypted": False}
            elif url.endswith("/keys"):
                names = [e["name"] for e in entries] + ["extra key"]
                start = names.index(params["startkey"]) if params["startkey"] else 0
                data = names[start:start + params["count"]]
            elif url.endswith("/entries/extra%20key"):
                data = {"name": "extra key", "value": "last"}
            else:
                data = {"name": url.split("/")[-1]}
            result = Mock(text=json.dumps(data))
            result.json.return_value = data
            return result

        get.side_effect = response
        for mode in BACKUP_MODES:
            with self.subTest(mode=mode):
                cfg = BackupConfig({"developers", "apps", "apiproducts", "keyvaluemaps"}, generate_authentication(), ["test"], mode, "z",
                                   self.config.working_directory)
                if mode == "sync":
                    Backups(cfg).run()
                else:
                    asyncio.run(BackupRunner(cfg).run())
                self.assertEqual(cfg.snapshot_data.developers, ["zdev"])
                self.assertEqual(cfg.snapshot_data.apiproducts, ["zitem"])
                self.assertEqual(cfg.snapshot_data.apps, {"zdev": ["zitem"]})
                self.assertTrue((cfg.working_org_directory / "apps/zdev/zitem.json").exists())
                data = json.loads((cfg.working_org_directory / "keyvaluemaps/test/zmap.json").read_text())
                self.assertEqual(len(data["entry"]), 1001)
                self.assertEqual(data["entry"][-1]["value"], "last")
                self.assertFalse(data["encrypted"])
                self.assertTrue(
                  all(c.kwargs["params"]["count"] == 100 for c in get.call_args_list if c.args[0].endswith(("/apps", "/developers", "/apiproducts")))
                )

    def test_exact_page_boundary_includes_last_name_only_once(self):
        fetch = Mock(side_effect=[["a", "b"], ["b"]])
        self.assertEqual(all_names(fetch, count=2), ["a", "b"])
        fetch.assert_called_with(count=2, startkey="b")

    def test_repeated_page_aborts_backup(self):
        fetch = Mock(return_value=["a", "b"])
        with self.assertRaisesRegex(PaginationError, "did not advance"):
            all_names(fetch, count=2)
        self.assertEqual(fetch.call_count, 2)

    def test_failure_listing_large_map_keys_is_reported(self):
        client = Mock()
        client.get_keyvaluemap.return_value.text = json.dumps({"entry": [{"name": str(i)} for i in range(1000)]})
        client.list_keys.side_effect = HTTPError()
        with self.assertRaisesRegex(PaginationError, "Backup incomplete"):
            complete_kvm(client, "test")
        client.get_key.assert_not_called()

    @patch("apigee.request.get")
    @requires_async
    def test_async_user_role_files_match_sync_bytes(self, get):
        def response(url, *args, **kwargs):
            data = {
              "userroles": ["reader"],
              "users": ["alice@example.org", "bob@example.org"],
              "permissions": {"resourcePermission": [{"path": "/apis", "permissions": ["put", "get"]}]},
            }
            result = Mock()
            result.json.return_value = data[url.rsplit("/", 1)[-1]]
            return result

        get.side_effect = response
        self.config.api_choices = {"userroles"}
        Backups(self.config).run()
        sync = self.config.working_org_directory
        self.config.working_org_directory = sync / "async"
        asyncio.run(BackupRunner(self.config).run())

        for filename in ("users.json", "resource_permissions.json"):
            with self.subTest(filename=filename):
                path = f"userroles/reader/{filename}"
                self.assertEqual((sync / path).read_bytes(), (self.config.working_org_directory / path).read_bytes())
