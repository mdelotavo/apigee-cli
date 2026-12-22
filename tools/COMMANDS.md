# Apigee CLI manual command reference

Choose one example at a time. These are independent commands for Bash or WSL, not a script.
For interactive selection and isolated test copies, see the [smoke test guide](README.md).

> **Manual commands act directly on the named resources.** They do not create isolated copies, ask for confirmation or undo changes. Use a test organization, a disposable environment and resources you own. Replace `test`, sample names, revision numbers and file paths before running anything.

## Using the examples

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

| Effect | Command | Purpose |
| --- | --- | --- |
| Local | `apigee configure` | Configure Apigee Edge credentials. |

## Authentication

Token commands can print credentials or refresh local token files. Keep terminal output private.

| Effect | Command | Purpose |
| --- | --- | --- |
| Local | `apigee auth get-access-token` | Request an access token. |
| Local | `apigee auth view-access-token` | Display the current token or encoded basic credentials. |
| Local | `apigee auth clear` | Remove cached access and refresh tokens. |

## API proxies

For `-d ./orders`, the bundle directory must contain `apiproxy/`. The CLI builds the ZIP. Pull also downloads referenced KVMs, caches and target servers. Use an empty work tree.

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee apis get -n orders` | Get an API proxy. |
| Read | `apigee apis list` | List API proxies. |
| Read | `apigee apis list-revisions -n orders` | List API proxy revisions. |
| Local | `apigee apis export -n orders -r 4 -O orders-4.zip` | Export an API proxy revision. |
| Local | `apigee apis pull -n orders -r 4 -e test --work-tree ./download` | Download API proxy with dependencies. |
| Write | `apigee apis deploy-revision -n orders -e test -r 4` | Deploy a revision of an API proxy. |
| Write | `apigee apis deploy -e test -n orders -d ./orders` | Import and deploy an API proxy from a directory containing apiproxy/. ZIP files are not accepted. |
| Write | `apigee apis deploy -n orders -e test -d ./orders --import-only` | Import without deploying. |
| Write | `apigee apis deploy -n orders -e test -d ./orders --seamless-deploy` | Deploy with override and a grace period. |
| Delete | `apigee apis delete-revision -n orders -r 4` | Delete a revision of an API proxy. |
| Preview | `apigee apis clean -n orders --save-last 3 --dry-run` | Preview deletions while retaining the newest three undeployed revisions. |
| Delete | `apigee apis clean -n orders --save-last 3` | Delete eligible revisions after checking the preview. |
| Delete | `apigee apis delete -n orders` | Delete an API proxy. |
| Delete | `apigee apis undeploy-revision -n orders -e test -r 4` | Undeploy an API proxy revision. |
| Delete | `apigee apis force-undeploy-revision -n orders -e test -r 4` | Force undeploy an API proxy revision. |

## Shared flows

Use a ZIP containing `sharedflowbundle/` or choose an existing revision. Deployment can undeploy other revisions in the environment.

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee sharedflows list` | List shared flows. |
| Read | `apigee sharedflows get -n audit` | Get shared flow details. |
| Read | `apigee sharedflows revisions -n audit` | List shared flow revisions. |
| Read | `apigee sharedflows deployments -n audit` | View shared flow deployments. |
| Read | `apigee sharedflows flowhook -e test --flow-hook PreProxyFlowHook` | Get flow hook shared flow. |
| Local | `apigee sharedflows export -n audit -r 4 -O audit-4.zip` | Export a shared flow revision. |
| Write | `apigee sharedflows import -f audit.zip -n audit` | Import a shared flow ZIP as a new revision. |
| Write | `apigee sharedflows deploy -e test -n audit -r 4` | Deploy an existing revision or import and deploy a shared flow ZIP. Supply exactly one of -r or -f. |
| Write | `apigee sharedflows deploy -n audit -e test -f audit.zip` | Import a ZIP and deploy the new revision. |
| Delete | `apigee sharedflows undeploy -e test -n audit -r 4` | Undeploy a shared flow revision. |
| Preview | `apigee sharedflows clean -n audit --save-last 3 --dry-run` | Preview deletions while retaining the newest three undeployed revisions. |
| Delete | `apigee sharedflows clean -n audit --save-last 3` | Delete eligible revisions after checking the preview. |

## Deployment reports

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee deployments get -n orders --revision-name-only --format table` | Get API proxy deployment details. |
| Read | `apigee deployments get-shared-flow -n audit` | Get shared flow deployment details. |

The alias `get-api-proxy-deployment-details` invokes `get`.

## Key value maps

**Push deletes remote entries missing from the local file.** Work on a copy for encryption and decryption. Set `KVM_SECRET` privately. Its value can be visible to other processes in command arguments.

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee keyvaluemaps get -n settings -e test` | Get a key value map. |
| Read | `apigee keyvaluemaps list -e test` | List key value maps. |
| Read | `apigee keyvaluemaps get-value -n settings -e test --entry-name region` | Get a key value. |
| Read | `apigee keyvaluemaps list-keys -n settings -e test` | List keys in a KVM. |
| Local | `apigee keyvaluemaps encrypt -f settings.json --symmetric-key "$KVM_SECRET"` | Encrypt KVM values in place. |
| Local | `apigee keyvaluemaps decrypt -f settings.json --symmetric-key "$KVM_SECRET"` | Decrypt KVM values in place. |
| Write | `apigee keyvaluemaps create -n settings -e test -b "$(cat settings.json)"` | Create a key value map. |
| Write | `apigee keyvaluemaps update -n settings -e test -b "$(cat settings.json)"` | Update a key value map. |
| Write | `apigee keyvaluemaps create-entry -n settings -e test --entry-name region --entry-value east` | Create a KVM entry. |
| Write | `apigee keyvaluemaps update-entry -n settings -e test --entry-name region --updated-value west` | Update a KVM entry. |
| Write | `apigee keyvaluemaps push -e test -f settings.json` | Sync a KVM from JSON. Remote entries absent from the file are deleted. |
| Delete | `apigee keyvaluemaps delete -n settings -e test` | Delete a key value map. |
| Delete | `apigee keyvaluemaps delete-entry -n settings -e test --entry-name region` | Delete a KVM entry. |

## Caches

`clear` evicts all entries. `delete` removes the cache itself.

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee caches get -n sessions -e test` | Get cache details. |
| Read | `apigee caches list -e test` | List caches. |
| Write | `apigee caches create -n sessions -e test -b "$(cat sessions.json)"` | Create a cache. |
| Write | `apigee caches update -n sessions -e test -b "$(cat sessions.json)"` | Update a cache. |
| Write | `apigee caches push -e test -f sessions.json` | Push cache (create/update). |
| Delete | `apigee caches clear -n sessions -e test` | Clear all cache entries. |
| Delete | `apigee caches clear-entry -n sessions -e test --entry demo-key` | Clear a cache entry. |
| Delete | `apigee caches delete -n sessions -e test` | Delete a cache. |

## Target servers

Changing a target server can affect every proxy that uses it.

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee targetservers list -e test` | List TargetServers. |
| Read | `apigee targetservers get -n backend -e test` | Get a TargetServer. |
| Write | `apigee targetservers create -n backend -e test -b "$(cat backend.json)"` | Create a TargetServer. |
| Write | `apigee targetservers update -n backend -e test -b "$(cat backend.json)"` | Update a TargetServer. |
| Write | `apigee targetservers push -e test -f backend.json` | Push TargetServer (create/update). |
| Delete | `apigee targetservers delete -n backend -e test` | Delete a TargetServer. |

## Data masks

Here `-n orders` selects the proxy. The JSON file supplies the mask name.

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee maskconfigs get-api -n orders --maskconfig-name default` | Get data mask details for an API proxy. |
| Read | `apigee maskconfigs list-api -n orders` | List data masks for an API proxy. |
| Read | `apigee maskconfigs list` | List data masks for an organization. |
| Write | `apigee maskconfigs create-api -n orders -b "$(cat mask.json)"` | Create a data mask for an API proxy. |
| Write | `apigee maskconfigs push -n orders -f mask.json` | Push data mask config (create/update). |
| Delete | `apigee maskconfigs delete-api -n orders --maskconfig-name default` | Delete a data mask for an API proxy. |

## Backups

Each snapshot includes the selected resource types across the specified scope. Organization-wide resources are not limited by `-e`. Use a new private directory for each run. Repeat `--apis` or `-e` to include more types.

| Effect | Command | Purpose |
| --- | --- | --- |
| Local | `apigee backups take-snapshot --target-directory ./snapshot --apis apis --apis caches -e test` | Download API proxies and test environment caches. |
| Local | `apigee backups take-snapshot --target-directory ./snapshot-async --apis apis -e test --async` | Run the proxy backup asynchronously. |

## API products

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee apiproducts get -n orders-product` | Get an API product. |
| Read | `apigee apiproducts list` | List API products. |
| Write | `apigee apiproducts create -n orders-product -b "$(cat orders-product.json)"` | Create an API product. |
| Write | `apigee apiproducts update -n orders-product -b "$(cat orders-product.json)"` | Update an API product. |
| Write | `apigee apiproducts push -f orders-product.json` | Push API product (create/update). |
| Delete | `apigee apiproducts delete -n orders-product` | Delete an API product. |

## Developers

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee developers get -n dev@example.com` | Get developer details. |
| Read | `apigee developers get-by-app --app-name demo-app` | Find a developer by app name. |
| Read | `apigee developers list` | List developers. |
| Read | `apigee developers get-attrs -n dev@example.com` | List developer attributes. |
| Write | `apigee developers create -n dev@example.com --first-name Ada --last-name Lee --user-name demo` | Register a developer. |
| Write | `apigee developers set-status -n dev@example.com --action active` | Activate or deactivate a developer. |
| Write | `apigee developers update -n dev@example.com -b "$(cat developer.json)"` | Update a developer. |
| Write | `apigee developers update-attr -n dev@example.com --attribute-name region --updated-value west` | Set a developer attribute. |
| Write | `apigee developers update-all-attrs -n dev@example.com -b "$(cat attributes.json)"` | Update developer attributes from JSON. |
| Delete | `apigee developers delete -n dev@example.com` | Delete a developer. |
| Delete | `apigee developers delete-attr -n dev@example.com --attribute-name region` | Remove a developer attribute. |

## Apps and keys

Use the developer email for `--developer` and an app ID for `get-org-app`. Set `CONSUMER_KEY` privately. Rotating or revoking credentials can interrupt clients.

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee apps get -n demo-app --developer dev@example.com` | Get a developer app. |
| Read | `apigee apps list-org-apps` | List apps across the organization. |
| Read | `apigee apps get-org-app -n APP_ID` | Get an organization app by ID. |
| Read | `apigee apps list --developer dev@example.com` | List apps for a developer. |
| Write | `apigee apps create -n demo-app --developer dev@example.com -b "$(cat app.json)"` | Create a developer app. |
| Write | `apigee apps create-empty -n demo-app --developer dev@example.com` | Create an app and remove its initial key. |
| Write | `apigee apps approve-creds -n demo-app --developer dev@example.com --consumer-key "$CONSUMER_KEY"` | Approve an app key. |
| Write | `apigee apps create-creds -n demo-app --developer dev@example.com` | Create credentials for a developer app. |
| Write | `apigee apps restore -f app.json` | Restore an app from JSON. |
| Delete | `apigee apps delete -n demo-app --developer dev@example.com` | Delete a developer app. |
| Delete | `apigee apps delete-creds -n demo-app --developer dev@example.com --consumer-key "$CONSUMER_KEY"` | Delete an app key. |
| Delete | `apigee apps revoke-creds -n demo-app --developer dev@example.com --consumer-key "$CONSUMER_KEY"` | Revoke an app key. |

## User roles

Use a disposable role. Membership and permission changes take effect on the named role.

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee userroles get -n demo-reader` | Get a role. |
| Read | `apigee userroles list` | List roles. |
| Read | `apigee userroles get-users -n demo-reader` | List users in a role. |
| Read | `apigee userroles verify-membership -n demo-reader --user-email dev@example.com` | Verify user membership. |
| Read | `apigee userroles get-permissions -n demo-reader` | Get permissions for a role. |
| Read | `apigee userroles list-permissions -n demo-reader` | List permissions for a role. |
| Read | `apigee userroles verify-permission -n demo-reader --permission get --resource-path /applications` | Verify role permission on a resource. |
| Write | `apigee userroles create -n demo-reader` | Create user roles. |
| Write | `apigee userroles add-user -n demo-reader --user-email dev@example.com` | Add a user to a role. |
| Write | `apigee userroles add-permissions -n demo-reader -b "$(cat role-permissions.json)"` | Add permissions to a role. |
| Delete | `apigee userroles delete -n demo-reader` | Delete a role. |
| Delete | `apigee userroles remove-user -n demo-reader --user-email dev@example.com` | Remove user from role. |
| Delete | `apigee userroles delete-permission -n demo-reader --permission get --resource-path /applications` | Delete permission from resource. |
| Delete | `apigee userroles delete-resource -n demo-reader --resource-path /applications` | Delete all permissions for a resource. |

## Permissions

The template command reads a JSON file and submits the resulting permissions immediately.

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee permissions get -n demo-reader` | Get permissions for a role. |
| Write | `apigee permissions create -n demo-reader -b "$(cat permissions.json)"` | Create permissions for a role. |
| Write | `apigee permissions template -n demo-reader -f permissions.json --placeholder-key TEAM --placeholder-value demo` | Create permissions using a template file. |

The alias `template-permissions` invokes `template`.

## Keystores

Certificate exports print to standard output. Redirect to a new file if you want to save a copy.

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee keystores list -e test` | List keystores in an environment. |
| Read | `apigee keystores get -n demo-store -e test` | Get a keystore. |
| Read | `apigee keystores list-certs -n demo-store -e test` | List certs in a keystore. |
| Read | `apigee keystores get-cert -n demo-store --cert-name demo-cert -e test` | Get a cert. |
| Read | `apigee keystores export -n demo-store --cert-name demo-cert -e test` | Export a cert. |
| Read | `apigee keystores list-aliases -n demo-store -e test` | List aliases. |
| Read | `apigee keystores get-alias -n demo-store --alias-name demo-alias -e test` | Get alias. |
| Read | `apigee keystores export-alias -n demo-store --alias-name demo-alias -e test` | Export certificate for alias. |

## References

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee references list -e test` | List references. |
| Read | `apigee references get -n demo-ref -e test` | Get a reference. |

## Virtual hosts

| Effect | Command | Purpose |
| --- | --- | --- |
| Read | `apigee virtualhosts list -e test` | List virtual hosts. |
| Read | `apigee virtualhosts get -n secure -e test` | Get a virtual host. |

## Plugins

Plugins run directly under `apigee`. Only install trusted code. Updating plugins can install Python dependencies. Pruning removes unmanaged Git repositories from `~/.apigee/plugins/`.

| Effect | Command | Purpose |
| --- | --- | --- |
| Local | `apigee plugins configure` | Edit the plugin source configuration. |
| Local | `apigee plugins add https://github.com/mdelotavo/apigee-cli-plugins.git --key apigee-cli-plugins` | Add a Git repository URL as a plugin source. |
| Local | `apigee plugins remove apigee-cli-plugins` | Remove a configured source by key or Git URL. |
| Local | `apigee plugins update -n apigee-cli-plugins` | Clone configured sources and update the named plugin and its dependencies. |
| Local | `apigee plugins show` | Show configured plugins or plugin information. |
| Local | `apigee plugins prune` | Remove unmanaged plugin repositories. |
| Local | `apigee plugins new demo` | Generate a local plugin with the default Click example. |
| Local | `apigee plugins new welcome --template minimal` | Generate a greeting command. |
| Local | `apigee plugins new lookup --template api` | Generate a JSON client. |

After creating the corresponding plugins, their commands are available directly. The last example makes an external HTTP request.

```sh
apigee demo hello "Hello, World!" --format json
apigee welcome greet Ada
apigee lookup fetch https://api.github.com/repos/python/cpython
```
