"""Choose Edge resources to read. Live writes and backups are opt-in."""

import argparse
import io
import json
import os
import re
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

import click
from requests import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from apigee import APIGEE_ADMIN_API_URL, __version__, auth, request
from apigee import __main__ as cli
from apigee.types import APIGEE_API_CHOICES


CONFIGS = ("keyvaluemaps", "caches", "targetservers")
BUNDLES = ("apis", "sharedflows")


def identifier(value):
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", value):
        raise ValueError("Expected a simple resource name, without paths or URL parameters.")
    return value


def choose(label, values, multiple=False):
    """Only return items from the displayed inventory. Blank skips the selection."""
    if not values:
        print(f"No {label} available.")
        return []
    for index, value in enumerate(values, 1):
        print(f"  {index:3}  {value!r}")
    hint = "numbers separated by commas" if multiple else "number"
    while True:
        answer = input(f"Select {label} ({hint}, Enter to skip): ").strip()
        if not answer:
            return []
        parts = answer.split(",")
        if multiple or len(parts) == 1:
            try:
                indexes = list(dict.fromkeys(int(part) for part in parts))
                if all(1 <= i <= len(values) for i in indexes):
                    return [values[i - 1] for i in indexes]
            except ValueError:
                pass
        print("Choose from the numbered list.")


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def config_copy(group, source, name):
    # Never re-upload downloaded secrets, TLS references or live hostnames.
    if group == "targetservers":
        return dict(name=name, host="smoke.invalid", port=int(source["port"]), isEnabled=False)
    if group == "keyvaluemaps":
        entries = [{"name": f"test-{i}", "value": "placeholder"}
                   for i in range(max(1, len(source.get("entry", []))))]
        return dict(name=name, encrypted=bool(source.get("encrypted")), entry=entries)
    if group == "caches":
        return dict(name=name, **{k: source[k] for k in ("expirySettings", "skipCacheIfElementSizeInKBExceeds")
                                  if k in source})
    raise ValueError("Unsupported configuration type")


def safe_bundle(group, original, name, destination, host=None):
    """Rebuild from an allowlist. Never copy policies, scripts, routes or targets."""
    proxy = group == "apis"
    root = "apiproxy" if proxy else "sharedflowbundle"
    kind = "APIProxy" if proxy else "SharedFlowBundle"
    with zipfile.ZipFile(original) as archive:
        descriptors = [p for p in archive.namelist()
                       if p.startswith(root + "/") and p.count("/") == 1 and p.endswith(".xml")]
        if len(descriptors) != 1:
            raise ValueError(f"Expected one {root} descriptor.")
        source = ET.fromstring(archive.read(descriptors[0]))
    if source.tag != kind:
        raise ValueError(f"Unexpected descriptor, expected {kind}.")
    descriptor = ET.Element(kind, name=name)
    version = source.find("ConfigurationVersion")
    if version is not None:
        ET.SubElement(descriptor, "ConfigurationVersion",
                      majorVersion=str(int(version.get("majorVersion", "4"))),
                      minorVersion=str(int(version.get("minorVersion", "0"))))
    ET.SubElement(descriptor, "DisplayName").text = name
    files = {f"{root}/{name}.xml": ET.tostring(descriptor, encoding="unicode")}
    if proxy:
        identifier(host)
        files["apiproxy/proxies/default.xml"] = f"""<ProxyEndpoint name="default">
  <PreFlow name="PreFlow"><Request><Step><Name>Reject</Name></Step></Request><Response/></PreFlow>
  <HTTPProxyConnection><BasePath>/{name}</BasePath><VirtualHost>{host}</VirtualHost></HTTPProxyConnection>
  <RouteRule name="NoTarget"/>
</ProxyEndpoint>"""
        files["apiproxy/policies/Reject.xml"] = """<RaiseFault name="Reject">
  <FaultResponse><Set><StatusCode>404</StatusCode><ReasonPhrase>Not Found</ReasonPhrase></Set></FaultResponse>
</RaiseFault>"""
        for relative, content in files.items():
            path = destination / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    else:
        files["sharedflowbundle/sharedflows/default.xml"] = (
            '<SharedFlow name="default"><Step><Name>Smoke</Name></Step></SharedFlow>')
        files["sharedflowbundle/policies/Smoke.xml"] = (
            '<AssignMessage name="Smoke"><AssignVariable><Name>smoke.test</Name>'
            '<Value>true</Value></AssignVariable></AssignMessage>')
        with zipfile.ZipFile(destination, "x") as archive:
            for relative, content in files.items():
                archive.writestr(relative, content)


class Session:
    def __init__(self, org, env, folder):
        self.org = identifier(org)
        self.env = identifier(env)
        self.folder = folder
        self.failures = []
        self.count = 0

    def run(self, group, action, *args):
        # Invoke this checkout's built-in Click commands without loading third-party plugins.
        command = getattr(cli, group)
        argv = [action, "-o", self.org, *map(str, args)]
        print("  apigee", group, *argv[:argv.index("-b") if "-b" in argv else None])
        output = io.StringIO()
        try:
            with redirect_stdout(output):
                command.main(args=argv, prog_name=f"apigee {group}", standalone_mode=False)
        except click.Abort:
            raise KeyboardInterrupt from None
        except SystemExit as exc:
            raise RuntimeError(f"{group} {action} exited with {exc.code}") from exc
        self.count += 1
        return output.getvalue().strip()

    def scope(self, group):
        return ["-e", self.env] if group in CONFIGS + ("virtualhosts",) else []

    def inventory(self, group):
        names = json.loads(self.run(group, "list", *self.scope(group), "--prefix", ""))
        if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
            raise ValueError(f"Unexpected {group} inventory")
        return sorted(names)

    def revisions(self, group, name):
        action = "list-revisions" if group == "apis" else "revisions"
        numbers = json.loads(self.run(group, action, "-n", name))
        if not isinstance(numbers, list) or not all(re.fullmatch("[1-9][0-9]*", str(n)) for n in numbers):
            raise ValueError("Invalid revision list")
        return sorted(map(int, numbers), reverse=True)

    def download_mask(self, name, folder):
        masks = json.loads(self.run("maskconfigs", "list-api", "-n", name))
        for mask in choose("proxy mask to copy", masks):
            raw = self.run("maskconfigs", "get-api", "-n", name, "--maskconfig-name", identifier(mask))
            save(folder / "mask.json", json.loads(raw))

    def download(self, group, name):
        identifier(name)
        folder = self.folder / group / name
        folder.mkdir(parents=True)
        data = json.loads(self.run(group, "get", "-n", name, *self.scope(group)))
        save(folder / "original.json", data)
        if group not in BUNDLES:
            return data
        revisions = self.revisions(group, name)
        for rev in choose("revision to export", revisions):
            archive = folder / f"revision-{rev}.zip"
            self.run(group, "export", "-n", name, "-r", rev, "-O", archive)
            if not zipfile.is_zipfile(archive):
                raise ValueError("Export did not produce a ZIP archive.")
            if group == "apis" and click.confirm("Also pull this proxy and its environment dependencies?", default=False):
                self.run(group, "pull", "-n", name, "-r", rev, "-e", self.env, "--work-tree", folder / "pull")
            if group == "apis" and click.confirm("Also retrieve a proxy mask configuration?", default=False):
                self.download_mask(name, folder)
            return archive

    def report(self, label, error):
        if isinstance(error, (EOFError, click.Abort)):
            raise error
        message = f"{label}: {error}"
        self.failures.append(message)
        print(f"FAILED {message}", file=sys.stderr)

    def backup(self):
        print("Backups include all matching resources, not just your selections. Files may contain secrets.")
        groups = choose("backup types", sorted(APIGEE_API_CHOICES), multiple=True)
        if not groups:
            return
        args = ["--target-directory", self.folder / "backup", "-e", self.env, "--prefix", ""]
        for group in groups:
            args.extend(["--apis", group])
        if click.confirm("Use asynchronous backup?", default=False):
            args.append("--async")
        output = self.run("backups", "take-snapshot", *args)
        (self.folder / "backup.log").write_text(output, encoding="utf-8")
        if any(marker in output for marker in ("[ERROR]", "Ignoring HTTPError", "Error:")):
            raise RuntimeError("Backup reported errors. Review backup.log for partial downloads.")
        print("Check backup.log and the snapshot for partial downloads.")


class Trial:
    """One disposable resource. No caller can supply a destination name."""

    def __init__(self, session, group):
        self.session = session
        self.group = group
        self.name = "cli-test-" + uuid.uuid4().hex[:16]
        self.path = session.folder / self.name
        self.owned = False

    def call(self, action, *args):
        return self.session.run(self.group, action, "-n", self.name, *args)

    def check_unused(self):
        if self.name in self.session.inventory(self.group):
            raise RuntimeError("Generated name is already in use.")
        try:
            self.call("get", *self.session.scope(self.group))
        except HTTPError as exc:
            if exc.response is not None and exc.response.status_code == 404:
                return
            raise
        raise RuntimeError("Resource already exists. No changes made.")

    def push(self, data):
        scope = self.session.scope(self.group)
        save(self.path, data)
        # Claim with create first. A conflicting create must never fall through to upsert.
        self.call("create", *scope, "-b", json.dumps(data))
        self.owned = True
        if self.group == "keyvaluemaps":
            data["entry"][0]["value"] = "updated"
            save(self.path, data)
        self.session.run(self.group, "push", *scope, "-f", self.path)
        result = json.loads(self.call("get", *scope))
        if result.get("name") != self.name:
            raise RuntimeError("Unexpected resource returned after push.")
        if self.group == "caches":
            self.call("clear", *scope)

    def deploy(self, mask=None):
        env = self.session.env
        proxy = self.group == "apis"
        if proxy:
            self.call("deploy", "-e", env, "-d", self.path, "--import-only")
        else:
            self.call("import", "-f", self.path)
        if self.session.revisions(self.group, self.name) != [1]:
            raise RuntimeError("Unexpected initial revisions. Refusing to claim this resource.")
        self.owned = True
        if mask is not None:
            self.session.run("maskconfigs", "push", "-n", self.name, "-f", mask)
        if proxy:
            self.call("deploy", "-e", env, "-d", self.path, "--seamless-deploy")
        else:
            self.call("deploy", "-e", env, "-f", self.path)
        if self.session.revisions(self.group, self.name) != [2, 1]:
            raise RuntimeError("Unexpected revisions before clean.")
        preview = self.call("clean", "--dry-run")
        if not preview.endswith("Undeployed revisions to be deleted: [1]"):
            raise RuntimeError("Cleanup preview did not select only revision 1.")
        self.call("clean")
        if self.session.revisions(self.group, self.name) != [2]:
            raise RuntimeError("Expected only deployed revision 2 after clean.")

    def cleanup(self):
        if self.group in CONFIGS:
            self.call("delete", *self.session.scope(self.group))
            return
        revisions = self.session.revisions(self.group, self.name)
        if not set(revisions) <= {1, 2}:
            raise RuntimeError("Unexpected revisions. Inspect manually.")
        if 2 in revisions:
            action = "undeploy-revision" if self.group == "apis" else "undeploy"
            try:
                self.call(action, "-e", self.session.env, "-r", 2)
            except HTTPError as exc:
                if exc.response is None or exc.response.status_code != 404:
                    raise
        if self.group == "apis":
            self.call("delete")
        else:
            # No sharedflows delete command exists. Use the same authenticated Edge client.
            url = f"{APIGEE_ADMIN_API_URL}/v1/organizations/{self.session.org}/sharedflows/{self.name}"
            request.delete(url, self.session.authentication)

    def exercise(self, original):
        mask = None
        if self.group in BUNDLES:
            host = None
            if self.group == "apis":
                hosts = choose("virtual host for the isolated 404 endpoint", self.session.inventory("virtualhosts"))
                if not hosts:
                    return
                host = hosts[0]
            else:
                self.path = self.path.with_suffix(".zip")
            safe_bundle(self.group, original, self.name, self.path, host)
            plan = "import twice, deploy, clean, undeploy and delete"
            source_mask = original.parent / "mask.json"
            if self.group == "apis" and source_mask.exists():
                mask = self.session.folder / f"{self.name}-mask.json"
                data = json.loads(source_mask.read_text(encoding="utf-8"))
                data["name"] = "default"
                save(mask, data)
                plan += ", including a mask push on the disposable proxy"
        else:
            self.path = self.path.with_suffix(".json")
            data = config_copy(self.group, original, self.name)
            plan = "create, push, get, " + ("clear, " if self.group == "caches" else "") + "delete"
        target = f"{self.session.org}/{self.session.env}"
        print(f"Test {self.group} on {target}: {plan} ONLY {self.name}")
        if self.group == "apis":
            print(f"Temporary endpoint: {host} /{self.name} (404, no backend)")
        if input(f"Type {target} to confirm live writes, or Enter to skip: ").strip() != target:
            return
        self.check_unused()
        journal = self.session.folder / "resources.log"

        def record(status):
            with journal.open("a", encoding="utf-8") as log:
                print(target, self.group, self.name, status, file=log)

        record("attempting creation")
        try:
            if self.group in BUNDLES:
                self.deploy(mask)
            else:
                self.push(data)
        finally:
            if self.owned:
                try:
                    self.cleanup()
                    record("removed")
                except (Exception, SystemExit) as exc:
                    self.session.report(f"cleanup {target} {self.group} {self.name}", exc)
                    record("cleanup failed")
            else:
                print(f"Creation unconfirmed. Check {target} {self.group} {self.name} manually.", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--org", default=os.getenv("APIGEE_ORG"))
    parser.add_argument("-e", "--env", default=os.getenv("APIGEE_ENV"))
    parser.add_argument("-P", "--profile", default="default")
    parser.add_argument("--output", type=Path, default=Path.home() / "apigeecli-test-output")
    parser.add_argument("--backup", action="store_true", help="Also prompt for snapshot resource types.")
    parser.add_argument("--writes", action="store_true", help="Offer confirmed live tests on sanitized copies.")
    options = parser.parse_args()
    if request.APIGEE_QUERY_PARAMETERS:
        parser.error("Unset APIGEE_QUERY_PARAMETERS so extra parameters cannot change test requests.")
    org = options.org or auth.get_config_value(options.profile, "org") or input("Organization: ").strip()
    env = options.env or input("Environment: ").strip()
    os.umask(0o077)
    options.output.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="smoke-", dir=str(options.output.resolve())))
    session = Session(org, env, folder)
    print(f"Apigee CLI {__version__} | {org}/{env} | profile {options.profile}")
    print(f"Private output (may contain secrets): {folder}")
    print("Live writes require separate confirmation." if options.writes else "Read-only mode.")
    selected = choose("resource types", BUNDLES + CONFIGS + ("apiproducts",), multiple=True)
    if not selected and not options.backup:
        return 0

    # Resolve the same profile defaults as the CLI and allow interactive SSO before capturing JSON.
    with cli.apis.commands["list"].make_context("list", ["-o", org]) as ctx:
        if ctx.params["profile"] != options.profile:
            parser.error("Pass the profile as two arguments, for example -P staging.")
        session.authentication = auth.generate_authentication(**{
            key: ctx.params[key] for key in ("username", "password", "token", "mfa_secret", "zonename")
        })
    auth.set_authentication_headers(session.authentication)
    for group in selected:
        try:
            names = choose(group, session.inventory(group), multiple=True)
        except (Exception, SystemExit) as exc:
            session.report(group, exc)
            continue
        for name in names:
            try:
                original = session.download(group, name)
                if options.writes and original is not None and group in BUNDLES + CONFIGS:
                    Trial(session, group).exercise(original)
            except (Exception, SystemExit) as exc:
                session.report(f"{group} {name}", exc)
    if options.backup:
        try:
            session.backup()
        except (Exception, SystemExit) as exc:
            session.report("backup", exc)
    print(f"{session.count} CLI commands completed, {len(session.failures)} failures. Output: {folder}")
    return int(bool(session.failures))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (EOFError, KeyboardInterrupt, click.Abort):
        sys.exit("Cancelled. Check resources.log for unfinished cleanup.")
    except Exception as error:
        sys.exit(f"Smoke test failed: {error}")
