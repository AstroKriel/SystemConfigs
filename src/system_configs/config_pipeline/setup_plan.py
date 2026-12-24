## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass
from enum import Enum

##
## === DATA TYPES
##


class ActionKind(str, Enum):
    """
    What an action does.

    `GENERATE` and `SETUP_STEP` are never planned yet, since a manifest can't describe them.
    """

    INSTALL = "install"
    GENERATE = "generate"
    LINK = "link"
    COPY = "copy"
    SETUP_STEP = "setup-step"
    UNLINK = "unlink"


@dataclass(frozen=True)
class PlannedAction:
    """
    One entry in the setup plan.

    It acts on a config, or installs a package that is not a config of its own; exactly one of
    `config_name` and `package` is set.
    """

    kind: ActionKind
    config_name: str | None = None
    package: str | None = None

    def __post_init__(
        self,
    ) -> None:
        if (self.config_name is None) == (self.package is None):
            raise ValueError("exactly one of `config_name` and `package` must be set.")
        if (self.package is not None) and (self.kind is not ActionKind.INSTALL):
            raise ValueError(f"`package` only goes with an install; got `{self.kind.value}`.")

    @property
    def subject(
        self,
    ) -> str:
        """The name of the config or package that the action is about."""
        if self.config_name is not None:
            return self.config_name
        else:
            return str(self.package)


@dataclass(frozen=True)
class SetupPlan:
    """The ordered actions that would bring this machine in line with its profile."""

    actions: tuple[PlannedAction, ...]


## } MODULE
