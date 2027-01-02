# apigeecli changelog

## 2 January 2027

- **Security.** Restored TLS certificate verification by default for
  authentication and management API requests. Verification stays enabled unless
  `APIGEE_CLI_ENABLE_SSL_VERIFY` is set to `false` (case-insensitive) or `0`.
  If you use a corporate proxy or private certificate authority, check
  that your environment trusts its CA certificate before upgrading.
- **Packaging.** Replaced exact runtime pins with minimum versions for
  direct dependencies. For repeatable installs, run
  `python -m pip install -c requirements-runtime.txt .` from the repository root.
- **Tests.** Added regression tests for TLS verification defaults and
  overrides in both authentication and management API requests.
- **Documentation.** Moved the changelog out of the README and added
  instructions for installing with frozen dependencies.

## 31 December 2026

- **Repository.** Added a repository-wide Git rule for LF line endings
  and normalized existing tracked text files.

## 29 December 2026

- **Packaging.** PyPI installs now use exact versions of runtime dependencies,
  including indirect dependencies, selected for your Python version. Use a
  dedicated virtual environment to avoid conflicts with other tools.

## 28 December 2026

- **Packaging and documentation.** PyPI now uses the Markdown README.
  Project links distinguish the maintenance fork from the legacy upstream
  repository.
- **Python support.** Python 3.9 through 3.15 are supported. On Python 3.9,
  backups run synchronously and `--async` reports the Python 3.10 requirement.
- **Dependencies and CI.** GitHub Actions tests frozen and latest compatible
  dependencies on each supported Python version, including GnuPG encryption
  and decryption, JWT handling and synchronous backups.

## 24 December 2026

- **Documentation.** Linked the full command reference from the README.
  It identifies commands that change or delete data.

## 23 December 2026

- **Backups.** Both synchronous and asynchronous backups now fetch all
  pages of API products, developers and developer apps. For KVMs with
  1,000 or more entries, backups list the keys and fetch any entries
  missing from the initial response.
- **User role backups.** Asynchronous backups now use the same permissions
  array in `resource_permissions.json` and the same two-space indentation
  in `users.json` as synchronous backups.
- **Keystore exports.** `keystores export` and `keystores export-alias`
  now send `Accept: */*` to avoid HTTP 406 errors when Edge returns
  certificate data instead of JSON.
- **Automated tests.** Added offline checks for overlapping pages, prefix
  filtering, stalled pagination and a KVM with 1,001 entries.
  A regression test compares both user role files byte for byte across modes.
  Another checks that both exports accept any response format while
  certificate metadata requests still ask for JSON.
- **Documentation.** Added an Issues section with examples and workarounds
  for unused options, expanded list filtering and Edge response limits.

## 22 December 2026

- **Fix.** Fixed multipart ZIP uploads for `sharedflows import` and
  `sharedflows deploy -f` by letting Requests set the multipart boundary.
- **Plugins.** `apigee plugins new NAME` now offers `default`, `minimal`
  and `api` templates via `--template` and prints examples tailored to
  the generated plugin.
- **Smoke testing.** Replaced `tools/full_test.sh` with `tools/smoke.py`.
  Select resources to download or opt into backups. The script is read-only
  by default. With `--writes` and confirmation, it tests deployments,
  pushes and revision cleanup on temporary copies, then attempts to remove them.
- **Automated tests.** Added offline checks for shared flow uploads, write
  isolation, interrupted operations and cleanup failures using mocked services.
- **Documentation.** Updated the quickstart and plugin examples. Added
  `tools/COMMANDS.md` with step-by-step manual tests for each resource type.

## 21 December 2026

- **Fix.** `apigee userroles add-permissions` now posts to the role's
  `/permissions` endpoint. Requests previously failed at `/resourcepermissions`.
- **Fix.** `apis clean` now reads deployed revision IDs correctly across
  environments. Use `--dry-run` to preview deletions and `--save-last N`
  to retain the newest N undeployed revisions.
- **Automated tests.** Added offline checks for command help, HTTP methods,
  role permissions, bundle handling, synchronous and asynchronous backups,
  plugin generation, log rotation and the management examples below.
  These tests use mocked services and do not verify a live Edge organization.
- **Implementation.** Replaced internal attribute containers with dataclasses,
  isolated each backup's snapshot and kept recent log lines within the size limit.
- **CLI and documentation.** Clarified deployment inputs, plugin transfer
  instructions and command options. Added common management examples.

## August 2026

- **Manual checks during the major refactoring.** SSO login, `apis deploy` and
  `apis pull`. The `list` and `get` commands worked for API proxies,
  KVMs, caches, target servers, shared flows and apps. The `push` and
  `delete` commands worked for KVMs, caches and target servers.
- **Limited testing.** Core backups and the new `--async` mode appeared
  to work. A fix restored user role downloads during backups. Basic and
  MFA authentication were not actively tested.
