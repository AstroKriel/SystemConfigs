## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass
from enum import Enum

## local
from system_configs.config_pipeline import validate_fields

##
## === CONSTANTS
##

MANIFEST_FILENAME: str = "_manifest.toml"

##
## === DATA TYPES
##


class InstallKind(str, Enum):
    """An install option that is not a package."""

    CONFIG_ONLY = "config-only"
    SCRIPT = "script"


class LinkMode(str, Enum):
    """How a config file reaches its target."""

    LINK = "link"
    COPY = "copy"


@dataclass(frozen=True)
class When:
    """The machines that an install option or a link applies to; `None` means any."""

    platform_tag: str | None = None
    package_manager: str | None = None


@dataclass(frozen=True)
class Detect:
    """How to tell whether the program of a config is already on the machine."""

    command: str | None = None
    macos_app: str | None = None
    file: str | None = None

    def __post_init__(
        self,
    ) -> None:
        if (self.command is None) and (self.macos_app is None) and (self.file is None):
            raise ValueError("`detect` must set at least one of `command`, `macos_app` or `file`.")


@dataclass(frozen=True)
class InstallOption:
    """
    One way to install the package of a config.

    Fields
    ---
    - `when`:
        The machines it applies to; `None` means any.

    - `kind`:
        `None` means a package install, which is the only kind that sets `package`.
    """

    when: When | None = None
    kind: InstallKind | None = None
    package: str | None = None

    def __post_init__(
        self,
    ) -> None:
        if (self.kind is None) and (self.package is None):
            raise ValueError("a package install must set `package`.")
        if (self.kind is not None) and (self.package is not None):
            raise ValueError(f"an install of kind `{self.kind.value}` must not set `package`.")


@dataclass(frozen=True)
class ConfigLink:
    """
    One file or folder that a program reads from this repo.

    Fields
    ---
    - `source_path`:
        Relative to the folder of the config; `"."` means the whole folder.

    - `target_path`:
        The full path on the machine, where `~` means the home folder.
    """

    source_path: str
    target_path: str
    mode: LinkMode
    when: When | None = None

    def __post_init__(
        self,
    ) -> None:
        validate_fields.ensure_non_empty_text(
            self.source_path,
            param_name="link.source",
        )
        validate_fields.ensure_non_empty_text(
            self.target_path,
            param_name="link.target",
        )


@dataclass(frozen=True)
class ConfigManifest:
    """
    What a config is, how to install it, and where it links.

    Fields
    ---
    - `name`:
        The name to show, such as `Tmux`; the folder name is what identifies the config.

    - `alternatives`:
        A word shared by configs that can't be used together, such as `shell`.

    - `dependencies`:
        Names of other configs or packages; which one each name is depends on the inventory.
    """

    name: str
    install_options: tuple[InstallOption, ...]
    detect: Detect | None = None
    links: tuple[ConfigLink, ...] = ()
    alternatives: str | None = None
    dependencies: tuple[str, ...] = ()

    def __post_init__(
        self,
    ) -> None:
        validate_fields.ensure_non_empty_text(
            self.name,
            param_name="name",
        )
        num_install_options = len(self.install_options)
        if num_install_options == 0:
            raise ValueError("at least one `[[install]]` is required.")


## } MODULE
