import logging
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from apigee.utils import RollingLogHandler, as_set, for_each_file, remove_if_large


class FileTests(unittest.TestCase):

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_recursive_walk_includes_directories_and_filters_false_results(self):
        nested = self.root / "nested"
        nested.mkdir()
        (nested / "file").touch()
        self.assertCountEqual(for_each_file(self.root, Path), [nested, nested / "file"])
        self.assertEqual(for_each_file(self.root, lambda path: False), [])

    def test_pattern_and_callback_arguments(self):
        (self.root / "one.py").touch()
        (self.root / "two.txt").touch()

        def label(path, prefix, suffix):
            return prefix + Path(path).name + suffix

        self.assertEqual(for_each_file(self.root, label, "*.py", ("<", ), {"suffix": ">"}), ["<one.py>"])
        self.assertEqual(for_each_file(self.root, label, "*.missing"), [])

    def test_exact_limit_preserves_file(self):
        path = self.root / "log"
        path.write_bytes(b"a" * 1024)
        remove_if_large(path, 1)
        self.assertEqual(path.read_bytes(), b"a" * 1024)

    def test_trim_existing_file_on_line_boundary(self):
        path = self.root / "log"
        path.write_bytes(b"x" * 5000 + b"\r\n" + b"y" * 1022 + b"\r\n")
        remove_if_large(path, 1)
        self.assertEqual(path.read_bytes(), b"y" * 1022 + b"\r\n")

    def test_log_rolls_before_each_append(self):
        path = self.root / "log"
        handler = RollingLogHandler(path, size_kb=1)
        self.addCleanup(handler.close)

        def write(text):
            handler.handle(logging.LogRecord("test", logging.WARNING, "", 1, text, (), None))

        write("old")
        write("new")
        write("a" * 1015)
        self.assertEqual(path.stat().st_size, 1024)
        write("ok")
        self.assertEqual(path.read_bytes(), b"new\n" + b"a" * 1015 + b"\nok\n")
        write("€" * 500 + "!")
        self.assertEqual(path.read_bytes().decode(), "€" * 340 + "!\n")
        write("b" * 1024 + "\nlast")
        self.assertEqual(path.read_bytes(), b"last\n")

    def test_as_set_deduplicates_and_preserves_existing_sets(self):
        values = as_set(["one", "one", "two"])
        self.assertEqual(values, {"one", "two"})
        self.assertIs(as_set(values), values)
