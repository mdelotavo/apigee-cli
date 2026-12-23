from abc import ABC, abstractmethod
from pathlib import Path

from requests.exceptions import HTTPError
from tqdm import tqdm

from .pagination import PaginationError
from apigee import console
from apigee.exceptions import log_and_echo_http_error


class BaseBackup(ABC):

    def __init__(self, config):
        self.config = config

    async def run(self):
        try:
            data = await self.snapshot()
            self.save_snapshot(data)
            await self.download()
        except PaginationError:
            raise
        except Exception as e:
            console.echo(f"[ERROR] {self.__class__.__name__}: {e}")

    @abstractmethod
    async def snapshot(self):
        pass

    @abstractmethod
    def save_snapshot(self, data):
        pass

    @abstractmethod
    async def download(self):
        pass

    def full_path(self, subpath: str) -> Path:
        return Path(self.config.working_org_directory) / subpath

    def progress(self, label: str):
        # just increment a counter
        if not hasattr(self.config, "completed"):
            self.config.completed = 0

        self.config.completed += 1

    def handle_http_error(self, error: HTTPError, message: str):
        log_and_echo_http_error(error, append_message=message)

    def handle_error(self, error: Exception, *ctx):
        console.echo(f"{type(error).__name__}: {ctx}")
