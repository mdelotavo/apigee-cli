# Interactive Apigee Edge checks

Prefer to run individual commands? See the [manual command reference](COMMANDS.md) for examples and their effects.

Run from the checkout with your configured Apigee profile. The script uses
the local CLI code. Choose a non-production organization and environment.

```sh
python3 tools/smoke.py -o my-org -e test
```

Enter menu numbers separated by commas, or press Enter to skip. Select
proxies and shared flows by name and revision. You can also pull proxy
dependencies, retrieve proxy masks, and get KVMs, caches, target servers
and API products. Existing resources are read-only.

- Add `-P staging` to select a profile.
- Add `--writes` to test disposable copies. Check the displayed plan and type
  the exact `org/environment` for each copy you want to create.
- Add `--backup` to select snapshot types and optionally use async mode.
  Backups cover entire selected types, including organization-wide resources.
  Skip the first menu to run backups alone.

Write tests import two revisions, deploy the second and clean the first.
Proxy copies use a new path and a 404 response without a target. Shared
flows contain only a local assignment. Configuration tests use placeholder
KVM entries, disabled targets and isolated caches. API products are read-only.

Downloads may contain secrets. Keep the printed run directory private
(default parent `~/apigeecli-test-output`, configurable with `--output`).
Cleanup runs after each confirmed test. Check `resources.log` after an
interruption or failure. Investigate any generated name without a matching
`removed` entry before deleting anything manually.
