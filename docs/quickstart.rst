Quickstart
==========

.. _Getting Started:
.. _using-saml-authentication:

Connect to Apigee Edge
----------------------

For single sign-on (SSO), run ``apigee configure`` and enter your email,
identity zone and organization. Use ``none`` for the password, leave the
MFA key blank and answer **no** to the OAuth prompt. Leave the prefix
blank to see all resources.

.. code-block:: bash

   apigee configure
   apigee apis list

When prompted, sign in through your browser and paste the temporary
authentication code into the terminal. If the browser does not open,
follow the URL printed by the CLI.

.. _using-saml-with-automated-tasks:

Profiles and automation
~~~~~~~~~~~~~~~~~~~~~~~

The CLI saves settings in ``~/.apigee/credentials``. It uses the
``default`` profile unless you select another one with ``-P``.

.. code-block:: bash

   apigee configure -P staging
   apigee apis list -P staging

For an existing SSO account, you can also supply settings through the
environment. Saved profile values take precedence over these variables.

.. code-block:: bash

   export APIGEE_USERNAME="you@example.com"
   export APIGEE_PASSWORD="none"
   export APIGEE_ZONENAME="your-zone"
   export APIGEE_ORG="your-org"

For a machine user, supply the machine account credentials and set
``APIGEE_CLI_IS_MACHINE_USER=true`` to bypass the browser prompt.
Unset it before returning to interactive SSO.

.. _deploy-api-proxy-bundles:

Deploy a proxy or shared flow
-----------------------------

**API proxies** use a directory. If your bundle contains
``orders/apiproxy/``, pass ``./orders``. The CLI creates the ZIP.

.. code-block:: bash

   apigee apis deploy -n orders -e test -d ./orders

Use ``--import-only`` to upload without deploying, or ``--seamless-deploy``
to replace the deployed revision with a grace period. These options are
mutually exclusive.

**Shared flows** use a ZIP containing ``sharedflowbundle/`` or an existing
revision number. Choose one of the following commands for the target
environment. Deployment can undeploy other revisions in that environment.

.. code-block:: bash

   apigee sharedflows deploy -n audit -e test -f audit.zip
   apigee sharedflows deploy -n audit -e test -r 4

.. _cleaning-up-undeployed-revisions:

Clean up undeployed revisions
-----------------------------

Preview which revisions of ``orders`` would be deleted while keeping
the three newest undeployed revisions. Revisions deployed in any
environment are preserved.

.. code-block:: bash

   apigee apis clean -n orders --save-last 3 --dry-run

Remove ``--dry-run`` only when you want to delete the listed revisions.

.. _push-commands:

Sync environment resources
--------------------------

Each ``push`` reads the resource name from a JSON file and creates or
updates that resource in the selected environment.

.. warning::

   A key value map (KVM) push deletes remote keys missing from the local
   ``entry`` list. Check that the file contains every key you want to keep.

.. code-block:: bash

   apigee keyvaluemaps push -e test -f settings.json
   apigee targetservers push -e test -f backend.json
   apigee caches push -e test -f sessions.json

Back up resources
-----------------

Omit ``--apis`` to back up all supported resource types. Use ``--async``
to run the same backup concurrently.

.. code-block:: bash

   apigee backups take-snapshot --target-directory ./snapshot -e test
   apigee backups take-snapshot --target-directory ./snapshot-async -e test --async

The ``-e test`` option limits caches, KVMs and target servers to ``test``.
API proxies, products, developers, apps and user roles are organization-wide.
Without ``-e``, the CLI includes both ``test`` and ``prod``. Keep snapshots
private because they can contain app credentials.

Both modes page through products, developers and developer apps. When a
KVM reaches the Edge Public Cloud limit of 1,000 entries per response,
the CLI lists keys and fetches missing entries individually. Verify the
entry count before using a large map for a restore.

.. _create-a-plugin:

Create a plugin
---------------

Plugins add commands directly under ``apigee``. The default template
includes a ``hello`` command with examples of Click options and file handling.

.. code-block:: bash

   apigee plugins new demo
   apigee demo hello "Hello, World!" --format json

Use ``--template minimal`` for a greeting or ``--template api`` for a JSON
client. Underscores in the plugin name become hyphens in the command.

.. code-block:: bash

   apigee plugins new welcome --template minimal
   apigee welcome greet Ada

   apigee plugins new repo_info --template api
   apigee repo-info fetch https://api.github.com/repos/python/cpython

To transfer a plugin, copy its directory into ``~/.apigee/plugins/`` on
the destination system and install its dependencies.
