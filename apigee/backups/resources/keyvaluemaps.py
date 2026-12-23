import asyncio

from requests.exceptions import HTTPError

from apigee import console
from apigee.keyvaluemaps.keyvaluemaps import Keyvaluemaps
from apigee.utils import write_file

from ..base import BaseBackup
from ..pagination import PaginationError, complete_kvm
from ..utils import run_blocking


class KeyValueMapsBackup(BaseBackup):

    async def snapshot(self):
        result = {}

        client = Keyvaluemaps(self.config.authentication, self.config.org_name, None)

        for env in self.config.environments:
            kvms = await run_blocking(
              client.list_keyvaluemaps,
              env,
              self.config.prefix,
              "dict",
            )
            result[env] = kvms

        return result

    def save_snapshot(self, data):
        self.config.snapshot_data.keyvaluemaps = data

        for env, kvms in data.items():
            path = self.full_path(f"snapshots/keyvaluemaps/{env}/keyvaluemaps.json")
            write_file(kvms, path, indentation=2)

    async def download(self):
        tasks = []
        total = 0

        for env, kvms in self.config.snapshot_data.keyvaluemaps.items():
            count = len(kvms)
            total += count
            console.echo(f"  {env}: {count} keyvaluemaps")

        console.echo(f"  Total keyvaluemaps to download: {total}")

        # store estimate globally
        self.config.total_items = getattr(self.config, "total_items", 0) + total

        for env, kvms in self.config.snapshot_data.keyvaluemaps.items():
            for kvm in kvms:
                tasks.append(asyncio.create_task(self._download(env, kvm)))

        await asyncio.gather(*tasks)

    async def _download(self, env, kvm):
        try:
            client = Keyvaluemaps(self.config.authentication, self.config.org_name, kvm)

            content = await run_blocking(complete_kvm, client, env)

            path = self.full_path(f"keyvaluemaps/{env}/{kvm}.json")

            await run_blocking(write_file, content, path, 2)

            self.progress("KeyValueMaps")

        except PaginationError:
            raise
        except HTTPError as e:
            if e.response.status_code != 404:
                raise
            self.handle_http_error(e, f" for KVM ({kvm})")

        except Exception as e:
            self.handle_error(e, env, kvm)
