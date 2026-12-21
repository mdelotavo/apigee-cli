import importlib.util
import inspect
import json
import logging
import os
# import re
import sys
import zipfile
from pathlib import Path

import click

from apigee import CMD

# --------------------
# iteration helpers
# --------------------


def apply(iterable, func, state_op="append", args=(), kwargs=None):
    kwargs = kwargs or {}
    state = []

    for item in iterable:
        result = func(item, *args, **kwargs)
        if result:
            getattr(state, state_op)(result)

    return state


# --------------------
# filesystem helpers
# --------------------


def check_exists(file):
    if os.path.exists(file):
        sys.exit(f"error: {file} already exists")


def check_all_exist(files):
    for f in files:
        check_exists(f)


def mkdir(path):
    if path:
        try:
            os.makedirs(path, exist_ok=True)
        except Exception:
            logging.warning(f"{inspect.stack()[0][3]}: failed to create directory", exc_info=True)


def touch(path):
    mkdir(os.path.dirname(path))

    try:
        if not os.path.exists(path):
            with open(path, "x"):
                pass
    except FileExistsError:
        logging.warning(f"{inspect.stack()[0][3]}: file already exists")


def _append_log(file, data, size_kb):
    limit = max(0, int(size_kb * 1024))
    with open(file, "r+b") as stream:
        size = stream.seek(0, os.SEEK_END)
        if size + len(data) <= limit:
            stream.write(data)
            return

        # One extra byte tells us whether the retained suffix starts on a line boundary.
        if len(data) > limit:
            tail = data[-limit - 1:]
        else:
            stream.seek(size + len(data) - limit - 1)
            tail = stream.read() + data
        boundary = tail.find(b"\n", 0, limit)
        if boundary >= 0:
            tail = tail[boundary + 1:]
        else:
            # A single oversized line: keep its end without splitting a UTF-8 character.
            tail = tail[1:].lstrip(bytes(range(128, 192)))
        stream.seek(0)
        stream.write(tail)
        stream.truncate()


def remove_if_large(file, size_kb=100):
    if os.path.exists(file) and os.path.getsize(file) > size_kb * 1024:
        _append_log(file, b"", size_kb)


class RollingLogHandler(logging.Handler):

    def __init__(self, file, size_kb=1000):
        super().__init__()
        self.file = os.path.abspath(file)
        self.size_kb = size_kb
        touch(file)
        remove_if_large(file, size_kb)

    def emit(self, record):
        try:
            data = (self.format(record) + "\n").encode("utf-8", errors="backslashreplace")
            _append_log(self.file, data, self.size_kb)
        except Exception:
            self.handleError(record)


def is_dir(path):
    return os.path.isdir(path)


def is_file(path):
    return os.path.isfile(path)


def resolve_dir(target=None):
    if target:
        mkdir(target)
        return str(Path(target).resolve())

    return os.getcwd()


# --------------------
# io helpers
# --------------------


def read_file(file, type="text"):
    with open(file, "r") as f:
        return json.load(f) if type == "json" else f.read()


def write_file(content, path, write=True, indentation=None, append_eof=True):
    if not write:
        return

    touch(path)

    if isinstance(content, (dict, list)):
        content = json.dumps(content, indent=indentation) if isinstance(indentation, int) else json.dumps(content)

    if append_eof:
        content = f"{content}\n"

    with open(path, "w") as f:
        f.write(content)


def write_zip(file, content):
    touch(file)
    with open(file, "wb") as f:
        f.write(content)


def extract_zip(source, dest):
    with zipfile.ZipFile(source) as z:
        z.extractall(dest)


# --------------------
# collections
# --------------------


def as_set(iterable):
    return iterable if isinstance(iterable, set) else set(iterable)


def filter_empty(d):
    return {k: v for k, v in d.items() if v}


def merge_values(source, target=None):
    target = target or {}

    for k, v in source.items():
        if v:
            target[k] = v

    return target


def drop_last(lst, count=0):
    return lst if count <= 0 else lst[:-count]


# --------------------
# directory execution
# --------------------


def for_each_file(directory, func, glob="**/*", args=(), kwargs=None):
    kwargs = kwargs or {}
    results = []

    for path in Path(resolve_dir(directory)).glob(glob):
        result = func(str(path), *args, **kwargs)
        if result:
            results.append(result)

    return results


def load_plugins(init_file, commands):
    try:
        spec = importlib.util.spec_from_file_location(
          "plugins_modules",
          init_file,
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)

        plugins = getattr(module, "__all__", [])

        for name in plugins:
            obj = getattr(module, name)

            if not isinstance(obj, (click.Command, click.Group)):
                continue

            if name in commands:
                existing = commands[name]

                raise RuntimeError(
                  f"""
Duplicate plugin command detected.

Command:
  {name}

Existing plugin:
  {existing.callback.__module__}

Conflicting plugin:
  {init_file}

Plugin command names must be unique across all installed repositories.

To resolve this:
  1. Delete one of the conflicting plugin repositories.
  2. If the repository was installed from a remote source, remove or comment
     out its entry in ~/.{CMD}/plugins/config (or run
     `{CMD} plugins configure`) before running
     `{CMD} plugins update` again, otherwise it will be reinstalled.
  3. Run the command again.
  4. If another duplicate plugin error appears, repeat these steps until no
     duplicate plugin command errors remain.

Suggested command:
  rm -rf {Path(init_file).parent}
""".strip()
                )

            commands[name] = obj

    except ImportError:
        logging.warning("Failed to load plugin", exc_info=True)


# --------------------
# misc
# --------------------


def progress_opts(desc):
    return {
      "desc": desc,
      "unit": "entries",
      "bar_format": "{l_bar}{bar:32}{r_bar}{bar:-10b}",
      "leave": False,
    }


# def show_message(msg):
#     print(msg)

# def split_path(path, delimiter=r"[/\\\\]"):
#     return re.split(delimiter, path)
