from pathlib import Path

# A separate utils file which is referenced by __init__
# This file will be loaded and used by setup.py during apigee-cli installation, so it can only have
# references to the python standard library. Any other dependencies can cause the installation to fail,
# as those libraries may not be available prior to installation.


def join_path(*components):
    if not components:
        return ""

    return str(Path(components[0]).joinpath(*components[1:]))


def is_truthy(value, *, default=False):
    """Use the caller's default for missing or unrecognized values."""
    text = str(value)
    if text in {"True", "true", "1"}:
        return True
    if text in {"False", "false", "0"}:
        return False
    return default
