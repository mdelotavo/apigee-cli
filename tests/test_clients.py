import json
import os
import subprocess
import sys
import unittest
from dataclasses import is_dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from importlib import import_module
from unittest.mock import Mock, patch

from requests import HTTPError

from apigee import auth, request
from apigee.apis.serializer import ApisSerializer
from apigee.auth import generate_authentication
from apigee.developers.developers import Developers
from apigee.deployments.serializer import DeploymentsSerializer
from apigee.keystores.keystores import Keystores
from apigee.keyvaluemaps.keyvaluemaps import Keyvaluemaps
from apigee.permissions.serializer import PermissionsSerializer
from apigee.sharedflows.serializer import SharedflowsSerializer
from apigee.types import Struct, empty_snapshot


class RequestTests(unittest.TestCase):

    @patch.dict(request.DEFAULT_HEADERS)
    @patch("apigee.request.requests.request")
    def test_keystore_exports_accept_certificate_responses(self, send):
        client = Keystores(generate_authentication("user", "secret"), "org", "store")
        for export in (client.export_cert, client.export_alias_cert):
            with self.subTest(method=export.__name__):
                export("test", "demo")
                self.assertEqual(send.call_args.kwargs["headers"]["Accept"], "*/*")

        client.get_cert("test", "demo")
        self.assertEqual(send.call_args.kwargs["headers"]["Accept"], "application/json")

    def test_tls_verification_defaults_and_overrides(self):
        # Both clients capture configuration at import time.
        probe = """
import json
from unittest.mock import patch
from apigee import auth, request

with auth._session() as session, patch.object(request.requests, "request") as send:
    with patch.object(auth, "set_authentication_headers", return_value={}):
        request.get("https://example.invalid", None)
    print(json.dumps([session.verify, send.call_args.kwargs["verify"]]))
"""
        key = "APIGEE_CLI_ENABLE_SSL_VERIFY"
        for value, expected in [(None, True), ("", True), ("typo", True), ("true", True),
                                ("1", True), ("FALSE", False), ("false", False), ("0", False)]:
            with self.subTest(value=value):
                env = os.environ.copy()
                env.pop(key, None)
                if value is not None:
                    env[key] = value
                output = subprocess.check_output(
                    [sys.executable, "-c", probe], env=env, cwd=Path(__file__).resolve().parents[1]
                )
                self.assertEqual(json.loads(output), [expected, expected])

    def test_session_uses_configured_tls_setting(self):
        with auth._session() as session:
            self.assertEqual(session.verify, auth.APIGEE_CLI_ENABLE_SSL_VERIFY)

    @patch("apigee.request.get")
    def test_developer_attribute_path(self, get):
        Developers(None, "org", "owner").get_attr("team")
        self.assertTrue(get.call_args[0][0].endswith("/developers/owner/attributes/team"))

    def test_legacy_plugin_records(self):
        self.assertEqual(Struct(custom="example").custom, "example")
        for record in [generate_authentication(password="private"), empty_snapshot()]:
            self.assertTrue(is_dataclass(record))
            self.assertIsInstance(record, Struct)
            self.assertNotIn("private", repr(record))

    def test_auth_fields(self):
        auth = generate_authentication("user", "secret", "mfa", True, "zone")
        self.assertEqual(vars(auth), dict(username="user", password="secret", mfa_secret="mfa", token=True, zonename="zone"))

    @patch("apigee.request.APIGEE_QUERY_PARAMETERS", '{"key":"two words"}')
    @patch("apigee.request.auth.set_authentication_headers", return_value={"Authorization": "dummy"})
    @patch("requests.request")
    def test_http_verbs_and_custom_query(self, send, headers):
        for verb in ["get", "post", "put", "delete", "patch", "head", "options"]:
            with self.subTest(verb=verb):
                send.reset_mock()
                response = getattr(request, verb)("https://example.org/?a=b", "auth", verify=True)
                self.assertIs(response, send.return_value)
                response.raise_for_status.assert_called_once()
                args, kwargs = send.call_args
                self.assertEqual(args, (verb, "https://example.org/?a=b&key=two+words"))
                self.assertEqual(kwargs["headers"], headers.return_value)
                self.assertTrue(kwargs["verify"])
                if verb == "head":
                    self.assertFalse(kwargs["allow_redirects"])

    @patch("apigee.request.auth.set_authentication_headers")
    @patch("requests.request")
    def test_http_errors_propagate_unless_suppressed(self, send, headers):
        send.return_value.raise_for_status.side_effect = HTTPError()
        with self.assertRaises(HTTPError):
            request.get("url", None)
        self.assertIs(request.get("url", None, raise_exception=False), send.return_value)


class SerializerTests(unittest.TestCase):

    def test_list_formats(self):
        for resource in (
          "apis", "apiproducts", "apps", "developers", "caches", "keyvaluemaps", "targetservers", "keystores", "maskconfigs", "references", "sharedflows",
          "virtualhosts"
        ):
            with self.subTest(resource=resource):
                module = import_module(f"apigee.{resource}.serializer")
                serialize = getattr(module, resource.capitalize() + "Serializer").serialize_details
                response = Mock(text="raw")
                response.json.return_value = ["dev-api", "prod-api"]
                self.assertEqual(serialize(response, "text"), "raw")
                self.assertEqual(serialize(response, "dict", "dev"), ["dev-api"])
                self.assertEqual(json.loads(serialize(response, "json")), response.json.return_value)
                self.assertIs(serialize(response, "unknown"), response)

    def test_revision_sorting_and_retention(self):
        for serializer in (ApisSerializer, SharedflowsSerializer):
            details = {"environment": [{"name": "test", "revision": [{"name": "2"}]}]}
            rows = serializer.filter_deployment_details(details)
            self.assertEqual(rows, [{"name": "test", "revision": ["2"]}])
            self.assertEqual(serializer.filter_deployed_revisions(rows * 2), ["2"])
            self.assertEqual(serializer.filter_undeployed_revisions(["10", "2", "3"], ["2"], 1), [3])

    def test_deployment_and_permission_tables(self):
        response = Mock(text="raw")
        permissions = [{"organization": "org", "path": "/apps", "permissions": ["get"]}]
        response.json.return_value = {"environment": [{"name": "test", "revision": [{"name": "1", "state": "deployed"}]}], "resourcePermission": permissions}
        for serializer, expected in [(DeploymentsSerializer, "deployed"), (PermissionsSerializer, "/apps")]:
            self.assertIn(expected, serializer.serialize_details(response, "table", showindex=True))
            self.assertEqual(serializer.serialize_details(response, "text"), "raw")
        self.assertEqual(PermissionsSerializer.serialize_details(response, "json"), permissions)
        self.assertEqual(json.loads(DeploymentsSerializer.serialize_details(response, "json"))[0]["revision"], ["1"])
        with self.assertRaises(ValueError):
            DeploymentsSerializer.serialize_details(response, "unknown")


class AuthenticationTests(unittest.TestCase):

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.token = Path(temp.name) / "token"
        paths = patch.multiple(
          auth,
          APIGEE_CLI_DIRECTORY=temp.name,
          APIGEE_CLI_ACCESS_TOKEN_FILE=self.token,
          APIGEE_CLI_REFRESH_TOKEN_FILE=self.token,
          APIGEE_CLI_IS_MACHINE_USER=False
        )
        paths.start()
        self.addCleanup(paths.stop)
        self.user = generate_authentication("user", "password")

    def test_jwt_cache_with_real_tokens(self):
        for claim, validate in [("email", auth.validate_access_token), ("user_name", auth.validate_refresh_token)]:
            for expiry, valid in [(9999999999, True), (1, False)]:
                with self.subTest(claim=claim, expiry=expiry):
                    token = auth.jwt.encode({claim: "user", "exp": expiry}, "x" * 32, algorithm="HS256")
                    self.token.write_text(token)
                    self.assertEqual(validate(self.user), token if valid else "")

    @patch("apigee.auth.jwt.decode")
    @patch("apigee.auth.retrieve_access_token", return_value="fresh")
    def test_cached_expired_and_mismatched_tokens(self, retrieve, decode):
        self.assertTrue(auth.set_authentication_headers(self.user)["Authorization"].startswith("Basic "))
        self.user.token = True
        self.assertEqual(auth.set_authentication_headers(self.user)["Authorization"], "Bearer fresh")
        self.assertEqual(self.token.read_text(), "fresh")
        decode.return_value = {"exp": 9999999999, "email": "USER", "user_name": "another"}
        self.assertEqual(auth.validate_refresh_token(self.user), "")
        self.assertEqual(auth.set_authentication_headers(self.user)["Authorization"], "Bearer fresh")
        retrieve.assert_called_once()
        decode.return_value["exp"] = 1
        self.assertEqual(auth.validate_access_token(self.user), "")

    @patch("apigee.auth.pyotp.TOTP")
    @patch("apigee.auth._session")
    def test_mfa_retry_and_machine_token(self, session, totp):
        self.user.mfa_secret = "example"
        totp.return_value.now.side_effect = ["123", "456"]
        post = session.return_value.post
        post.return_value.json.side_effect = [{}, {"access_token": "success"}, {"access_token": "machine"}, {}]
        self.assertEqual(auth.retrieve_access_token(self.user), "success")
        self.assertIn("mfa_token=456", post.call_args[0][0])
        self.user.token = True
        self.assertEqual(auth.retrieve_access_token(self.user), "machine")
        with self.assertRaises(SystemExit):
            auth.retrieve_access_token(self.user)


class KvmTests(unittest.TestCase):

    def test_sync_removes_missing_entries_and_only_creates_on_404(self):
        client = Keyvaluemaps(None, "org", "settings")
        unchanged = {"name": "same", "value": "1"}
        local = {"entry": [unchanged, {"name": "new", "value": "2"}]}
        with patch("apigee.request.get") as get, patch("apigee.request.delete") as delete, patch("apigee.request.post") as post:
            get.return_value.json.return_value = {"entry": [unchanged, {"name": "old"}]}
            post.side_effect = [HTTPError(response=Mock(status_code=404)), Mock()]
            client.sync("test", local)
            self.assertTrue(delete.call_args[0][0].endswith("/entries/old"))
            self.assertEqual(post.call_count, 2)
            post.side_effect = HTTPError(response=Mock(status_code=500))
            with self.assertRaises(HTTPError):
                client.create_or_update_entry("test", local["entry"][1])
            self.assertEqual(post.call_count, 3)
