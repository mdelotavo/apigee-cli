from dataclasses import dataclass, field
from typing import Optional

APIGEE_API_CHOICES = {
  "apis",
  "keyvaluemaps",
  "targetservers",
  "caches",
  "developers",
  "apiproducts",
  "apps",
  "userroles",
}


@dataclass(eq=False, repr=False)
class Struct:
    """Compatibility base for plugins that construct arbitrary keyword records."""

    def __init__(self, **entries):
        vars(self).update(entries)


@dataclass(eq=False, repr=False)
class Authentication(Struct):
    username: Optional[str] = None
    password: Optional[str] = None
    mfa_secret: Optional[str] = None
    token: Optional[bool] = None
    zonename: Optional[str] = None


@dataclass(eq=False, repr=False)
class DeploymentOptions(Authentication):
    directory: str = ""
    org: str = ""
    name: str = ""
    environment: str = ""
    import_only: bool = False
    seamless_deploy: bool = False


@dataclass(eq=False)
class Snapshot(Struct):
    apis: dict = field(default_factory=dict)
    keyvaluemaps: dict = field(default_factory=dict)
    targetservers: dict = field(default_factory=dict)
    caches: dict = field(default_factory=dict)
    developers: list = field(default_factory=list)
    apps: dict = field(default_factory=dict)
    apiproducts: list = field(default_factory=list)
    userroles: list = field(default_factory=list)


def empty_snapshot():
    return Snapshot()
