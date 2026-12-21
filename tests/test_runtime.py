import configparser
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from click.testing import CliRunner
from requests import HTTPError

from apigee import __main__ as main
from apigee import auth, prefix
from apigee.configure import commands
from apigee.exceptions import log_and_echo_http_error, wrap_with_exception_handling


class RuntimeTests(unittest.TestCase):

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.runner = CliRunner()

    def test_registration_and_prefix_matching(self):
        with patch.object(main, "PLUGINS_DIR", self.root), patch.object(main, "APIGEE_CLI_EXCEPTIONS_LOG_FILE", self.root / "log"), \
             patch.object(main.cli, "commands", {}), patch("sys.argv", ["apigee", "--help"]), patch("logging.basicConfig"):
            with self.assertRaises(SystemExit) as result, patch("click.echo"):
                main.main()
            self.assertEqual(result.exception.code, 0)
            self.assertIn("apis", main.cli.commands)
            for name, status in [("apis", 0), ("shar", 0), ("ap", 2), ("unknown", 2)]:
                self.assertEqual(self.runner.invoke(main.cli, [name, "--help"]).exit_code, status)

    def test_config_round_trip_with_named_profile(self):
        file = self.root / "credentials"
        with patch.multiple(commands, config=configparser.ConfigParser(), APIGEE_CLI_DIRECTORY=self.root,
                            APIGEE_CLI_CREDENTIALS_FILE=file), patch.object(prefix, "APIGEE_CLI_CREDENTIALS_FILE", file):
            args = ["-P", "dev", "-u", "user", "-p", "secret", "-o", "org", "-mfa", "", "-z", "zone", "--no-token", "--prefix", "app"]
            result = self.runner.invoke(commands.configure, args)
            self.assertEqual(result.exit_code, 0, result.exception)
            self.assertNotIn("secret", result.output)
            self.assertEqual(commands._load_profile("dev")[0]["org"], "org")
            self.assertEqual(prefix._prefix_from_config("dev"), "app")
            with patch("sys.argv", ["apigee", "-P", "dev"]):
                self.assertEqual(commands._get_profile_name(), "dev")
                self.assertEqual(prefix._current_profile(), "dev")
            self.assertNotIn("secret", str(commands.HiddenSecret("secret")))

    @patch("apigee.auth.webbrowser.open")
    @patch("apigee.auth.click.prompt", return_value="code")
    def test_sso_prompt_and_clear_local_tokens(self, prompt, browser):
        self.assertEqual(auth.get_sso_temporary_authentication_code("https://example.org"), "code")
        browser.assert_called_once_with("https://example.org")
        access = self.root / "access"
        refresh = self.root / "refresh"
        access.touch()
        refresh.touch()
        with patch.multiple(auth, APIGEE_CLI_ACCESS_TOKEN_FILE=access, APIGEE_CLI_REFRESH_TOKEN_FILE=refresh):
            for _ in range(2):
                self.assertEqual(self.runner.invoke(main.auth, ["clear"]).exit_code, 0)
            self.assertFalse(access.exists() or refresh.exists())

    @patch("apigee.auth.retrieve_access_token", return_value="dummy")
    def test_auth_output(self, retrieve):
        args = ["-u", "user", "-p", "pass", "-o", "org", "-z", "", "-mfa", "", "--no-token"]
        for command, expected in [("get-access-token", "dummy"), ("view-access-token", "dXNlcjpwYXNz")]:
            result = self.runner.invoke(main.auth, [command] + args)
            self.assertEqual(result.output.strip(), expected)

    def test_exception_status_and_error_reporting(self):
        with self.assertRaises(SystemExit) as interrupted:
            wrap_with_exception_handling(Mock(side_effect=KeyboardInterrupt))()
        self.assertEqual(interrupted.exception.code, 130)
        with self.assertLogs(level="ERROR"), self.assertRaisesRegex(SystemExit, "invalid input"):
            wrap_with_exception_handling(Mock(side_effect=ValueError("invalid input")))()
        with self.assertLogs(level="WARNING") as logs:
            log_and_echo_http_error(HTTPError(response=Mock(status_code=404)), " for demo")
        self.assertIn("404 error for demo", logs.output[0])
