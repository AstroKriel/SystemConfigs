## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass
from enum import Enum

## local
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import package_managers

##
## === DATA TYPES
##


class ActionKind(str, Enum):
    """What an action does."""

    INSTALL = "install"
    GENERATE = "generate"
    LINK = "link"
    COPY = "copy"
    SETUP_STEP = "setup-step"
    UNLINK = "unlink"


@dataclass(frozen=True)
class PlannedInstall:
    """A package to install, under the name its package manager uses."""

    package_manager: package_managers.PackageManager
    package: str


@dataclass(frozen=True)
class PlannedLink:
    """A link or copy to make; `source_path` is relative to the repo."""

    source_path: str
    target_path: str
    requires_sudo: bool = False


@dataclass(frozen=True)
class PlannedAction:
    """
    One entry in the setup plan.

    Fields
    ---
    - `config_name`:
        `None` only for the install of a package that is not a config of its own.

    - `install`:
        Set for an install, and only then.

    - `link`:
        Set for a link or a copy, and only then.

    - `generated_file`:
        Set for a file to generate, and only then; its paths are relative to the repo.

    - `setup_step`:
        Set for a setup step, and only then.
    """

    kind: ActionKind
    config_name: str | None = None
    install: PlannedInstall | None = None
    link: PlannedLink | None = None
    generated_file: config_manifest.GeneratedFile | None = None
    setup_step: config_manifest.SetupStep | None = None

    def __post_init__(
        self,
    ) -> None:
        if (self.config_name is None) and (self.kind is not ActionKind.INSTALL):
            raise ValueError(f"`config_name` must be set for an action of kind `{self.kind.value}`.")
        self._ensure_detail_matches_kind(
            detail=self.install,
            kinds=(ActionKind.INSTALL, ),
            param_name="install",
        )
        self._ensure_detail_matches_kind(
            detail=self.link,
            kinds=(ActionKind.LINK, ActionKind.COPY),
            param_name="link",
        )
        self._ensure_detail_matches_kind(
            detail=self.generated_file,
            kinds=(ActionKind.GENERATE, ),
            param_name="generated_file",
        )
        self._ensure_detail_matches_kind(
            detail=self.setup_step,
            kinds=(ActionKind.SETUP_STEP, ),
            param_name="setup_step",
        )

    def _ensure_detail_matches_kind(
        self,
        *,
        detail: object,
        kinds: tuple[ActionKind, ...],
        param_name: str,
    ) -> None:
        detail_is_set = detail is not None
        detail_is_needed = self.kind in kinds
        if detail_is_set != detail_is_needed:
            raise ValueError(f"`{param_name}` does not fit an action of kind `{self.kind.value}`.")

    @property
    def subject(
        self,
    ) -> str:
        """The name of the config or package that the action is about."""
        if self.config_name is not None:
            return self.config_name
        elif self.install is not None:
            return self.install.package
        else:
            raise ValueError("an action must have a config or a package.")


@dataclass(frozen=True)
class SetupPlan:
    """
    The ordered actions that would bring this machine in line with its profile.

    `skipped_configs` names the configs whose program is missing on a machine where nothing is installed.
    """

    actions: tuple[PlannedAction, ...]
    skipped_configs: tuple[str, ...] = ()


## } MODULE
