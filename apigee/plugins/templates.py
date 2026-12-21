import json
import uuid

from apigee import APIGEE_CLI_PLUGIN_INFO_FILE


DEFAULT = '''@plugin.command()
@click.argument(
    "message",
)
@click.option(
    "--count",
    "-c",
    type=int,
    default=1,
    show_default=True,
    help="Number of times to print the message.",
)
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["text", "json"]),
    default="text",
    show_default=True,
    help="Output format.",
)
@click.option(
    "--verbose",
    "-v",
    count=True,
    help="Include the verbosity count in the result (-v = 1, -vv = 2).",
)
@click.option(
    "--enabled/--disabled",
    default=True,
    help="Enable or disable the operation.",
)
@click.option(
    "--tag",
    "-t",
    multiple=True,
    help="Specify multiple tags.",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="Optional output file.",
)
@click.argument(
    "input_file",
    required=False,
    type=click.File("r"),
)
def hello(
    message,
    count,
    output_format,
    verbose,
    enabled,
    tag,
    output,
    input_file,
):
    """Example command showing common Click arguments and options."""

    result = {
        "message": message,
        "count": count,
        "format": output_format,
        "verbose": verbose,
        "enabled": enabled,
        "tags": tag,
        "output": output,
        "input": input_file.name if input_file else None,
    }

    if output_format == "json":
        import json
        result = json.dumps(result, indent=2)

    else:
        result = str(result)

    if output:
        with open(output, "w") as f:
            f.write(result)
    else:
        click.echo(result)
'''

MINIMAL = '''@plugin.command()
@click.argument("name")
def greet(name):
    """Greet someone by name."""
    click.echo(f"Hello, {name}!")
'''

API = '''@plugin.command()
@click.argument("url")
def fetch(url):
    """Fetch a JSON document from URL."""
    import json
    import requests

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        click.echo(json.dumps(response.json(), indent=2))
    except (requests.RequestException, ValueError) as error:
        raise click.ClickException(str(error)) from error
'''

TEMPLATES = {
    "default": (DEFAULT, 'hello "Hello, World!" --format json', []),
    "minimal": (MINIMAL, "greet Ada", []),
    "api": (API, "fetch https://api.github.com/repos/python/cpython", ["requests>=2.32.5"]),
}


def create_plugin(root, name, template, requires_format):
    module = f"plugin_{uuid.uuid4().hex}"
    commands, example, extra_requirements = TEMPLATES[template]
    requirements = ["click>=8.1.3", "click-aliases>=1.0.1", "click-option-group>=0.5.5", "GitPython>=3.1.30"]
    requirements.extend(extra_requirements)
    info = {
        "Homepage": "",
        "Requires": requirements if requires_format == "array" else " ".join(requirements),
        "Maintainer": "",
        "Description-en": "",
    }
    source = f'''import click


@click.group(name="{name.replace('_', '-')}")
def plugin():
    """Example Click plugin template."""
    pass


{commands}'''
    init = f'''plugins = ["{name}"]
__all__ = plugins

from .{module} import plugin as {name}
'''
    root.mkdir(parents=True)
    (root / "__init__.py").write_text(init, encoding="utf-8")
    (root / f"{module}.py").write_text(source, encoding="utf-8")
    (root / APIGEE_CLI_PLUGIN_INFO_FILE).write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    (root / "README.md").touch()
    (root / "LICENSE").touch()
    return module, example
