# Apigee CLI manual command reference

Pick a resource below and work down its numbered rows in Bash or WSL. Run one command at a time. Stop on errors and check the result before continuing. **Optional** and **Recovery** rows are outside the normal sequence.
For interactive selection and isolated test copies, see the [smoke test guide](README.md).

> **Manual commands act directly on the named resources.** They do not create isolated copies, ask for confirmation or undo changes. Use a test organization, a disposable environment and resources you own. Replace `test`, sample names, revision numbers and file paths before running anything.

## Using the examples

For the two bundle workflows, start at the repository root and run `export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"` so Python can import the local helper. Use a new private working directory for downloads and test files, for example `umask 077` followed by `cd "$(mktemp -d)"`. Replace example names consistently. Check that any name you plan to create is unused. If creation fails, **do not continue to updates or cleanup**.

For a full run, check deployment reports and masks while the proxy exists, test apps before deleting their developer, and test permissions before deleting their role. Take any backups **before** cleanup. Finish with `apigee auth clear` only if you want to sign out.

- **Read** queries Edge. **Write** changes Edge. **Delete** removes data, access or deployments. **Preview** lists a proposed change. **Local** reads or changes files or credentials, sometimes using Edge or Git.
- Examples use your configured profile. On commands that accept them, append `-P staging -o my-org` to choose a profile and organization explicitly. `-e test` selects an environment.
- Use your own JSON definitions. `-b "$(cat file.json)"` passes JSON text. `-f file.json` passes a path. For pushes, check the name **inside** the file.
- Append `--help` to a command to inspect all options without executing its action. Treat exports, backups, credentials and verbose logs as sensitive.

```sh
apigee --version
apigee --help
apigee apis --help
apigee apis deploy --help
```

## Jump to a command group

- [Configuration](#configuration) (`configure`)
- [Authentication](#authentication) (`auth`)
- [API proxies](#api-proxies) (`apis`)
- [Shared flows](#shared-flows) (`sharedflows`)
- [Deployment reports](#deployment-reports) (`deployments`)
- [Key value maps](#key-value-maps) (`keyvaluemaps`)
- [Caches](#caches) (`caches`)
- [Target servers](#target-servers) (`targetservers`)
- [Data masks](#data-masks) (`maskconfigs`)
- [Backups](#backups) (`backups`)
- [API products](#api-products) (`apiproducts`)
- [Developers](#developers) (`developers`)
- [Apps and keys](#apps-and-keys) (`apps`)
- [User roles](#user-roles) (`userroles`)
- [Permissions](#permissions) (`permissions`)
- [Keystores](#keystores) (`keystores`)
- [References](#references) (`references`)
- [Virtual hosts](#virtual-hosts) (`virtualhosts`)
- [Plugins](#plugins) (`plugins`)
## Configuration

Use a separate test profile. Configuration writes to `~/.apigee/credentials`. Keep this file private.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Local | `apigee configure` | Configure Apigee Edge credentials. |

## Authentication

Token commands can print credentials or refresh local token files. Keep terminal output private.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Local | `apigee auth get-access-token` | Request an access token. |
| 2 | Local | `apigee auth view-access-token` | Display the current token or encoded basic credentials. |
| Optional | Local | `apigee auth clear` | After all other groups, remove cached tokens only if you want to sign out. |

## API proxies

**Inspect an existing proxy, then deploy a disposable copy.** Replace `orders` and `4` with a source and revision from the listings. Use a fresh destination name in place of `demo-orders`. Never redeploy the unchanged download.

Step 7 uses the local smoke-test helper to rebuild the exported ZIP as a directory containing a new proxy path, a 404 response and no original policies or backend. Choose a virtual host from step 6 instead of `secure` if necessary. The example assumes new revisions 1, 2 and 3. Check actual IDs after each import.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee apis list` | List API proxies. |
| 2 | Read | `apigee apis get -n orders` | Get an API proxy. |
| 3 | Read | `apigee apis list-revisions -n orders` | List API proxy revisions. |
| 4 | Local | `apigee apis export -n orders -r 4 -O orders-4.zip` | Export an API proxy revision. |
| 5 | Local | `apigee apis pull -n orders -r 4 -e test --work-tree ./download` | Download API proxy with dependencies. |
| 6 | Read | `apigee virtualhosts list -e test` | Pick a virtual host for the temporary endpoint. |
| 7 | Local | `python3 -c 'from pathlib import Path; from tools.smoke import safe_bundle; safe_bundle("apis", Path("orders-4.zip"), "demo-orders", Path("demo-orders"), "secure")'` | Use a fresh output directory. Check the new base path and virtual host before deploying. |
| 8 | Write | `apigee apis deploy -n demo-orders -e test -d ./demo-orders --import-only` | Import revision 1 without deploying it. |
| 9 | Read | `apigee apis list-revisions -n demo-orders` | Confirm the new proxy has only revision 1. |
| 10 | Write | `apigee apis deploy-revision -n demo-orders -e test -r 1` | Deploy the imported revision. |
| 11 | Read | `apigee deployments get -n demo-orders` | Check revision 1 is deployed in test. |
| 12 | Delete | `apigee apis undeploy-revision -n demo-orders -e test -r 1` | Undeploy revision 1. |
| 13 | Write | `apigee apis deploy -n demo-orders -e test -d ./demo-orders` | Import and deploy revision 2. |
| 14 | Write | `apigee apis deploy -n demo-orders -e test -d ./demo-orders --seamless-deploy` | Import revision 3 and replace revision 2. |
| 15 | Read | `apigee deployments get -n demo-orders` | Wait until only revision 3 is deployed. Run the [mask checks](#data-masks) now. |
| 16 | Preview | `apigee apis clean -n demo-orders --save-last 1 --dry-run` | Expect only revision 1. Stop if the preview differs. |
| 17 | Delete | `apigee apis clean -n demo-orders --save-last 1` | Delete revision 1 and retain undeployed revision 2. |
| 18 | Read | `apigee apis list-revisions -n demo-orders` | Expect revisions 2 and 3. |
| 19 | Delete | `apigee apis delete-revision -n demo-orders -r 2` | Delete only the remaining undeployed revision. |
| 20 | Delete | `apigee apis undeploy-revision -n demo-orders -e test -r 3` | Remove the final deployment. |
| Recovery | Delete | `apigee apis force-undeploy-revision -n demo-orders -e test -r 3` | Only if normal undeploy failed and revision 3 is still deployed. |
| 21 | Delete | `apigee apis delete -n demo-orders` | After confirming no deployments remain, delete the test proxy. |
| 22 | Read | `apigee apis list --prefix demo-orders` | Confirm the test name is gone. |

## Shared flows

Choose a source flow and revision from the first three commands. Step 6 builds a sanitized ZIP from the export with a local assignment in place of the original policies. Use an unused flow name and leave it detached from flow hooks. Substitute the revision numbers actually returned.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee sharedflows list` | List shared flows. |
| 2 | Read | `apigee sharedflows get -n audit` | Get shared flow details. |
| 3 | Read | `apigee sharedflows revisions -n audit` | List shared flow revisions. |
| 4 | Read | `apigee sharedflows deployments -n audit` | View shared flow deployments. |
| 5 | Local | `apigee sharedflows export -n audit -r 4 -O audit-4.zip` | Export a shared flow revision. |
| 6 | Local | `python3 -c 'from pathlib import Path; from tools.smoke import safe_bundle; safe_bundle("sharedflows", Path("audit-4.zip"), "demo-audit", Path("demo-audit.zip"))'` | Build the test flow from the original export. |
| 7 | Write | `apigee sharedflows import -n demo-audit -f demo-audit.zip` | Import revision 1. |
| 8 | Read | `apigee sharedflows revisions -n demo-audit` | Confirm revision 1 exists. |
| 9 | Write | `apigee sharedflows deploy -n demo-audit -e test -r 1` | Deploy an existing revision. |
| 10 | Read | `apigee sharedflows deployments -n demo-audit` | Verify revision 1. |
| 11 | Write | `apigee sharedflows deploy -n demo-audit -e test -f demo-audit.zip` | Import and deploy revision 2. This can undeploy revision 1. |
| 12 | Read | `apigee deployments get-shared-flow -n demo-audit` | Wait until only revision 2 is deployed. |
| 13 | Preview | `apigee sharedflows clean -n demo-audit --save-last 0 --dry-run` | Expect only revision 1. Stop if the preview differs. |
| 14 | Delete | `apigee sharedflows clean -n demo-audit --save-last 0` | Remove revision 1. |
| 15 | Read | `apigee sharedflows revisions -n demo-audit` | Confirm only revision 2 remains. |
| 16 | Delete | `apigee sharedflows undeploy -n demo-audit -e test -r 2` | Undeploy revision 2. |
| Optional | Read | `apigee sharedflows flowhook -e test --flow-hook PreProxyFlowHook` | Inspect an existing hook if configured. |

The CLI has no shared flow delete command. Remove the disposable flow in Edge after undeploying it.

## Deployment reports

Run these while the corresponding test revisions are deployed. Check the environment, revision and state against the deploy result.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee deployments get -n demo-orders --revision-name-only --format table` | Get API proxy deployment details. |
| 2 | Read | `apigee deployments get-shared-flow -n demo-audit` | Get shared flow deployment details. |

The alias `get-api-proxy-deployment-details` invokes `get`.

## Key value maps

Use an unused, **unencrypted test map** with dummy values. A push removes remote keys missing from the file. Never push an incomplete export or masked values. Use GnuPG and a temporary passphrase for the local encryption checks. The CLI decrypts the file in memory before syncing. This does not enable Edge encryption at rest.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee keyvaluemaps list -e test` | List key value maps. |
| 2 | Write | `apigee keyvaluemaps create -n demo-settings -e test -b '{"name":"demo-settings","encrypted":false,"entry":[{"name":"region","value":"east"}]}'` | Create a disposable map with a known value. |
| 3 | Local | `apigee keyvaluemaps get -n demo-settings -e test > settings.json` | Save the complete map. Confirm its name and that region is east. |
| 4 | Write | `apigee keyvaluemaps update-entry -n demo-settings -e test --entry-name region --updated-value west` | Change the remote value to exercise the next push. |
| 5 | Write | `apigee keyvaluemaps push -e test -f settings.json` | Restore the plaintext export. |
| 6 | Read | `apigee keyvaluemaps get-value -n demo-settings -e test --entry-name region` | Expect east. |
| 7 | Local | `cp settings.json encrypted.json` | Keep the plaintext export for comparison. |
| 8 | Local | `read -rsp 'Temporary KVM passphrase: ' KVM_SECRET` | Enter a nonempty test passphrase. The next commands pass it as an argument visible to local processes. |
| 9 | Local | `apigee keyvaluemaps encrypt -f encrypted.json --symmetric-key "$KVM_SECRET"` | Encrypt the copy in place. Check for encrypted message markers. |
| 10 | Write | `apigee keyvaluemaps update-entry -n demo-settings -e test --entry-name region --updated-value west` | Change the remote value again. |
| 11 | Write | `apigee keyvaluemaps push -e test -f encrypted.json --symmetric-key "$KVM_SECRET"` | Sync from the encrypted file. |
| 12 | Read | `apigee keyvaluemaps get-value -n demo-settings -e test --entry-name region` | Expect east again. |
| 13 | Local | `apigee keyvaluemaps decrypt -f encrypted.json --symmetric-key "$KVM_SECRET"` | Decrypt the working copy in place. Compare its entries with settings.json. |
| 14 | Local | `unset KVM_SECRET` | Clear the shell variable. |
| 15 | Write | `apigee keyvaluemaps create-entry -n demo-settings -e test --entry-name colour --entry-value blue` | Create a second key. |
| 16 | Read | `apigee keyvaluemaps list-keys -n demo-settings -e test` | Check that both keys are listed. |
| 17 | Delete | `apigee keyvaluemaps delete-entry -n demo-settings -e test --entry-name colour` | Remove the second key. |
| Optional | Write | `apigee keyvaluemaps update -n demo-settings -e test -b "$(cat settings.json)"` | Separate compatibility check only. This command currently calls create and may return a conflict for an existing map. |
| 18 | Delete | `apigee keyvaluemaps delete -n demo-settings -e test` | Delete the disposable map. |
| 19 | Read | `apigee keyvaluemaps list -e test --prefix demo-settings` | Confirm the map is gone. |

## Caches

Prepare `sessions.json` with a fresh `name` of `demo-sessions`. Use a short expiry. Only try clearing a single entry if a test proxy has populated that key. Keep the create body unchanged for the last push.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee caches list -e test` | Check that the test name is available. |
| 2 | Write | `apigee caches create -n demo-sessions -e test -b "$(cat sessions.json)"` | Create a cache. |
| 3 | Read | `apigee caches get -n demo-sessions -e test` | Inspect the new resource. |
| 4 | Local | `apigee caches get -n demo-sessions -e test > before.json` | Save a snapshot for comparison. Use a fresh directory for each group. |
| 5 | Local | `cp sessions.json changed.json` | Edit a supported non-sensitive field in changed.json. Keep the same name. |
| 6 | Write | `apigee caches update -n demo-sessions -e test -b "$(cat changed.json)"` | Apply the changed definition. |
| 7 | Read | `apigee caches get -n demo-sessions -e test` | Verify your change. |
| 8 | Write | `apigee caches push -e test -f sessions.json` | Push the original definition to restore the initial settings. |
| 9 | Read | `apigee caches get -n demo-sessions -e test` | Compare with before.json. |
| Optional | Delete | `apigee caches clear-entry -n demo-sessions -e test --entry demo-key` | Evict your known test key. |
| 10 | Delete | `apigee caches clear -n demo-sessions -e test` | Evict all entries in the disposable cache. |
| 11 | Delete | `apigee caches delete -n demo-sessions -e test` | Delete the test resource. |
| 12 | Read | `apigee caches list -e test` | Check that the test name is gone. |

## Target servers

Prepare `backend.json` with a fresh `name` of `demo-backend`. Use a disabled target with a non-routable test host and no production TLS references. Keep the create body unchanged for the last push.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee targetservers list -e test` | Check that the test name is available. |
| 2 | Write | `apigee targetservers create -n demo-backend -e test -b "$(cat backend.json)"` | Create a TargetServer. |
| 3 | Read | `apigee targetservers get -n demo-backend -e test` | Inspect the new resource. |
| 4 | Local | `apigee targetservers get -n demo-backend -e test > before.json` | Save a snapshot for comparison. Use a fresh directory for each group. |
| 5 | Local | `cp backend.json changed.json` | Edit a supported non-sensitive field in changed.json. Keep the same name. |
| 6 | Write | `apigee targetservers update -n demo-backend -e test -b "$(cat changed.json)"` | Apply the changed definition. |
| 7 | Read | `apigee targetservers get -n demo-backend -e test` | Verify your change. |
| 8 | Write | `apigee targetservers push -e test -f backend.json` | Push the original definition to restore the initial settings. |
| 9 | Read | `apigee targetservers get -n demo-backend -e test` | Compare with before.json. |
| 10 | Delete | `apigee targetservers delete -n demo-backend -e test` | Delete the test resource. |
| 11 | Read | `apigee targetservers list -e test` | Check that the test name is gone. |

## Data masks

Run before deleting `demo-orders`. Use `mask.json` with name `default`. If a mask already exists on this proxy, stop and use a new disposable proxy.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee maskconfigs list` | List data masks for an organization. |
| 2 | Read | `apigee maskconfigs list-api -n demo-orders` | List data masks for an API proxy. |
| 3 | Write | `apigee maskconfigs create-api -n demo-orders -b "$(cat mask.json)"` | Create a data mask for an API proxy. |
| 4 | Read | `apigee maskconfigs get-api -n demo-orders --maskconfig-name default` | Get data mask details for an API proxy. |
| 5 | Write | `apigee maskconfigs push -n demo-orders -f mask.json` | Edit the test mask file, then push the revised settings. |
| 6 | Read | `apigee maskconfigs get-api -n demo-orders --maskconfig-name default` | Get data mask details for an API proxy. |
| 7 | Delete | `apigee maskconfigs delete-api -n demo-orders --maskconfig-name default` | Delete a data mask for an API proxy. |
| 8 | Read | `apigee maskconfigs list-api -n demo-orders` | List data masks for an API proxy. |

## Backups

Each snapshot includes the selected resource types across the specified scope. Organization-wide resources are not limited by `-e`. Use a new private directory for each run. Repeat `--apis` or `-e` to include more types. Run both against the same scope and compare the downloaded resources and any reported errors.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Local | `apigee backups take-snapshot --target-directory ./snapshot --apis apis --apis caches -e test` | Download API proxies and test environment caches. |
| 2 | Local | `apigee backups take-snapshot --target-directory ./snapshot-async --apis apis --apis caches -e test --async` | Repeat asynchronously in a separate directory. |
| 3 | Local | `diff -qr ./snapshot ./snapshot-async` | Investigate differences. Ordering or timestamps can vary. |

## API products

Prepare `orders-product.json` with a fresh `name` of `demo-orders-product`. Restrict the product to test resources. Remove any app associations before deletion. Keep the create body unchanged for the last push.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee apiproducts list` | Check that the test name is available. |
| 2 | Write | `apigee apiproducts create -n demo-orders-product -b "$(cat orders-product.json)"` | Create an API product. |
| 3 | Read | `apigee apiproducts get -n demo-orders-product` | Inspect the new resource. |
| 4 | Local | `apigee apiproducts get -n demo-orders-product > before.json` | Save a snapshot for comparison. Use a fresh directory for each group. |
| 5 | Local | `cp orders-product.json changed.json` | Edit a supported non-sensitive field in changed.json. Keep the same name. |
| 6 | Write | `apigee apiproducts update -n demo-orders-product -b "$(cat changed.json)"` | Apply the changed definition. |
| 7 | Read | `apigee apiproducts get -n demo-orders-product` | Verify your change. |
| 8 | Write | `apigee apiproducts push -f orders-product.json` | Push the original definition to restore the initial settings. |
| 9 | Read | `apigee apiproducts get -n demo-orders-product` | Compare with before.json. |
| 10 | Delete | `apigee apiproducts delete -n demo-orders-product` | Delete the test resource. |
| 11 | Read | `apigee apiproducts list` | Check that the test name is gone. |

## Developers

Use an unused developer email and username. Use a complete developer record in `developer.json` and include a `region` attribute in `attributes.json`. Keep the developer until the app tests finish.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee developers list` | List developers. |
| 2 | Write | `apigee developers create -n dev@example.com --first-name Ada --last-name Lee --user-name demo` | Register a developer. |
| 3 | Read | `apigee developers get -n dev@example.com` | Get developer details. |
| 4 | Write | `apigee developers set-status -n dev@example.com --action active` | Activate or deactivate a developer. |
| 5 | Write | `apigee developers update -n dev@example.com -b "$(cat developer.json)"` | Update a developer. |
| 6 | Read | `apigee developers get -n dev@example.com` | Get developer details. |
| 7 | Write | `apigee developers update-all-attrs -n dev@example.com -b "$(cat attributes.json)"` | Update developer attributes from JSON. |
| 8 | Write | `apigee developers update-attr -n dev@example.com --attribute-name region --updated-value west` | Set a developer attribute. |
| 9 | Read | `apigee developers get-attrs -n dev@example.com` | List developer attributes. |
| 10 | Delete | `apigee developers delete-attr -n dev@example.com --attribute-name region` | Remove a developer attribute. |
| 11 | Read | `apigee developers get-attrs -n dev@example.com` | List developer attributes. |
| Last | Delete | `apigee developers delete -n dev@example.com` | Only after [Apps and keys](#apps-and-keys). Remove the test developer. |

## Apps and keys

Use the developer from [Developers](#developers). Set `name` to `demo-app` in `app.json`. Treat exported app files and credentials as secrets. Use only disposable keys.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee apps list-org-apps` | List apps across the organization. |
| 2 | Read | `apigee apps list --developer dev@example.com` | List apps for a developer. |
| 3 | Write | `apigee apps create -n demo-app --developer dev@example.com -b "$(cat app.json)"` | Create a developer app. |
| 4 | Read | `apigee apps get -n demo-app --developer dev@example.com` | Read the app ID for the next command. |
| 5 | Read | `apigee apps get-org-app -n APP_ID` | Replace APP_ID with the returned app ID. |
| 6 | Read | `apigee developers get-by-app --app-name demo-app` | Verify the developer association. |
| 7 | Write | `apigee apps create-creds -n demo-app --developer dev@example.com` | Create a test key and note the new consumerKey. |
| 8 | Local | `read -rsp 'New consumer key: ' CONSUMER_KEY` | Enter only the new key. |
| 9 | Delete | `apigee apps revoke-creds -n demo-app --developer dev@example.com --consumer-key "$CONSUMER_KEY"` | Revoke an app key. |
| 10 | Write | `apigee apps approve-creds -n demo-app --developer dev@example.com --consumer-key "$CONSUMER_KEY"` | Approve an app key. |
| 11 | Delete | `apigee apps delete-creds -n demo-app --developer dev@example.com --consumer-key "$CONSUMER_KEY"` | Delete an app key. |
| 12 | Local | `unset CONSUMER_KEY` | Clear the shell variable. |
| 13 | Local | `apigee apps get -n demo-app --developer dev@example.com > restore.json` | Save the app including developerId and remaining credentials. Inspect before deletion. |
| 14 | Delete | `apigee apps delete -n demo-app --developer dev@example.com` | Delete the app to free the name for restore. |
| 15 | Write | `apigee apps restore -f restore.json` | Recreate the app using the saved record. |
| 16 | Read | `apigee apps get -n demo-app --developer dev@example.com` | Check the restored app and keys. |
| 17 | Delete | `apigee apps delete -n demo-app --developer dev@example.com` | Delete the restored test app. |
| 18 | Write | `apigee apps create-empty -n demo-app --developer dev@example.com` | Reuse the available name to test creation without an initial key. |
| 19 | Read | `apigee apps get -n demo-app --developer dev@example.com` | Confirm no initial credentials remain. |
| 20 | Delete | `apigee apps delete -n demo-app --developer dev@example.com` | Remove the empty app, then return to developer cleanup. |

## User roles

Use a fresh role and an existing **test organization user** for `--user-email`. A developer record alone does not grant management access. Use `role-permissions.json` granting `get` on `/applications`. Remove the user before testing permissions.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee userroles list` | List roles. |
| 2 | Write | `apigee userroles create -n demo-reader` | Create user roles. |
| 3 | Read | `apigee userroles get -n demo-reader` | Get a role. |
| 4 | Write | `apigee userroles add-user -n demo-reader --user-email dev@example.com` | Add a user to a role. |
| 5 | Read | `apigee userroles get-users -n demo-reader` | List users in a role. |
| 6 | Read | `apigee userroles verify-membership -n demo-reader --user-email dev@example.com` | Verify user membership. |
| 7 | Delete | `apigee userroles remove-user -n demo-reader --user-email dev@example.com` | Remove user from role. |
| 8 | Read | `apigee userroles get-users -n demo-reader` | List users in a role. |
| 9 | Write | `apigee userroles add-permissions -n demo-reader -b "$(cat role-permissions.json)"` | Add permissions to a role. |
| 10 | Read | `apigee userroles list-permissions -n demo-reader` | List permissions for a role. |
| 11 | Read | `apigee userroles get-permissions -n demo-reader` | Get permissions for a role. |
| 12 | Read | `apigee userroles verify-permission -n demo-reader --permission get --resource-path /applications` | Verify role permission on a resource. |
| 13 | Delete | `apigee userroles delete-permission -n demo-reader --permission get --resource-path /applications` | Delete permission from resource. |
| 14 | Write | `apigee userroles add-permissions -n demo-reader -b "$(cat role-permissions.json)"` | Reapply the grant so the next command has a resource to remove. |
| 15 | Delete | `apigee userroles delete-resource -n demo-reader --resource-path /applications` | Delete all permissions for a resource. |
| 16 | Read | `apigee userroles list-permissions -n demo-reader` | List permissions for a role. |
| Last | Delete | `apigee userroles delete -n demo-reader` | Run [Permissions](#permissions) first. Then delete the disposable role. |

## Permissions

Use the empty test role from [User roles](#user-roles). Prepare `permissions.json` with a `resourcePermission` list and `template.json` with `TEAM` in a different test path. Both commands immediately submit grants.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee permissions get -n demo-reader` | Get permissions for a role. |
| 2 | Write | `apigee permissions create -n demo-reader -b "$(cat permissions.json)"` | Create permissions for a role. |
| 3 | Read | `apigee permissions get -n demo-reader` | Get permissions for a role. |
| 4 | Write | `apigee permissions template -n demo-reader -f template.json --placeholder-key TEAM --placeholder-value demo` | Replace TEAM in resource paths and submit. |
| 5 | Read | `apigee permissions get -n demo-reader` | Check the grants, then return to role cleanup. |

The alias `template-permissions` invokes `template`.

## Keystores

Certificate exports print to standard output. Redirect to a new file if you want to save a copy. Choose a store from the list, then use the certificate or alias branch supported by that store.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee keystores list -e test` | List keystores in an environment. |
| 2 | Read | `apigee keystores get -n demo-store -e test` | Get a keystore. |
| 3 | Read | `apigee keystores list-certs -n demo-store -e test` | List certs in a keystore. |
| 4 | Read | `apigee keystores get-cert -n demo-store --cert-name demo-cert -e test` | Get a cert. |
| 5 | Read | `apigee keystores export -n demo-store --cert-name demo-cert -e test` | Export a cert. |
| 6 | Read | `apigee keystores list-aliases -n demo-store -e test` | List aliases. |
| 7 | Read | `apigee keystores get-alias -n demo-store --alias-name demo-alias -e test` | Get alias. |
| 8 | Read | `apigee keystores export-alias -n demo-store --alias-name demo-alias -e test` | Export certificate for alias. |

## References

Choose a name from the listing and substitute it in the get command. Keep the environment the same.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee references list -e test` | List references. |
| 2 | Read | `apigee references get -n demo-ref -e test` | Get a reference. |

## Virtual hosts

Choose a name from the listing and substitute it in the get command. Keep the environment the same.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Read | `apigee virtualhosts list -e test` | List virtual hosts. |
| 2 | Read | `apigee virtualhosts get -n secure -e test` | Get a virtual host. |

## Plugins

Plugins run directly under `apigee`. Only install trusted code. Updating plugins can install Python dependencies. Pruning removes unmanaged Git repositories from `~/.apigee/plugins/`. Choose unused names for the local examples and source key. Review the repository before installing it.

| Step | Effect | Command | What to check |
| --- | --- | --- | --- |
| 1 | Local | `apigee plugins show` | Show configured plugins or plugin information. |
| 2 | Local | `apigee plugins new demo` | Generate a local plugin with the default Click example. |
| 3 | Local | `apigee demo hello "Hello, World!" --format json` | Check the returned JSON. |
| 4 | Local | `apigee plugins new welcome --template minimal` | Generate a greeting command. |
| 5 | Local | `apigee welcome greet Ada` | Check the greeting. |
| 6 | Local | `apigee plugins new lookup --template api` | Generate a JSON client. |
| Optional | Read | `apigee lookup fetch https://api.github.com/repos/python/cpython` | Make a public GitHub request. |
| 7 | Local | `apigee plugins configure` | Edit the plugin source configuration. |
| 8 | Local | `apigee plugins add https://github.com/mdelotavo/apigee-cli-plugins.git --key apigee-cli-plugins` | Add a Git repository URL as a plugin source. |
| 9 | Local | `apigee plugins show` | Show configured plugins or plugin information. |
| 10 | Local | `apigee plugins update -n apigee-cli-plugins` | Clone configured sources and update the named plugin and its dependencies. |
| 11 | Local | `apigee plugins show` | Show configured plugins or plugin information. |
| 12 | Local | `apigee plugins remove apigee-cli-plugins` | Remove a configured source by key or Git URL. |
| Optional | Local | `apigee plugins prune` | Only after reviewing every unmanaged Git directory. This can delete unrelated local repositories. |

Removing a source leaves its checkout on disk. The three generated local plugins also remain available.
