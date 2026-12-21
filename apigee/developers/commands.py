import click

from apigee import console
from apigee.auth import common_auth_options, generate_authentication
from apigee.developers.developers import Developers
from apigee.prefix import common_prefix_options
from apigee.silent import common_silent_options
from apigee.verbose import common_verbose_options


@click.group(help="Manage developers.")
def developers():
    pass


def _client(username, password, mfa_secret, token, zonename, org, name=None):
    return Developers(generate_authentication(username, password, mfa_secret, token, zonename), org, name)


@developers.command(help="Register a developer.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="Developer email address.")
@click.option("--first-name", required=True, help="Developer first name.")
@click.option("--last-name", required=True, help="Developer last name.")
@click.option("--user-name", required=True, help="Developer username.")
@click.option("--attributes", default='{"attributes": []}', help="Developer attributes as JSON.")
def create(username, password, mfa_secret, token, zonename, org, profile, name, first_name, last_name, user_name, attributes, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).create(first_name, last_name, user_name, attributes=attributes).text)


@developers.command(help="Delete a developer.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="Developer email address.")
def delete(username, password, mfa_secret, token, zonename, org, profile, name, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).delete().text)


@developers.command(help="Get developer details.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="Developer email address.")
def get(username, password, mfa_secret, token, zonename, org, profile, name, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).get().text)


@developers.command(help="Find a developer by app name.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("--app-name", required=True, help="Developer app name.")
def get_by_app(username, password, mfa_secret, token, zonename, org, profile, app_name, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org).get_by_app(app_name).text)


@developers.command(help="List developers.")
@common_auth_options
@common_verbose_options
@common_silent_options
@common_prefix_options
@click.option("--expand/--no-expand", default=False, help="Include details for each result.")
@click.option("--count", type=int, default=1000, show_default=True, help="Maximum results per page.")
@click.option("--startkey", default="", show_default=True, help="First key in the page of results.")
def list(username, password, mfa_secret, token, zonename, org, profile, prefix, expand, count, startkey, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org).list(prefix=prefix, expand=expand, count=count, startkey=startkey))


@developers.command(help="Activate or deactivate a developer.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="Developer email address.")
@click.option("--action", type=click.Choice(["active", "inactive"], case_sensitive=False), required=True, help="Status action to apply.")
def set_status(username, password, mfa_secret, token, zonename, org, profile, name, action, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).set_status(action).text)


@developers.command(help="Update a developer.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="Developer email address.")
@click.option("-b", "--body", required=True, help="Request body as a JSON string.")
def update(username, password, mfa_secret, token, zonename, org, profile, name, body, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).update(body).text)


@developers.command(help="Set a developer attribute.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="Developer email address.")
@click.option("--attribute-name", required=True, help="Developer attribute name.")
@click.option("--updated-value", required=True, help="New value.")
def update_attr(username, password, mfa_secret, token, zonename, org, profile, name, attribute_name, updated_value, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).update_attr(attribute_name, updated_value).text)


@developers.command(help="Remove a developer attribute.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="Developer email address.")
@click.option("--attribute-name", required=True, help="Developer attribute name.")
def delete_attr(username, password, mfa_secret, token, zonename, org, profile, name, attribute_name, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).delete_attr(attribute_name).text)


@developers.command(help="List developer attributes.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="Developer email address.")
def get_attrs(username, password, mfa_secret, token, zonename, org, profile, name, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).get_attrs().text)


@developers.command(help="Update developer attributes from JSON.")
@common_auth_options
@common_verbose_options
@common_silent_options
@click.option("-n", "--name", required=True, help="Developer email address.")
@click.option("-b", "--body", required=True, help="Request body as a JSON string.")
def update_all_attrs(username, password, mfa_secret, token, zonename, org, profile, name, body, **_):
    console.echo(_client(username, password, mfa_secret, token, zonename, org, name).update_attrs(body).text)
