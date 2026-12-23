"""Read complete Edge inventories before applying local backup filters."""
import json
from urllib.parse import quote

from click import ClickException


class PaginationError(ClickException):
    pass


def all_names(fetch, *args, prefix=None, count=100, **kwargs):
    # Edge includes the start key. Always advance using the unfiltered page.
    names = []
    seen = set()
    cursor = ""
    while True:
        try:
            page = fetch(*args, count=count, startkey=cursor, **kwargs)
        except Exception as exc:
            raise PaginationError(f"Backup incomplete: failed to list {getattr(fetch, '__name__', 'resource')} page.") from exc
        if not isinstance(page, list) or not all(isinstance(n, str) and n for n in page):
            raise PaginationError("Backup incomplete: invalid name list.")
        if len(page) >= count and page[-1] in seen:
            raise PaginationError("Backup incomplete: pagination did not advance.")
        for name in page:
            if name not in seen:
                seen.add(name)
                if not prefix or name.startswith(prefix):
                    names.append(name)
        if len(page) < count:
            return names
        cursor = page[-1]


def complete_kvm(client, env):
    response = client.get_keyvaluemap(env)
    data = json.loads(response.text)
    entries = data.get("entry", [])
    if len(entries) < 1000:
        return response.text

    def keys(**params):
        return client.list_keys(env, **params).json()

    names = all_names(keys)
    existing = {entry["name"] for entry in entries}
    if len(existing) != len(entries) or not existing.issubset(names):
        raise PaginationError(f"Backup incomplete: inconsistent keys for {env}/{client.name}.")
    for name in names:
        if name in existing:
            continue
        try:
            entry = client.get_key(env, quote(name, safe="")).json()
            if entry["name"] != name or "value" not in entry:
                raise ValueError("Unexpected entry")
        except Exception as exc:
            raise PaginationError(f"Backup incomplete: could not retrieve an entry for {env}/{client.name}.") from exc
        entries.append(entry)
    return data
