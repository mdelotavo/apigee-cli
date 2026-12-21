import json

from apigee.utils import drop_last


class ApisSerializer:

    @staticmethod
    def filter_deployed_revisions(details):
        # Normalized deployments contain IDs. Older callers may still pass records.
        revisions = (rev for env in details for rev in env.get("revision", []))
        return list({rev["revision"] if isinstance(rev, dict) else rev for rev in revisions})

    @staticmethod
    def filter_deployment_details(details):
        return [{
          "name": env["name"],
          "revision": [r["name"] for r in env.get("revision", [])],
        } for env in details.get("environment", [])]

    @staticmethod
    def filter_undeployed_revisions(all_revisions, deployed_revisions, save_last=0):
        deployed = set(map(int, deployed_revisions))
        undeployed = sorted(r for r in map(int, all_revisions) if r not in deployed)
        return drop_last(undeployed, save_last)

    @staticmethod
    def serialize_details(resp, format, prefix=None):
        if format == "text":
            return resp.text

        data = resp.json()

        if prefix:
            data = [a for a in data if a.startswith(prefix)]

        if format == "dict":
            return data

        if format == "json":
            return json.dumps(data)

        return resp
