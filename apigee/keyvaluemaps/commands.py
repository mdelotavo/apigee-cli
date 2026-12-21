import sys

import click

from apigee import APIGEE_CLI_SYMMETRIC_KEY, console
from apigee.auth import common_auth_options, generate_authentication
from apigee.encryption_utils import has_encrypted_header
from apigee.keyvaluemaps.keyvaluemaps import Keyvaluemaps
from apigee.prefix import common_prefix_options
from apigee.silent import common_silent_options
from apigee.utils import read_file, write_file
from apigee.verbose import common_verbose_options


@click.group(help="Manage environment-scoped KeyValueMaps.")
def keyvaluemaps():
    pass


def _client(**kwargs):
    return Keyvaluemaps(
      generate_authentication(
        kwargs["username"],
        kwargs["password"],
        kwargs["mfa_secret"],
        kwargs["token"],
        kwargs["zonename"],
      ),
      kwargs["org"],
      kwargs.get("name"),
    )


# --------------------
# kvm
# --------------------


@keyvaluemaps.command(help="Create a key value map.")
@common_auth_options
@common_silent_options
@common_verbose_options
@click.option("-n", "--name", required=True, help="Key value map name.")
@click.option("-e", "--environment", required=True, help="Apigee environment.")
@click.option("-b", "--body", required=True, help="Request body as a JSON string.")
def create(**kwargs):
    console.echo(_client(**kwargs).create_keyvaluemap(kwargs["environment"], kwargs["body"]).text)


@keyvaluemaps.command(help="Delete a key value map.")
@common_auth_options
@common_silent_options
@common_verbose_options
@click.option("-n", "--name", required=True, help="Key value map name.")
@click.option("-e", "--environment", required=True, help="Apigee environment.")
def delete(**kwargs):
    console.echo(_client(**kwargs).delete_keyvaluemap(kwargs["environment"]).text)


@keyvaluemaps.command(help="Get a key value map.")
@common_auth_options
@common_silent_options
@common_verbose_options
@click.option("-n", "--name", required=True, help="Key value map name.")
@click.option("-e", "--environment", required=True, help="Apigee environment.")
def get(**kwargs):
    console.echo(_client(**kwargs).get_keyvaluemap(kwargs["environment"]).text)


@keyvaluemaps.command(help="List key value maps.")
@common_auth_options
@common_prefix_options
@common_silent_options
@common_verbose_options
@click.option("-e", "--environment", required=True, help="Apigee environment.")
def list(**kwargs):
    console.echo(_client(**kwargs).list_keyvaluemaps(
      kwargs["environment"],
      prefix=kwargs.get("prefix"),
    ))


@keyvaluemaps.command(help="Update a key value map.")
@common_auth_options
@common_silent_options
@common_verbose_options
@click.option("-n", "--name", required=True, help="Key value map name.")
@click.option("-e", "--environment", required=True, help="Apigee environment.")
@click.option("-b", "--body", required=True, help="Request body as a JSON string.")
def update(**kwargs):
    console.echo(_client(**kwargs).create_keyvaluemap(kwargs["environment"], kwargs["body"]).text)


# --------------------
# entries
# --------------------


@keyvaluemaps.command(help="Create a KVM entry.")
@click.option("-n", "--name", required=True, help="Key value map name.")
@click.option("-e", "--environment", required=True, help="Apigee environment.")
@click.option("--entry-name", required=True, help="KVM entry key.")
@click.option("--entry-value", required=True, help="KVM entry value.")
@common_auth_options
@common_silent_options
@common_verbose_options
def create_entry(**kwargs):
    console.echo(_client(**kwargs).create_entry(
      kwargs["environment"],
      kwargs["entry_name"],
      kwargs["entry_value"],
    ).text)


@keyvaluemaps.command(help="Update a KVM entry.")
@click.option("-n", "--name", required=True, help="Key value map name.")
@click.option("-e", "--environment", required=True, help="Apigee environment.")
@click.option("--entry-name", required=True, help="KVM entry key.")
@click.option("--updated-value", required=True, help="New value.")
@common_auth_options
@common_silent_options
@common_verbose_options
def update_entry(**kwargs):
    console.echo(_client(**kwargs).update_entry(
      kwargs["environment"],
      kwargs["entry_name"],
      kwargs["updated_value"],
    ).text)


@keyvaluemaps.command(help="Delete a KVM entry.")
@click.option("-n", "--name", required=True, help="Key value map name.")
@click.option("-e", "--environment", required=True, help="Apigee environment.")
@click.option("--entry-name", required=True, help="KVM entry key.")
@common_auth_options
@common_silent_options
@common_verbose_options
def delete_entry(**kwargs):
    console.echo(_client(**kwargs).delete_entry(
      kwargs["environment"],
      kwargs["entry_name"],
    ).text)


@keyvaluemaps.command(help="Get a key value.")
@click.option("-n", "--name", required=True, help="Key value map name.")
@click.option("-e", "--environment", required=True, help="Apigee environment.")
@click.option("--entry-name", required=True, help="KVM entry key.")
@common_auth_options
@common_silent_options
@common_verbose_options
def get_value(**kwargs):
    console.echo(_client(**kwargs).get_key(
      kwargs["environment"],
      kwargs["entry_name"],
    ).text)


@keyvaluemaps.command(help="List keys in a KVM.")
@click.option("-n", "--name", required=True, help="Key value map name.")
@click.option("-e", "--environment", required=True, help="Apigee environment.")
@click.option("--startkey", default="", show_default=True, help="First key in the page of results.")
@click.option("--count", type=int, default=100, show_default=True, help="Maximum results per page.")
@common_auth_options
@common_silent_options
@common_verbose_options
def list_keys(**kwargs):
    console.echo(_client(**kwargs).list_keys(
      kwargs["environment"],
      kwargs["startkey"],
      kwargs["count"],
    ).text)


# --------------------
# sync
# --------------------


@keyvaluemaps.command(help="Sync a KVM from JSON. Remote entries absent from the file are deleted.")
@common_auth_options
@common_silent_options
@common_verbose_options
@click.option("-e", "--environment", required=True, help="Apigee environment.")
@click.option("-f", "--file", type=click.Path(exists=True), required=True, help="Path to the input JSON file.")
@click.option("--symmetric-key", default=APIGEE_CLI_SYMMETRIC_KEY, help="Passphrase for encrypted KVM values.")
def push(**kwargs):
    _client(**kwargs).push(
      kwargs["environment"],
      kwargs["file"],
      secret=kwargs.get("symmetric_key"),
    )


# --------------------
# file ops
# --------------------


@keyvaluemaps.command(name="encrypt", help="Encrypt KVM values in place.")
@common_silent_options
@common_verbose_options
@click.option("-f", "--file", type=click.Path(exists=True), required=True, help="Path to the input JSON file.")
@click.option("--symmetric-key", required=True, help="Passphrase for encrypted KVM values.")
def encrypt_file(**kwargs):
    data = read_file(kwargs["file"], type="json")

    console.echo("Encrypting... ", end="", flush=True)
    data, count = Keyvaluemaps.encrypt(data, kwargs["symmetric_key"])

    if count:
        write_file(data, kwargs["file"], indentation=2)
        console.echo("Done.")
        return data

    console.echo("Nothing to encrypt.")
    return ""


@keyvaluemaps.command(name="decrypt", help="Decrypt KVM values in place.")
@common_silent_options
@common_verbose_options
@click.option("-f", "--file", type=click.Path(exists=True), required=True, help="Path to the input JSON file.")
@click.option("--symmetric-key", required=True, help="Passphrase for encrypted KVM values.")
def decrypt_file(**kwargs):
    data = read_file(kwargs["file"], type="json")

    console.echo("Decrypting... ", end="", flush=True)
    data, count = Keyvaluemaps.decrypt(data, kwargs["symmetric_key"])

    if count:
        write_file(data, kwargs["file"], indentation=2)
        console.echo("Done.")
        return data

    console.echo("Nothing to decrypt.")
    return ""
