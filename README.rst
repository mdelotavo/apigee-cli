==========
apigee-cli
==========

|Python version| |Downloads| |License|


------------------
Maintenance Status
------------------
**This tool is no longer actively maintained.**

It remains usable, but no new features or fixes are planned.

If you encounter any broken versions, please report them via the `Forked`_ repository, thanks.


------------------------------
Authentication Support Notice
------------------------------
We exclusively use **SSO**.

**Basic** and **MFA** authentication may still work, but they are **no longer tested or guaranteed**.


--------
Overview
--------
The Apigee Edge command-line interface is an **unofficial Python CLI** built to simplify and automate Apigee API usage.

- Originally built for **Darumatic clients**
- Designed for **Apigee Edge**
- Supports common API management workflows


---------
Changelog
---------

**Major refactoring through August 2026**

- **Manually verified at the time.** SSO login, ``apis deploy`` and
  ``apis pull``. The ``list`` and ``get`` commands worked for API proxies,
  KVMs, caches, target servers, shared flows and apps. The ``push`` and
  ``delete`` commands worked for KVMs, caches and target servers.
- **Limited testing.** Core backups and the new ``--async`` mode appeared
  to work. A fix restored user role downloads during backups. Basic and
  MFA authentication were not actively tested.

**21 December 2026**

- **Fix.** ``apigee userroles add-permissions`` now posts to the role's
  ``/permissions`` endpoint. Requests previously failed at ``/resourcepermissions``.
- **Fix.** ``apis clean`` now reads deployed revision IDs correctly across
  environments. Use ``--dry-run`` to preview deletions and ``--save-last N``
  to retain the newest N undeployed revisions.
- **Automated tests.** Added offline checks for command help, HTTP methods,
  role permissions, bundle handling, synchronous and asynchronous backups,
  plugin generation, log rotation and the management examples below.
  These tests use mocked services and do not verify a live Edge organization.
- **Implementation.** Replaced internal attribute containers with dataclasses,
  isolated each backup's snapshot and kept recent log lines within the size limit.
- **CLI and documentation.** Clarified deployment inputs, plugin transfer
  instructions and command options. Added common management examples.

**22 December 2026**

- **Fix.** Fixed multipart ZIP uploads for ``sharedflows import`` and
  ``sharedflows deploy -f`` by letting Requests set the multipart boundary.
- **Plugins.** ``apigee plugins new NAME`` now offers ``default``, ``minimal``
  and ``api`` templates via ``--template`` and prints examples tailored to
  the generated plugin.
- **Smoke testing.** Replaced ``tools/full_test.sh`` with ``tools/smoke.py``.
  Select resources to download or opt into backups. The script is read-only
  by default. With ``--writes`` and confirmation, it tests deployments,
  pushes and revision cleanup on temporary copies, then attempts to remove them.
- **Automated tests.** Added offline checks for shared flow uploads, write
  isolation, interrupted operations and cleanup failures using mocked services.
- **Documentation.** Updated the quickstart and plugin examples. Added
  ``tools/COMMANDS.md`` with step-by-step manual tests for each resource type.

**23 December 2026**

- **Backups.** Both synchronous and asynchronous backups now fetch all
  pages of API products, developers and developer apps. For KVMs with
  1,000 or more entries, backups list the keys and fetch any entries
  missing from the initial response.
- **User role backups.** Asynchronous backups now use the same permissions
  array in ``resource_permissions.json`` and the same two-space indentation
  in ``users.json`` as synchronous backups.
- **Keystore exports.** ``keystores export`` and ``keystores export-alias``
  now send ``Accept: */*`` to avoid HTTP 406 errors when Edge returns
  certificate data instead of JSON.
- **Automated tests.** Added offline checks for overlapping pages, prefix
  filtering, stalled pagination and a KVM with 1,001 entries.
  A regression test compares both user role files byte for byte across modes.
  Another checks that both exports accept any response format while
  certificate metadata requests still ask for JSON.
- **Documentation.** Added an Issues section with examples and workarounds
  for unused options, expanded list filtering and Edge response limits.

-----------
Deprecation
-----------
This tool was designed for **Apigee Edge**, which is being phased out in favor of **Apigee X (ApigeeX)**.

No major enhancements for ApigeeX compatibility are planned.


--------------
Recommendation
--------------
For new implementations, consider:

- Official Google Cloud / Apigee tooling
- Direct ApigeeX API usage
- Modern CI/CD integrations

This CLI is best suited for:

- Legacy automation
- Transitional environments
- Existing scripts that depend on it

------------
Installation
------------

The easiest way to install apigee-cli is to use `pip`_ in a ``virtualenv``::

    $ pip install apigeecli

or, if you are not installing in a ``virtualenv``, to install globally::

    $ sudo pip install apigeecli

or for your user::

    $ pip install --user apigeecli

If you have the apigee-cli installed and want to upgrade to the latest version you can run::

    $ pip install --upgrade apigeecli

---------------
Getting Started
---------------

Before using apigee-cli, you need to tell it about your Apigee Edge credentials. You can do this in three ways:

* Environment variables
* Config file
* Command-line arguments

The steps below show how to use command-line arguments to configure your Apigee Edge credentials.

^^^^^^^^^^^^^^^^^^^^
Basic authentication
^^^^^^^^^^^^^^^^^^^^

::

    $ apigee configure -P default -u MY_EMAIL -p MY_PASS -o MY_ORG -mfa '' -z '' --no-token --prefix ''

^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Multi-factor authentication (MFA)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

::

    $ apigee configure -P default -u MY_EMAIL -p MY_PASS -o MY_ORG -mfa MY_KEY -z '' --no-token --prefix ''

^^^^^^^^^^^^^^^^^^
SSO authentication
^^^^^^^^^^^^^^^^^^

::

    $ apigee configure -P default -u MY_EMAIL -p none -o MY_ORG -mfa '' -z MY_ZONENAME --no-token --prefix ''

If you are not currently signed in by your identity provider, you will be prompted to sign in::

    $ apigee apis list
    SSO authorization page has automatically been opened in your default browser.
    Follow the instructions in the browser to complete this authorization request.

    If your browser did not automatically open, go to the following URL and sign in:

    https://{zoneName}.login.apigee.com/passcode

    then copy the Temporary Authentication Code.

    Please enter the Temporary Authentication Code:

``zoneName`` will be the ``Identity zone name`` you previously configured.

Refer to the official Apigee documentation to learn more about how to `Access the Edge API with SAML`_.

^^^^^^^^^^^^^^^^^^^^^^^^
Testing your credentials
^^^^^^^^^^^^^^^^^^^^^^^^

Run the following command to get a list of API proxies in your ``default`` Apigee organization::

    $ apigee apis list
    ["helloworld", "oauth"]

^^^^^^^^^^^^^^^^^^^
Management examples
^^^^^^^^^^^^^^^^^^^

See the `full command reference`_ for commands grouped by resource, with
step-by-step examples and labels showing which commands change or delete data.

These examples use your configured organization and the ``test`` environment.
Replace the sample names and revision numbers before running them. Deployment
can replace other revisions in the selected environment.

**API proxies**. Place the ``apiproxy/`` folder inside ``orders/``. Pass the
parent directory to ``deploy``, which creates the ZIP for you. Add
``--import-only`` to upload without deploying::

    apigee apis list
    apigee apis get -n orders
    apigee apis deploy -e test -n orders -d ./orders
    apigee apis list-revisions -n orders
    apigee apis deploy-revision -e test -n orders -r 4
    apigee deployments get -n orders

**Shared flows**. Choose one deployment source. Use ``-f`` to import a ZIP
containing ``sharedflowbundle/`` or ``-r`` to deploy an existing revision::

    apigee sharedflows list
    apigee sharedflows revisions -n audit
    apigee sharedflows deploy -e test -n audit -f audit.zip
    apigee sharedflows deploy -e test -n audit -r 4
    apigee sharedflows deployments -n audit

**Environment resources**. Each push reads the resource name from a JSON
file. Review the complete ``entry`` list before pushing a KVM. Sync removes
remote keys missing from the local file. Target server and cache pushes
create or update the named resource::

    apigee keyvaluemaps list -e test
    apigee keyvaluemaps get -e test -n settings
    apigee keyvaluemaps push -e test -f settings.json
    apigee targetservers get -e test -n backend
    apigee targetservers push -e test -f backend.json
    apigee caches list -e test
    apigee caches push -e test -f sessions.json

**Organization resources**::

    apigee apiproducts list
    apigee developers list
    apigee userroles list

Use ``apigee COMMAND SUBCOMMAND --help`` for options or see the
`full documentation <https://mdelotavo.github.io/apigee-cli/>`_.

^^^^^^^^^^^^^^^
Troubleshooting
^^^^^^^^^^^^^^^

If you encounter issues with commands, check the log file for detailed debug information and error messages::

    ~/.apigee/exceptions.log

This file can help diagnose installation problems, missing dependencies, or errors related to Apigee Edge.

You can also use the verbose flags ``-v`` or ``-vv`` with commands to see more detailed request information.

~~~~~~~~~~~~~~~~
SSL / TLS Issues
~~~~~~~~~~~~~~~~

If you encounter SSL errors such as:

::

    requests.adapters.SSLError

As a workaround, you can disable SSL verification by setting the following environment variable.

::

    export APIGEE_CLI_ENABLE_SSL_VERIFY=false


.. -------------
.. Running Tests
.. -------------

.. This project uses `unittest` for testing its codebase. In order to run the tests, you will need to install the `coverage.py` tool. You can install it using pip:

.. .. code-block:: bash

..    pip install coverage

.. Once `coverage.py` is installed, you can run the tests using the `runtests` script:

.. .. code-block:: bash

..    ./runtests

.. This script will run all the tests in the `tests` directory and generate a coverage report.

.. ---------------
.. Code Formatting
.. ---------------

.. You can use the following helper alias to format the codebase using ``yapf``:

.. .. code-block:: bash

..    alias fmt='python -m yapf -ir --style="{based_on_style: pep8, column_limit: 160, continuation_indent_width: 2, split_before_first_argument: false, split_arguments_when_comma_terminated: false, split_before_logical_operator: false, allow_split_before_dict_value: false, coalesce_brackets: true, dedent_closing_brackets: true, blank_lines_around_top_level_definition: 2}"'

.. Then run:

.. .. code-block:: bash

..    fmt apigee/

.. -------------------------------------
.. Plugins (Remote Installation Example)
.. -------------------------------------

.. The following demonstrates how to install plugins from a remote repository (example plugins repo).

.. You can configure plugin sources in three ways: a one-liner, manual config, or via the CLI.

-------
Plugins
-------

The plugin system was designed for clients in large organisations to extend ``apigeecli`` with custom workflows and easily distribute reusable tools across teams.

Typical use cases include:

- Self-service generation and deployment of API proxies from OpenAPI specifications
- Integration with and automated provisioning of CI/CD pipelines
- Validation of custom ``apiproxy`` policies against organisational standards
- Security scanning of API resources using Apigee Edge Admin APIs
- Operational and governance tooling built on top of existing platform APIs

Plugin repositories are configured as sources. The CLI can add, remove, edit,
install, update, and inspect these sources.


^^^^^^^^^^^^^^^^^^^^^^^^
Configure plugin sources
^^^^^^^^^^^^^^^^^^^^^^^^

Add a plugin source:

::

   apigee plugins add https://github.com/mdelotavo/apigee-cli-plugins.git

By default, the repository name is used as the source key. To specify your own
key:

::

   apigee plugins add https://github.com/mdelotavo/apigee-cli-plugins.git --key example

Remove a configured plugin source by key or URL:

::

   apigee plugins remove apigee-cli-plugins

   apigee plugins remove https://github.com/mdelotavo/apigee-cli-plugins.git

For bulk edits, you can edit the configuration directly:

::

   apigee plugins configure

To automatically apply configuration changes after saving (install new plugins,
update existing plugins, and prune removed repositories):

::

   apigee plugins configure -a

You can also edit the configuration manually in
``~/.apigee/plugins/config``:

::

   [sources]
   apigee-cli-plugins = https://github.com/mdelotavo/apigee-cli-plugins.git


^^^^^^^^^^^^^^^^^^^^^^^^^^
Install and manage plugins
^^^^^^^^^^^^^^^^^^^^^^^^^^

Install new plugins and update existing ones:

::

   apigee plugins update

Inspect configured and installed plugins:

::

   apigee plugins show
   apigee plugins show -n apigee-cli-plugins

Remove plugin repositories that are no longer configured:

::

   apigee plugins prune

If you first remove a source with ``apigee plugins remove``, running
``apigee plugins prune`` will remove the corresponding local repository.

If one or more dependencies could not be installed automatically, the CLI
will report the failures and display the appropriate ``pip`` command to install
the remaining packages manually.

^^^^^^^^^^^^^^^^
Creating plugins
^^^^^^^^^^^^^^^^

Plugins register directly under ``apigee``. Choose a name that does not
conflict with a built-in command. Underscores in the directory name become
hyphens in the command name.

The default template demonstrates Click arguments, options and file handling.

Create a new local plugin::

   apigee plugins new test

Show the generated command help::

   apigee test hello --help

Run the example command::

   apigee test hello \
      "Hello, World!" \
      --count 3 \
      --format json \
      -vv \
      --enabled \
      --tag alpha \
      --tag beta

For a minimal greeting or a JSON API client, select a template::

   apigee plugins new welcome --template minimal
   apigee welcome greet Ada

   apigee plugins new repo_info --template api
   apigee repo-info fetch https://api.github.com/repos/python/cpython

To use a plugin on another system, copy its entire directory into
``~/.apigee/plugins/`` on that system and install its dependencies.

Edit the generated source code::

   vim ~/.apigee/plugins/test/plugin_*.py

------
Issues
------

**Required but unused names**

The following commands require ``-n`` (``--name``) but take the resource name
from the JSON supplied to ``-b`` (``--body``):

* ``apigee apiproducts create``
* ``apigee apps create``
* ``apigee keyvaluemaps create``
* ``apigee targetservers create``

The CLI does not compare the two names. For example, this command requests
creation of ``orders-v2`` even though ``-n`` says ``orders-v1``::

   apigee targetservers create -e test -n orders-v1 \
     -b '{"name":"orders-v2","host":"orders.example.org","port":443,"isEnabled":false}'

Set both names to the same value. If you already have a JSON file, you can
use ``jq`` to read the name from it::

   apigee targetservers create -e test -n "$(jq -r .name server.json)" -b "$(cat server.json)"

For ``apigee caches create``, the CLI sends ``-n`` as a query parameter.

**Apps list silently ignores pagination with** ``--expand``

Suppose a developer has three apps in order: ``billing``, ``orders`` and
``shipping``. You want details for just ``orders`` and ``shipping``::

   apigee apps list --developer dev@example.org --expand --count 2 --startkey orders

Edge does not support pagination with expanded details. The CLI accepts
``--count`` and ``--startkey`` but silently ignores both, so you can get
all three apps, including ``billing``. A script that changes ``--startkey``
to fetch the next page can keep processing the same apps and miss others.

**Limit on Edge Public Cloud.** The
`developer apps API <https://apidocs.apigee.com/docs/developer-apps/1/routes/organizations/%7Borg_name%7D/developers/%7Bdeveloper_email%7D/apps/get>`_
documents a maximum of 100 apps per request, with no stated exception for
``--expand``. If a developer has 150 apps, an expanded list could omit 50.
For a complete inventory, page through app names without ``--expand`` using
``--count 100`` and ``--startkey``, then run ``apps get`` for each unique name.

To retrieve just the two names, omit ``--expand``::

   apigee apps list --developer dev@example.org --count 2 --startkey orders

For details, run ``apigee apps get --developer dev@example.org -n orders``
and repeat for ``shipping``.

**Large key value maps**

On Edge Public Cloud, the
`Get KVM endpoint <https://apidocs.apigee.com/docs/key-value-maps/1/routes/organizations%2F%7Borg_name%7D%2Fenvironments%2F%7Benv_name%7D%2Fkeyvaluemaps%2F%7Bmap_name%7D/get>`_
returns at most 1,000 entries per map. This limit applies to entries within
one map. Edge documents no equivalent limit for listing map names.

For example, if ``settings`` contains 1,500 entries, this command can omit
500 of them::

   apigee keyvaluemaps get -e test -n settings

For a backup, use ``apigee backups take-snapshot`` with ``--apis keyvaluemaps``.
Both backup modes page through the keys when a map reaches 1,000 entries
and fetch any missing entries before saving the map. This requires permission
to list keys and read individual entries.

**Prefix filtering with expanded results**

On ``apiproducts list``, ``apps list`` and ``developers list``, the prefix
filter checks the top-level JSON keys when results are expanded. For example,
this can return ``[]`` even if the page contains a product named ``orders-v1``,
because the filter checks the key ``apiProduct``::

   apigee apiproducts list --expand --prefix orders-

Clear any profile prefix and use ``jq`` to filter the records on that page::

   apigee apiproducts list --expand --prefix "" | jq '.apiProduct[] | select(.name | startswith("orders-"))'

**Consumer key suffixes and delimiters**

For ``apigee apps create-creds``, these example options use a fictional key::

   --consumer-key demo --key-suffix test --key-delimiter _

The CLI sends ``demo-test``. It ignores the requested underscore and always
uses a hyphen. It also appends the suffix to explicitly supplied keys.
To send ``demo_test`` exactly, use ``--consumer-key demo_test`` alone.

------------
Getting Help
------------

* `Full command reference`_
* `Apigee Product Documentation`_

.. _Full command reference: https://github.com/mdelotavo/apigee-cli/blob/master/tools/COMMANDS.md

----------
More Links
----------

* `GitHub`_
* `Forked`_
* `Python Package Index (PyPI)`_

For further questions, feel free to contact us at hello@darumatic.com.

----------
Disclaimer
----------

This tool is not affiliated with Apigee or Google and is highly experimental.

.. _`official Apigee CLI`: https://github.com/apigee/apigeetool-node

.. |Upload Python Package badge| image:: https://github.com/mdelotavo/apigee-cli/workflows/Upload%20Python%20Package/badge.svg
   :target: https://github.com/mdelotavo/apigee-cli/actions?query=workflow%3A%22Upload+Python+Package%22

.. |Python package badge| image:: https://github.com/mdelotavo/apigee-cli/workflows/Python%20package/badge.svg
   :target: https://github.com/mdelotavo/apigee-cli/actions?query=workflow%3A%22Python+package%22

.. |Code style: black| image:: https://img.shields.io/badge/code%20style-black-000000.svg
   :target: https://github.com/psf/black

.. |PyPI| image:: https://img.shields.io/pypi/v/apigeecli
   :target: https://pypi.org/project/apigeecli/

.. |License| image:: https://img.shields.io/badge/License-Apache%202.0-blue.svg
   :target: https://opensource.org/licenses/Apache-2.0

.. |Python version| image:: https://img.shields.io/pypi/pyversions/apigeecli
   :target: https://pypi.org/project/apigeecli/

.. |PyPI Version| image:: https://badge.fury.io/py/apigeecli.svg
   :target: https://badge.fury.io/py/apigeecli

.. |Downloads| image:: https://pepy.tech/badge/apigeecli
   :target: https://pepy.tech/project/apigeecli

.. _`Apigee Product Documentation`: https://apidocs.apigee.com/management/apis
.. _`Permissions reference`: https://docs.apigee.com/api-platform/system-administration/permissions
.. _`Add permissions to testing role`: https://docs.apigee.com/api-platform/system-administration/managing-roles-api#addpermissionstotestingrole
.. _pip: http://www.pip-installer.org/en/latest/
.. _`Universal Command Line Interface for Amazon Web Services`: https://github.com/aws/aws-cli
.. _`The Apigee Management API command-line interface documentation`: https://darumatic.github.io/apigee-cli/index.html
.. _`GitHub`: https://github.com/darumatic/apigee-cli
.. _`Python Package Index (PyPI)`: https://pypi.org/project/apigeecli/
.. _`Access the Edge API with SAML`: https://docs.apigee.com/api-platform/system-administration/using-saml
.. _`Commands cheatsheet`: https://github.com/mdelotavo/apigee-cli-docs
.. _`Using SAML with automated tasks`: https://github.com/mdelotavo/apigee-cli-docs
.. _`Tabulating deployments`: https://github.com/mdelotavo/apigee-cli-docs
.. _`Tabulating resource permissions`: https://github.com/mdelotavo/apigee-cli-docs
.. _`Troubleshooting`: https://github.com/mdelotavo/apigee-cli-docs
.. _`Forked`: https://github.com/mdelotavo/apigee-cli
.. _`Apigee CI/CD Docker releases`: https://hub.docker.com/r/darumatic/apigee-cicd
