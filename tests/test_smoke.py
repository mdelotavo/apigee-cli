import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock, patch

from requests import HTTPError, Request

from tools import smoke


def response(data):
    result = Mock(text=json.dumps(data))
    result.json.return_value = data
    return result


class SmokeTests(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.session = smoke.Session("company", "test", self.root)
        self.session.authentication = Mock()
        for group in smoke.CONFIGS + smoke.BUNDLES + ("virtualhosts", "backups"):
            for command in getattr(smoke.cli, group).commands.values():
                for param in command.params:
                    if param.name in ("username", "password"):
                        edit = patch.object(param, "default", "dummy")
                        edit.start()
                        self.addCleanup(edit.stop)
        for target in ["requests.sessions.Session.request", "http.client.HTTPSConnection.request"]:
            block = patch(target, side_effect=AssertionError("unexpected network access"))
            block.start()
            self.addCleanup(block.stop)

    def bundle(self, group):
        archive = self.root / (group + ".zip")
        kind, folder = ("APIProxy", "apiproxy") if group == "apis" else ("SharedFlowBundle", "sharedflowbundle")
        with zipfile.ZipFile(archive, "w") as out:
            out.writestr(f"{folder}/original.xml", f'<{kind} name="original"><Policies>secret</Policies></{kind}>')
            out.writestr(f"{folder}/policies/danger.xml", "danger")
            out.writestr(f"{folder}/targets/backend.xml", "https://live.example.org/")
        return archive

    def test_selection_only_accepts_inventory_indexes(self):
        with patch("builtins.input", side_effect=["0", "-1", "3", "other", "2,1,2"]):
            self.assertEqual(smoke.choose("names", ["alpha", "beta"], True), ["beta", "alpha"])
        for name in ("../other", "x?name=other", "x/other", "%2f", "-o"):
            with self.assertRaises(ValueError):
                smoke.identifier(name)

    @patch("tools.smoke.os.umask")
    @patch("tools.smoke.auth.set_authentication_headers")
    @patch("tools.smoke.request.APIGEE_QUERY_PARAMETERS", None)
    @patch("builtins.input", side_effect=["4", "2"])
    @patch("apigee.request.request")
    def test_default_run_only_reads_selected_cache(self, send, prompt, authenticate, umask):
        send.side_effect = [response(["alpha", "beta"]), response({"name": "beta"})]
        args = ["smoke.py", "-o", "company", "-e", "test", "--output", str(self.root)]
        with patch.object(smoke.sys, "argv", args):
            self.assertEqual(smoke.main(), 0)
        self.assertEqual([call[0][0] for call in send.call_args_list], ["get", "get"])
        self.assertTrue(send.call_args[0][1].endswith("/test/caches/beta"))
        self.assertEqual(len(list(self.root.glob("*/caches/beta/original.json"))), 1)

    @patch("apigee.request.request")
    @patch("click.confirm", side_effect=[True, False])
    @patch("builtins.input", return_value="1")
    def test_selected_proxy_download_only_uses_get(self, prompt, confirm, send):
        bundle = response({})
        bundle.content = self.bundle("apis").read_bytes()
        send.side_effect = [response({"name": "original"}), response(["2", "5"]), bundle, bundle]
        path = self.session.download("apis", "original")
        self.assertEqual(path.name, "revision-5.zip")
        self.assertEqual(path.read_bytes(), bundle.content)
        self.assertTrue((path.parent / "pull/original/apiproxy/original.xml").exists())
        self.assertEqual([call[0][0] for call in send.call_args_list], ["get"] * 4)

    def test_sanitized_bundles_have_no_original_logic(self):
        for group in smoke.BUNDLES:
            original = self.bundle(group)
            before = original.read_bytes()
            path = self.root / group
            smoke.safe_bundle(group, original, "unique", path, "secure")
            if group == "apis":
                content = "".join(p.read_text() for p in path.rglob("*.xml"))
                self.assertIn("<BasePath>/unique</BasePath>", content)
                self.assertIn("<StatusCode>404</StatusCode>", content)
                self.assertNotIn("TargetEndpoint", content)
            else:
                with zipfile.ZipFile(path) as archive:
                    content = "".join(archive.read(item).decode() for item in archive.namelist())
            for forbidden in ["danger", "original", "secret", "live.example.org"]:
                self.assertNotIn(forbidden, content)
            self.assertEqual(original.read_bytes(), before)

    @patch("apigee.request.post")
    def test_shared_flow_upload_boundary_matches_body(self, post):

        def prepare(url, auth, **kwargs):
            upload = Request("POST", url, **kwargs).prepare()
            boundary = upload.headers["Content-Type"].split("boundary=")[1]
            self.assertTrue(upload.body.startswith(b"--" + boundary.encode()))
            return response({"revision": "1"})

        post.side_effect = prepare
        self.session.run("sharedflows", "import", "-n", "test", "-f", self.bundle("sharedflows"))

    @patch("apigee.request.request")
    def test_decline_collision_and_permission_error_never_write(self, send):
        trial = smoke.Trial(self.session, "caches")
        with patch("builtins.input", return_value="company/prod"):
            trial.exercise({"name": "original"})
        send.assert_not_called()
        with patch("builtins.input", return_value="company/test"):
            send.return_value = response([trial.name])
            with self.assertRaises(RuntimeError):
                trial.exercise({})
            send.side_effect = [response([]), HTTPError(response=Mock(status_code=403))]
            with self.assertRaises(HTTPError):
                trial.exercise({})
        self.assertTrue(all(call[0][0] == "get" for call in send.call_args_list))

    @patch("builtins.input", return_value="company/test")
    @patch("apigee.request.request")
    def test_config_writes_only_use_owned_names_and_dummy_values(self, send, prompt):
        original = {"name": "original", "entry": [{"name": "private", "value": "sensitive"}], "port": 443, "host": "live.example.org"}
        for group in smoke.CONFIGS:
            with self.subTest(group=group):
                trial = smoke.Trial(self.session, group)
                created = response(smoke.config_copy(group, original, trial.name))
                send.reset_mock()
                send.side_effect = [response(["original"]), HTTPError(response=Mock(status_code=404)), created, created, created, created, created, created]
                trial.exercise(original)
                calls = send.call_args_list
                self.assertEqual(calls[2][1]["json"]["name"], trial.name)
                self.assertEqual(calls[-1][0][0], "delete")
                self.assertTrue(calls[-1][0][1].endswith("/" + trial.name))
                for secret in ("original", "sensitive", "private", "live.example.org"):
                    self.assertNotIn(secret, str(calls))
                self.assertFalse(self.session.failures)

    @patch("builtins.input", return_value="company/test")
    @patch("apigee.request.request")
    def test_failed_create_never_deletes_and_interrupted_push_cleans_up(self, send, prompt):
        for created in [False, True]:
            trial = smoke.Trial(self.session, "caches")
            send.reset_mock()
            preflight = [response([]), HTTPError(response=Mock(status_code=404))]
            if created:
                send.side_effect = preflight + [response({}), KeyboardInterrupt(), response({})]
                with self.assertRaises(KeyboardInterrupt):
                    trial.exercise({})
            else:
                send.side_effect = preflight + [HTTPError(response=Mock(status_code=409))]
                with self.assertRaises(HTTPError):
                    trial.exercise({})
            deletes = [c for c in send.call_args_list if c[0][0] == "delete"]
            self.assertEqual(len(deletes), int(created))

    @patch("builtins.input", return_value="company/test")
    @patch("apigee.request.request")
    def test_shared_flow_import_clean_and_cleanup(self, send, prompt):
        trial = smoke.Trial(self.session, "sharedflows")
        deployed = response({"environment": [{"name": "test", "revision": [{"name": "2"}]}]})
        both = response(["1", "2"])
        send.side_effect = [
          response([]),
          HTTPError(response=Mock(status_code=404)),
          response({"revision": "1"}),
          response(["1"]),
          response(["1"]),
          response({"revision": "2"}),
          response({}),
          deployed,
          both,
          deployed,
          both,
          deployed,
          both,
          response({}),
          response(["2"]),
          response(["2"]),
          response({}),
          response({}),
        ]
        trial.exercise(self.bundle("sharedflows"))
        self.assertFalse(self.session.failures)
        deletes = [c[0][1].split(trial.name)[1] for c in send.call_args_list if c[0][0] == "delete"]
        self.assertEqual(deletes, ["/revisions/1", "/revisions/2/deployments", ""])

    @patch("builtins.input", side_effect=["1", "company/test"])
    @patch("apigee.request.request")
    @patch("apigee.apis.deploy.httpCall")
    def test_proxy_deploy_and_clean_target_only_disposable_proxy(self, http, send, prompt):
        trial = smoke.Trial(self.session, "apis")
        deployed = response({"environment": [{"name": "test", "revision": [{"name": "2"}]}]})
        both = response(["1", "2"])
        send.side_effect = [
          response(["secure"]),
          response(["original"]),
          HTTPError(response=Mock(status_code=404)),
          response(["1"]),
          both,
          deployed,
          both,
          deployed,
          both,
          response({}),
          response(["2"]),
          response(["2"]),
          response({}),
          response({}),
        ]
        status = io.BytesIO(b'<Environment name="test"><Revision name="2"><State>deployed</State></Revision></Environment>')
        status.status = 200
        http.side_effect = [
          Mock(status=201, read=lambda: b'{"revision":"1"}'),
          Mock(status=404),
          Mock(status=201, read=lambda: b'{"revision":"2"}'),
          Mock(status=200), status
        ]
        trial.exercise(self.bundle("apis"))
        self.assertFalse(self.session.failures)
        for call in http.call_args_list:
            self.assertIn(trial.name, call[0][1])
        for call in send.call_args_list:
            if call[0][0] != "get":
                self.assertIn(trial.name, call[0][1])
        self.assertTrue(send.call_args[0][1].endswith("/apis/" + trial.name))

    @patch("builtins.input", return_value="company/test")
    @patch("apigee.request.request")
    def test_cleanup_failure_is_recorded(self, send, prompt):
        trial = smoke.Trial(self.session, "targetservers")
        result = response({"name": trial.name})
        send.side_effect = [response([]), HTTPError(response=Mock(status_code=404)), result, result, result, result, HTTPError(response=Mock(status_code=403))]
        trial.exercise({"port": 443})
        self.assertIn(trial.name, self.session.failures[0])
        self.assertIn("cleanup failed", (self.root / "resources.log").read_text())

    def test_unexpected_clean_preview_blocks_delete(self):
        trial = smoke.Trial(self.session, "sharedflows")
        with patch.object(self.session, "revisions", side_effect=[[1], [2, 1]]), \
             patch.object(self.session, "run", return_value="Undeployed revisions to be deleted: [1, 2]") as run:
            with self.assertRaisesRegex(RuntimeError, "preview"):
                trial.deploy()
            self.assertEqual(run.call_args[0][-1], "--dry-run")

    @patch("builtins.input", return_value="1,2")
    @patch("click.confirm", return_value=False)
    @patch("apigee.backups.commands._take_snapshot")
    def test_backup_scope(self, snapshot, confirm, prompt):
        self.session.backup()
        options = snapshot.call_args[1]
        self.assertEqual(options["environments"], ("test", ))
        self.assertEqual(set(options["apis"]), set(sorted(smoke.APIGEE_API_CHOICES)[:2]))
        self.assertEqual(options["org"], "company")
