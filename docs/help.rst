Help and troubleshooting
========================

Use ``--help`` at any level to see available commands, required arguments
and options.

.. code-block:: bash

   apigee --help
   apigee apis --help
   apigee apis deploy --help

If a request fails, add ``-v`` to a supported command, for example
``apigee apis list -v``. Check ``~/.apigee/exceptions.log`` for errors.
Remove credentials, tokens and sensitive request data before sharing output.

For a reproducible problem, include the output of ``apigee --version``
and the command you ran in a `GitHub issue <https://github.com/mdelotavo/apigee-cli/issues>`_.
