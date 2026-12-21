import click
from click_option_group import MutuallyExclusiveOptionGroup, optgroup

from apigee import console
from apigee.apps.apps import Apps
from apigee.auth import common_auth_options, generate_authentication
from apigee.prefix import common_prefix_options
from apigee.silent import common_silent_options
from apigee.verbose import common_verbose_options


@click.group(help="Manage developer apps.")
def apps():
    pass


def _client(username, password, mfa_secret, token, zonename, org, name=None):
    return Apps(generate_authentication(username, password, mfa_secret, token, zonename), org, name)


@apps.command(help="Create a developer app.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="App name.")
@click.option("--developer", required=True, help="Developer email or ID.")
@click.option("-b", "--body", required=True, help="Request body as a JSON string.")
def create(username, password, mfa_secret, token, zonename, org, profile, name, developer, body, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).create(developer, body).text)


@apps.command(help="Delete a developer app.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="App name.")
@click.option("--developer", required=True, help="Developer email or ID.")
def delete(username, password, mfa_secret, token, zonename, org, profile, name, developer, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).delete(developer).text)


@apps.command(help="Create an app and remove its initial key.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="App name.")
@click.option("--developer", required=True, help="Developer email or ID.")
@click.option("--display-name", default=None, help="App display name.")
@click.option("--callback-url", default=None, help="OAuth redirect URL.")
def create_empty(username, password, mfa_secret, token, zonename, org, profile, name, developer, display_name, callback_url, **_):
    console.echo(
      _client(username, password, mfa_secret, token, zonename, org, name).create_empty(developer, display_name=display_name, callback_url=callback_url).text
    )


@apps.command(help="Get a developer app.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="App name.")
@click.option("--developer", required=True, help="Developer email or ID.")
def get(username, password, mfa_secret, token, zonename, org, profile, name, developer, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).get(developer).text)


@apps.command(help="List apps across the organization.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("--apptype", default=None, help="Filter by app type.")
@click.option("--expand", is_flag=True, help="Include details for each result.")
@click.option("--rows", type=int, help="Maximum rows to return.")
@click.option("--startkey", default=None, help="First key in the page of results.")
@click.option("--status", default=None, help="Filter by app status.")
def list_org_apps(username, password, mfa_secret, token, zonename, org, profile, apptype, expand, rows, startkey, status, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org).list_org(apptype, expand, rows, startkey, status).text)


@apps.command(help="Get an organization app by ID.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="Organization app ID.")
def get_org_app(username, password, mfa_secret, token, zonename, org, profile, name, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).get_org().text)


@apps.command(help="List apps for a developer.")
@common_auth_options
@common_verbose_options
@common_silent_options
@common_prefix_options
@click.option("--developer", required=True, help="Developer email or ID.")
@click.option("--expand/--no-expand", default=False, help="Include details for each result.")
@click.option("--count", type=int, default=1000, show_default=True, help="Maximum results per page.")
@click.option("--startkey", default="", show_default=True, help="First key in the page of results.")
def list(username, password, mfa_secret, token, zonename, org, profile, developer, prefix, expand, count, startkey, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org).list(developer, prefix=prefix, expand=expand, count=count, startkey=startkey))


@apps.command(help="Delete an app key.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="App name.")
@click.option("--developer", required=True, help="Developer email or ID.")
@click.option("--consumer-key", required=True, help="App consumer key.")
def delete_creds(username, password, mfa_secret, token, zonename, org, profile, name, developer, consumer_key, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).delete_key(developer, consumer_key).text)


@apps.command(help="Approve an app key.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="App name.")
@click.option("--developer", required=True, help="Developer email or ID.")
@click.option("--consumer-key", required=True, help="App consumer key.")
@click.option("--action", default="approve", hidden=True, help="Status action to apply.")
def approve_creds(username, password, mfa_secret, token, zonename, org, profile, name, developer, consumer_key, action, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).update_key(developer, consumer_key, action).text)


@apps.command(help="Revoke an app key.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="App name.")
@click.option("--developer", required=True, help="Developer email or ID.")
@click.option("--consumer-key", required=True, help="App consumer key.")
@click.option("--action", default="revoke", hidden=True, help="Status action to apply.")
def revoke_creds(username, password, mfa_secret, token, zonename, org, profile, name, developer, consumer_key, action, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).update_key(developer, consumer_key, action).text)


@apps.command(help="Create credentials for a developer app.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="App name.")
@click.option("--developer", required=True, help="Developer email or ID.")
@optgroup.group("consumerKey options", cls=MutuallyExclusiveOptionGroup)
@optgroup.option("--consumer-key", default=None, help="App consumer key.")
@optgroup.option("--key-length", type=int, default=32, show_default=True, help="Generated consumer key length.")
@optgroup.group("consumerSecret options", cls=MutuallyExclusiveOptionGroup)
@optgroup.option("--consumer-secret", default=None, help="App consumer secret.")
@optgroup.option("--secret-length", type=int, default=32, show_default=True, help="Generated secret length.")
@click.option("--key-suffix", default=None, help="Suffix for the generated key.")
@click.option("--key-delimiter", default="-", help="Reserved for compatibility. Generated keys use a hyphen.")
@click.option("--products", multiple=True, default=[], show_default=True, help="API products to associate with the key.")
def create_creds(
  username,
  password,
  mfa_secret,
  token,
  zonename,
  org,
  profile,
  name,
  developer,
  consumer_key,
  key_length,
  consumer_secret,
  secret_length,
  key_suffix,
  key_delimiter,
  products,
  **_,
):
    console.echo(
      _client(username, password, mfa_secret, token, zonename, org, name).create_key(
        developer,
        key=consumer_key,
        secret=consumer_secret,
        key_len=key_length,
        sec_len=secret_length,
        suffix=key_suffix,
        products=products,
      ).text
    )


@apps.command(help="Restore an app from JSON.")
@common_auth_options
@common_silent_options
@common_verbose_options
@click.option(
  "-f",
  "--file",
  type=click.Path(exists=True, dir_okay=False, file_okay=True),
  required=True,
  help="Path to the input JSON file.",
)
def restore(username, password, mfa_secret, token, zonename, org, profile, file, **_):
    _client(username, password, mfa_secret, token, zonename, org).restore(file)
