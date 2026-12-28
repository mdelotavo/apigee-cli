import io
import json
import os
import shlex
import sys
import unittest
import zipfile
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import click
from click.testing import CliRunner
from requests import HTTPError

from apigee import __main__ as main
from apigee import APIGEE_ADMIN_API_URL


@contextmanager
def temporary_working_directory():
    original = Path.cwd()
    with TemporaryDirectory() as directory:
        os.chdir(directory)
        try:
            yield
        finally:
            os.chdir(original)


class CommandTests(unittest.TestCase):
    credentials = ["-u", "tester", "-p", "dummy", "-o", "org"]

    def setUp(self):
        self.runner = CliRunner()
        network = patch("requests.sessions.Session.request", side_effect=AssertionError("unexpected network request"))
        network.start()
        self.addCleanup(network.stop)

    def test_help_for_each_builtin_and_subcommand(self):
        for group in vars(main).values():
            if not isinstance(group, click.Command) or group is main.cli:
                continue
            for args in [[]] + [[name] for name in getattr(group, "commands", {})]:
                with self.subTest(group=group.name, args=args):
                    result = self.runner.invoke(group, args + ["--help"])
                    self.assertEqual(result.exit_code, 0, result.exception)
                    self.assertIn("Usage:", result.output)
                    command = group.commands[args[0]] if args else group
                    self.assertTrue(command.help)
                    for param in command.params:
                        if isinstance(param, click.Option) and not param.hidden:
                            self.assertTrue(param.help, param.name)

    def test_deploy_help_distinguishes_sources(self):
        for group, expected in [(main.apis, ["apiproxy/", "directory"]), (main.sharedflows, ["ZIP", "revision"])]:
            result = self.runner.invoke(group, ["deploy", "--help"])
            for text in expected:
                self.assertIn(text, result.output)

    @patch("apigee.request.post")
    def test_role_permissions_endpoint_and_payload(self, post):
        args = ["add-permissions", "-n", "reader", "-b", '{"resourcePermission": []}']
        result = self.runner.invoke(main.userroles, args + self.credentials)
        self.assertEqual(result.exit_code, 0, result.exception)
        args, kwargs = post.call_args
        self.assertEqual(args[0], APIGEE_ADMIN_API_URL + "/v1/organizations/org/userroles/reader/permissions")
        self.assertEqual(kwargs["json"], {"resourcePermission": []})

    @patch("apigee.apis.deploy.httpCall")
    def test_proxy_import_builds_zip_and_excludes_backup_files(self, call):
        call.return_value.status = 201
        call.return_value.read.return_value = b'{"revision":"2"}'
        with temporary_working_directory():
            Path("bundle/apiproxy").mkdir(parents=True)
            Path("bundle/apiproxy/api.xml").write_text("proxy")
            Path("bundle/apiproxy/api.xml~").touch()
            args = ["deploy", "-e", "test", "-n", "api", "-d", "bundle", "--import-only"]
            result = self.runner.invoke(main.apis, args + self.credentials)
            self.assertEqual(result.exit_code, 0, result.exception)
            self.assertEqual([entry[0][0] for entry in call.call_args_list], ["POST", "GET"])
            with zipfile.ZipFile(io.BytesIO(call.call_args_list[0][0][3])) as archive:
                self.assertEqual(archive.namelist(), ["apiproxy/api.xml"])
                self.assertEqual(archive.read("apiproxy/api.xml"), b"proxy")

    @patch("apigee.sharedflows.commands._client")
    def test_deployment_sources(self, client):
        args = ["deploy", "-e", "test", "-n", "demo"] + self.credentials
        with TemporaryDirectory() as folder:
            bundle = Path(folder) / "flow.zip"
            bundle.touch()
            file = ["-f", str(bundle)]
            for extra in [[], file + ["-r", "3"], ["-r", "bad"], ["-f", folder]]:
                self.assertEqual(self.runner.invoke(main.sharedflows, args + extra).exit_code, 2)
            self.assertEqual(self.runner.invoke(main.apis, args + ["-d", str(bundle)]).exit_code, 2)
            client.assert_not_called()
            for extra, rev, source in [(file, None, str(bundle)), (["-r", "3"], 3, None)]:
                result = self.runner.invoke(main.sharedflows, args + extra)
                self.assertEqual(result.exit_code, 0, result.exception)
                client.return_value.deploy.assert_called_with("test", "demo", rev, override=False, delay=0, file=source)

    @patch("apigee.request.get")
    def test_resource_listing_routes(self, get):
        get.return_value.json.return_value = ["demo"]
        for group in [
          main.apis, main.apiproducts, main.sharedflows, main.developers, main.userroles, main.caches, main.keyvaluemaps, main.targetservers, main.keystores,
          main.references, main.virtualhosts
        ]:
            with self.subTest(resource=group.name):
                scoped = group in [main.caches, main.keyvaluemaps, main.targetservers, main.keystores, main.references, main.virtualhosts]
                args = ["list"] + self.credentials + (["-e", "test"] if scoped else [])
                result = self.runner.invoke(group, args)
                self.assertEqual(result.exit_code, 0, result.exception or result.output)
                base = "/v1/o/org/" if group in [main.keystores, main.virtualhosts] else "/v1/organizations/org/"
                path = base + ("environments/test/" if scoped else "") + group.name
                self.assertEqual(get.call_args[0][0], APIGEE_ADMIN_API_URL + path)

    @patch("apigee.request.request")
    def test_management_commands_use_expected_http_methods(self, send):
        # Exercise the real Click callbacks and clients up to the transport boundary.
        routes = {
          main.apiproducts: "post:create delete:delete get:get put:update",
          main.apis: "delete:delete-revision post:deploy-revision delete:delete get:get get:list-revisions delete:undeploy-revision post:force-undeploy-revision",
          main.apps: (
            "post:create delete:delete post,delete,get:create-empty get:get get:list-org-apps get:get-org-app get:list "
            "delete:delete-creds post:approve-creds post:revoke-creds post:create-creds"
          ),
          main.caches: "post:clear post:clear-entry post:create get:get put:update delete:delete",
          main.deployments: "get:get get:get-shared-flow",
          main.developers: (
            "post:create delete:delete get:get get:get-by-app post:set-status put:update "
            "post:update-attr delete:delete-attr get:get-attrs post:update-all-attrs"
          ),
          main.keystores: "get:get get:list-certs get:get-cert get:list-aliases get:get-alias get:export get:export-alias",
          main.keyvaluemaps: "post:create delete:delete get:get post:update post:create-entry post:update-entry delete:delete-entry get:list-keys get:get-value",
          main.maskconfigs: "post:create-api delete:delete-api get:get-api get:list-api get:list",
          main.permissions: "post:create get:get",
          main.references: "get:get",
          main.sharedflows: "get:get get:revisions get:deployments delete:undeploy get:flowhook",
          main.targetservers: "post:create delete:delete get:get put:update",
          main.userroles: (
            "post:create delete:delete get:get post:add-user delete:remove-user get:get-users "
            "get:verify-membership get:get-permissions get:list-permissions delete:delete-permission "
            "delete:delete-resource get:verify-permission"
          ),
          main.virtualhosts: "get:get",
        }
        send.return_value.json.return_value = {"credentials": [{"consumerKey": "key"}]}
        for group, cases in routes.items():
            for case in cases.split():
                method, name = case.split(":")
                with self.subTest(group=group.name, command=name):
                    send.reset_mock()
                    args = [name] + self.credentials
                    for param in group.commands[name].params:
                        if not param.required or param.name in ("username", "password", "org"):
                            continue
                        value = {"body": "{}", "revision_number": "2", "environment": "test"}.get(param.name, "demo")
                        if isinstance(param.type, click.Choice):
                            value = param.type.choices[0]
                        if isinstance(param, click.Option):
                            args.append(param.opts[0])
                        args.append(value)
                    result = self.runner.invoke(group, args)
                    label = f"{group.name} {name}"
                    self.assertEqual(result.exit_code, 0, f"{label} {result.exception} {result.output}")
                    self.assertTrue(send.called, label)
                    self.assertEqual([call[0][0] for call in send.call_args_list], method.split(","), label)
                    self.assertIn("/org/", send.call_args[0][1], label)

    @patch("apigee.apis.deploy.httpCall")
    @patch("apigee.request.request")
    def test_readme_management_examples(self, send, http):
        readme = (Path(__file__).parents[1] / "README.md").read_text(encoding="utf-8")
        section = readme.split("Management examples", 1)[1].split("Troubleshooting", 1)[0]
        examples = [shlex.split(line) for line in section.splitlines() if line.startswith("    apigee ")]
        self.assertGreaterEqual(len(examples), 15)
        with temporary_working_directory():
            Path("orders/apiproxy").mkdir(parents=True)
            Path("orders/apiproxy/orders.xml").write_text("<APIProxy/>")
            with zipfile.ZipFile("audit.zip", "w") as archive:
                archive.writestr("sharedflowbundle/audit.xml", "<SharedFlowBundle/>")
            for name in ("settings", "backend", "sessions"):
                Path(name + ".json").write_text('{"name":"' + name + '","entry":[]}')
            send.return_value.json.return_value = {"revision": "4", "entry": [], "environment": []}
            send.return_value.content = b"bundle"
            for _, group, *args in examples:
                with self.subTest(group=group, args=args):
                    imported = io.BytesIO(b'{"revision":"4"}')
                    imported.status = 201
                    deployments = io.BytesIO(b"<Deployments/>")
                    deployments.status = 200
                    final = io.BytesIO(b"<Deployments/>")
                    final.status = 200
                    http.side_effect = [imported, deployments, Mock(status=200), final]
                    result = self.runner.invoke(getattr(main, group), args + self.credentials)
                    self.assertEqual(result.exit_code, 0, result.exception or result.output)

    @patch("apigee.request.get")
    def test_pull_exports_unique_dependencies_and_protects_existing_files(self, get):
        bundle = io.BytesIO()
        with zipfile.ZipFile(bundle, "w") as archive:
            for index in range(2):
                archive.writestr(
                  f"apiproxy/{index}.xml", '<KeyValueMapOperations mapIdentifier="map">'
                  '<Server name="host"/><CacheResource>cache</CacheResource></KeyValueMapOperations>'
                )
        get.return_value.content = bundle.getvalue()
        get.return_value.text = '{"name":"demo"}'
        args = ["pull", "-n", "demo", "-e", "test", "-r", "1"] + self.credentials
        with temporary_working_directory():
            result = self.runner.invoke(main.apis, args)
            self.assertEqual(result.exit_code, 0, result.exception)
            for path in ["keyvaluemaps/test/map.json", "targetservers/test/host.json", "caches/test/cache.json"]:
                self.assertEqual(Path(path).read_text(), get.return_value.text)
            self.assertEqual(self.runner.invoke(main.apis, args).exit_code, 1)
            self.assertEqual(get.call_count, 4)

    @patch("apigee.request.delete")
    @patch("apigee.request.get")
    def test_clean_protects_deployed_and_newest_undeployed_revisions(self, get, delete):
        deployments = {
          "environment": [
            {
              "name": "test",
              "revision": [{
                "name": "2"
              }, {
                "name": "3"
              }]
            },
            {
              "name": "prod",
              "revision": [{
                "name": 4
              }, {
                "name": "2"
              }]
            },
          ]
        }
        get.return_value.json.side_effect = [deployments, ["10", 2, "1", "4", "3", "5"]] * 2
        args = ["clean", "-n", "orders", "--save-last", "1"] + self.credentials
        preview = self.runner.invoke(main.apis, args + ["--dry-run"])
        self.assertEqual(preview.exit_code, 0, preview.exception)
        self.assertIn("[1, 5]", preview.output)
        delete.assert_not_called()
        result = self.runner.invoke(main.apis, args)
        self.assertEqual(result.exit_code, 0, result.exception)
        base = APIGEE_ADMIN_API_URL + "/v1/organizations/org/apis/orders/revisions/"
        self.assertEqual([call[0][0] for call in delete.call_args_list], [base + "1", base + "5"])

    @patch("apigee.request.delete")
    @patch("apigee.request.get")
    def test_clean_stops_before_deleting_on_invalid_revision(self, get, delete):
        get.return_value.json.side_effect = [{"environment": [{"name": "test", "revision": [{"name": "bad"}]}]}, ["1"]]
        result = self.runner.invoke(main.apis, ["clean", "-n", "orders"] + self.credentials)
        self.assertNotEqual(result.exit_code, 0)
        delete.assert_not_called()

    @patch("apigee.request.request")
    def test_push_creates_only_for_missing_resources(self, send):
        cases = [(main.apiproducts, []), (main.caches, ["-e", "test"]), (main.targetservers, ["-e", "test"]), (main.maskconfigs, ["-n", "orders"]),
                 (main.keyvaluemaps, ["-e", "test"])]
        with temporary_working_directory():
            Path("input.json").write_text('{"name":"demo","entry":[]}')
            for group, extra in cases:
                args = ["push", "-f", "input.json"] + extra + self.credentials
                for status in (404, 403):
                    with self.subTest(resource=group.name, status=status):
                        send.reset_mock()
                        send.side_effect = [HTTPError(response=Mock(status_code=status)), Mock()]
                        result = self.runner.invoke(group, args)
                        methods = [call[0][0] for call in send.call_args_list]
                        if status == 404:
                            self.assertEqual(result.exit_code, 0, result.exception)
                            self.assertEqual(methods, ["get", "post"])
                        else:
                            self.assertIsInstance(result.exception, HTTPError)
                            self.assertEqual(methods, ["get"])

    @patch("apigee.keyvaluemaps.keyvaluemaps.decrypt_with_gpg", return_value="plain")
    @patch("apigee.keyvaluemaps.keyvaluemaps.encrypt_with_gpg", return_value="encoded")
    def test_kvm_file_commands_are_idempotent(self, encrypt, decrypt):
        with temporary_working_directory():
            path = Path("data.json")
            data = {"entry": [{"value": "plain"}, {"value": ""}]}
            path.write_text(json.dumps(data))
            for action in ["encrypt", "encrypt", "decrypt", "decrypt"]:
                result = self.runner.invoke(main.keyvaluemaps, [action, "-f", str(path), "--symmetric-key", "secret"])
                self.assertEqual(result.exit_code, 0, result.exception)
            self.assertEqual(json.loads(path.read_text()), data)
            encrypt.assert_called_once()
            decrypt.assert_called_once()

    @patch("apigee.request.request")
    def test_app_restore_replaces_initial_key_and_adds_products(self, send):
        with temporary_working_directory():
            data = {
              "name": "demo",
              "developerId": "owner",
              "credentials": [{
                "consumerKey": "saved",
                "consumerSecret": "secret",
                "apiProducts": [{
                  "apiproduct": "orders"
                }]
              }]
            }
            Path("app.json").write_text(json.dumps(data))
            send.return_value.json.return_value = {"credentials": [{"consumerKey": "initial"}], "consumerKey": "saved"}
            result = self.runner.invoke(main.apps, ["restore", "-f", "app.json"] + self.credentials)
            self.assertEqual(result.exit_code, 0, result.exception)
            calls = send.call_args_list
            self.assertEqual([call[0][0] for call in calls], ["post", "delete", "post", "post", "get"])
            self.assertTrue(calls[1][0][1].endswith("/keys/initial"))
            self.assertEqual(calls[3][1]["json"]["apiProducts"], ["orders"])

    @patch("apigee.request.get")
    def test_exports_write_bundle_bytes(self, get):
        get.return_value.content = b"bundle"
        with temporary_working_directory():
            for group in [main.apis, main.sharedflows]:
                args = ["export", "-n", group.name, "-r", "1"] + self.credentials
                result = self.runner.invoke(group, args)
                self.assertEqual(result.exit_code, 0, result.exception)
                self.assertEqual(Path(group.name + ".zip").read_bytes(), b"bundle")

    @patch("apigee.request.delete")
    @patch("apigee.request.get")
    def test_shared_flow_cleanup(self, get, delete):
        get.return_value.json.side_effect = [{"environment": [{"name": "test", "revision": [{"name": "2"}]}]}, ["1", "2", "3"]] * 2
        args = ["clean", "-n", "audit", "--save-last", "1"] + self.credentials
        self.assertEqual(self.runner.invoke(main.sharedflows, args + ["--dry-run"]).exit_code, 0)
        delete.assert_not_called()
        self.assertEqual(self.runner.invoke(main.sharedflows, args).exit_code, 0)
        delete.assert_called_once()
        self.assertTrue(delete.call_args[0][0].endswith("/audit/revisions/1"))

    @patch("apigee.apis.deploy.auth.set_authentication_headers", return_value={"Authorization": "dummy"})
    @patch("apigee.apis.deploy.http.client.HTTPSConnection")
    def test_seamless_deploy_checks_returned_revision(self, connection, headers):
        with temporary_working_directory():
            Path("orders/apiproxy").mkdir(parents=True)
            args = ["deploy", "-n", "orders", "-e", "test", "-d", "orders", "--seamless-deploy"] + self.credentials
            for rev, expected in [(2, 0), (1, 1)]:
                imported = io.BytesIO(b'{"revision":"2"}')
                imported.status = 201
                deployed = io.BytesIO(
                  f'<Environment name="test"><Revision name="{rev}"><State>deployed</State>'
                  '<BasePath>/</BasePath></Revision></Environment>'.encode()
                )
                deployed.status = 200
                connection.return_value.getresponse.side_effect = [imported, Mock(status=200), deployed]
                result = self.runner.invoke(main.apis, args)
                self.assertEqual(result.exit_code, expected, result.exception)
                self.assertIn("override=true", connection.return_value.request.call_args_list[-2][0][1])

    @patch("apigee.backups.commands.Backups")
    @patch("apigee.backups.commands.BackupRunner")
    def test_backup_dispatch(self, asynchronous, synchronous):

        async def run():
            return None

        asynchronous.return_value.run.side_effect = run
        with temporary_working_directory():
            args = ["take-snapshot", "--apis", "apis", "-e", "test", "--target-directory", "out"] + self.credentials
            for flags, runner in [([], synchronous), (["--async"], asynchronous)]:
                result = self.runner.invoke(main.backups, args + flags)
                if flags and sys.version_info < (3, 10):
                    self.assertEqual(result.exit_code, 2)
                    self.assertIn("--async requires Python 3.10", result.output)
                    asynchronous.assert_not_called()
                    continue
                self.assertEqual(result.exit_code, 0, result.exception)
                runner.return_value.run.assert_called_once()
                self.assertEqual(runner.call_args[0][0].api_choices, {"apis"})

    @patch("apigee.request.post")
    def test_permission_template_replaces_resource_paths(self, post):
        with temporary_working_directory():
            Path("role.json").write_text('{"resourcePermission":[{"path":"/apps/APP"}]}')
            args = ["template", "-n", "reader", "-f", "role.json", "--placeholder-key", "APP", "--placeholder-value", "demo"]
            result = self.runner.invoke(main.permissions, args + self.credentials)
            self.assertEqual(result.exit_code, 0, result.exception)
            self.assertEqual(post.call_args[1]["json"]["resourcePermission"], [{"path": "/apps/demo"}])

    @patch("apigee.request.post")
    def test_shared_flow_import_sends_zip(self, post):
        with temporary_working_directory():
            Path("flow.zip").touch()
            args = ["import", "-n", "audit", "-f", "flow.zip"] + self.credentials
            result = self.runner.invoke(main.sharedflows, args)
            self.assertEqual(result.exit_code, 0, result.exception)
            payload = post.call_args[1]
            self.assertEqual(payload["params"], {"action": "import", "name": "audit"})
            self.assertEqual(payload["files"]["file"][0], "sharedflow.zip")
