import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from click.testing import CliRunner

from apigee.plugins import commands
from apigee.utils import load_plugins


class PluginTests(unittest.TestCase):

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        paths = patch.multiple(commands, PLUGINS_DIR=self.root,
                               APIGEE_CLI_PLUGINS_CONFIG_FILE=self.root / "config",
                               APIGEE_CLI_PLUGINS_INIT_FILE=self.root / "__init__.py")
        paths.start()
        self.addCleanup(paths.stop)
        self.runner = CliRunner()

    def test_source_config_round_trip_and_duplicate_detection(self):
        for url in ["git@example.org:org/demo.git", "https://example.org/org/demo.git"]:
            self.assertEqual(self.runner.invoke(commands.plugins, ["add", url]).exit_code, 0)
            self.assertEqual(commands.read_config(), {"demo": url})
            self.assertEqual(self.runner.invoke(commands.plugins, ["add", url]).exit_code, 1)
            self.assertEqual(self.runner.invoke(commands.plugins, ["remove", url]).exit_code, 0)
            self.assertEqual(commands.read_config(), {})

    def test_new_plugin_runs(self):
        result = self.runner.invoke(commands.plugins, ["new", "sample"])
        self.assertEqual(result.exit_code, 0, result.exception)
        self.assertIn("~/.apigee/plugins/", result.output)
        self.assertIn("destination system", result.output)
        plugins = {}
        load_plugins(self.root / "sample/__init__.py", plugins)
        self.assertIn("hello", plugins["sample"].commands)
        self.assertEqual(self.runner.invoke(commands.plugins, ["new", "sample"]).exit_code, 1)

    def test_requirements_formats(self):
        for requires in ["click requests", ["click", " requests ", ""]]:
            self.assertEqual(commands.parse_requires({"Requires": requires}), ["click", "requests"])
        self.assertEqual(commands.parse_requires({}), [])

    @patch.object(commands, "Repo")
    @patch.object(commands.subprocess, "run")
    @patch.object(commands, "version")
    def test_update_clones_sources_pulls_and_checks_requirements(self, version, run, repo):
        commands.init()
        commands.write_config({"local": "local.git", "remote": "remote.git"})
        folder = self.root / "local"
        folder.mkdir()
        info = {"Requires": ["missing", "old>=2", "current>=1"]}
        (folder / commands.APIGEE_CLI_PLUGIN_INFO_FILE_LEGACY).write_text(json.dumps(info))

        def installed(name):
            if name == "missing":
                raise commands.PackageNotFoundError(name)
            return "1"

        version.side_effect = installed
        run.return_value.returncode = 1
        repo.return_value.bare = False
        result = self.runner.invoke(commands.plugins, ["update"])
        self.assertEqual(result.exit_code, 0, result.exception)
        repo.clone_from.assert_called_once_with("remote.git", self.root / "remote")
        repo.return_value.remotes["origin"].pull.assert_called_once()
        self.assertEqual([call[0][0][-1] for call in run.call_args_list], ["missing", "old>=2"])
        self.assertIn("Try installing them manually", result.output)

    def test_show_local_plugin_and_missing_plugin(self):
        self.runner.invoke(commands.plugins, ["new", "sample"])
        for args, expected in [([], "sample"), (["-n", "sample"], "Requires"),
                               (["-n", "sample", "--show-dependencies-only"], "click"),
                               (["-n", "absent"], "not found")]:
            result = self.runner.invoke(commands.plugins, ["show"] + args)
            self.assertEqual(result.exit_code, 0, result.exception)
            self.assertIn(expected, result.output)

    @patch.object(commands.shutil, "rmtree")
    def test_prune_preserves_managed_and_local_only_plugins(self, remove):
        commands.init()
        commands.write_config({"managed": "managed.git"})
        for name in ("managed", "orphan"):
            (self.root / name / ".git").mkdir(parents=True)
        (self.root / "local").mkdir()
        commands.prune_repos()
        remove.assert_called_once()
        self.assertEqual(Path(remove.call_args[0][0]), self.root / "orphan")

    @patch.object(commands, "Repo")
    @patch.object(commands.click, "edit")
    def test_configure_and_show_commit(self, edit, repo):
        self.assertEqual(self.runner.invoke(commands.plugins, ["configure", "-a"]).exit_code, 0)
        edit.assert_called_once()
        self.assertEqual(self.runner.invoke(commands.plugins, ["new", "sample", "--requires-format", "array"]).exit_code, 0)
        repo.return_value.git.log.return_value = "abc123"
        result = self.runner.invoke(commands.plugins, ["show", "-n", "sample", "--show-commit-only"])
        self.assertIn("abc123", result.output)
        self.assertEqual(self.runner.invoke(commands.plugins, ["prune"]).exit_code, 0)
        self.assertTrue((self.root / "sample").exists())

    @patch.object(commands, "version")
    def test_package_lookup(self, version):
        version.return_value = "1.0"
        self.assertTrue(commands.package_installed("example"))
        version.side_effect = commands.PackageNotFoundError("example")
        self.assertFalse(commands.package_installed("example"))

    @patch.object(commands.os, "chmod")
    def test_permission_retry_calls_original_operation(self, chmod):
        paths = []
        commands._chmod(paths.append, "sample", None)
        chmod.assert_called_once_with("sample", commands.stat.S_IRWXU)
        self.assertEqual(paths, ["sample"])
