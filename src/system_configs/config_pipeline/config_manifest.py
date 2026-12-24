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

## `_manifest.toml` takes the name of its folder; `<name>_manifest.toml` gives a name to loose files.
MANIFEST_FILENAME: str = "_manifest.toml"

##
## === DATA TYPES
##


class InstallKind(str, Enum):
    """An install option that is not a package."""

    CONFIG_ONLY = "config-only"


class LinkMode(str, Enum):
    """How a config file reaches its target."""

    LINK = "link"
    LINK_EACH_FILE = "link-each-file"
    COPY = "copy"


class GenerateKind(str, Enum):
    """How the content of a generated file is made."""

    MERGE_JSONC = "merge-jsonc"
    INDEX_RULES = "index-rules"


class SetupStepKind(str, Enum):
    """A one-time change that is neither a link nor a package."""

    JOIN_GROUP = "join-group"
    GENERATE_LOCALE = "generate-locale"
    ENABLE_SERVICE = "enable-service"
    START_AT_LOGIN = "start-at-login"
    SET_DESKTOP_SETTING = "set-desktop-setting"
    SET_LOGIN_SHELL = "set-login-shell"
    INSTALL_EXTENSIONS = "install-extensions"
    CLONE_TMUX_PLUGINS = "clone-tmux-plugins"


ARGUMENT_NAMES_BY_KIND: dict[SetupStepKind, tuple[str, ...]] = {
    SetupStepKind.JOIN_GROUP: ("group",),
    SetupStepKind.GENERATE_LOCALE: ("locale",),
    SetupStepKind.ENABLE_SERVICE: ("service",),
    SetupStepKind.START_AT_LOGIN: ("desktop_file",),
    SetupStepKind.SET_DESKTOP_SETTING: ("channel", "property", "value"),
    SetupStepKind.SET_LOGIN_SHELL: ("shell",),
    SetupStepKind.INSTALL_EXTENSIONS: ("command", "file"),
    SetupStepKind.CLONE_TMUX_PLUGINS: ("file", "target"),
}


@dataclass(frozen=True)
class When:
    """The machines that an install option or a link applies to; `None` means any."""

    platform_tag: str | None = None
    package_manager: str | None = None


@dataclass(frozen=True)
class Detect:
    """
    How to tell whether the program of a config is already on the machine; any one match is enough.

    `commands` holds more than one when a program has a different name on each platform.
    """

    commands: tuple[str, ...] = ()
    macos_app: str | None = None
    file: str | None = None

    def __post_init__(
        self,
    ) -> None:
        no_commands = len(self.commands) == 0
        if no_commands and (self.macos_app is None) and (self.file is None):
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

    - `requires_sudo`:
        Whether the target is outside the home folder, such as under `/etc`.
    """

    source_path: str
    target_path: str
    mode: LinkMode
    when: When | None = None
    requires_sudo: bool = False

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
        target_is_in_home = self.target_path.startswith("~/")
        if target_is_in_home == self.requires_sudo:
            raise ValueError(
                f"`link.requires_sudo` must be set for a target outside `~/`, and only then; got `{self.target_path}`."
            )


@dataclass(frozen=True)
class GeneratedFile:
    """
    A file built from the files of a folder.

    Both paths are relative to the folder of the config. A link then names `output_path` as its source.

    Fields
    ---
    - `kind`:
        Either the `*.jsonc` files are merged in order of name, or an index lists the rule files.
    """

    source_path: str
    output_path: str
    kind: GenerateKind = GenerateKind.MERGE_JSONC

    def __post_init__(
        self,
    ) -> None:
        validate_fields.ensure_non_empty_text(
            self.source_path,
            param_name="generate.source",
        )
        validate_fields.ensure_non_empty_text(
            self.output_path,
            param_name="generate.output",
        )


@dataclass(frozen=True)
class SetupStep:
    """A one-time change; `ARGUMENT_NAMES_BY_KIND` lists the arguments that each kind takes."""

    kind: SetupStepKind
    arguments: dict[str, str]
    when: When | None = None

    def __post_init__(
        self,
    ) -> None:
        argument_names = ARGUMENT_NAMES_BY_KIND[self.kind]
        if set(self.arguments) != set(argument_names):
            joined_names = ", ".join(f"`{_name}`" for _name in argument_names)
            raise ValueError(f"a setup step of kind `{self.kind.value}` must set exactly {joined_names}.")


@dataclass(frozen=True)
class Fix:
    """Why a config works around a problem, and when it can be deleted."""

    problem: str
    delete_when: str

    def __post_init__(
        self,
    ) -> None:
        validate_fields.ensure_non_empty_text(
            self.problem,
            param_name="fix.problem",
        )
        validate_fields.ensure_non_empty_text(
            self.delete_when,
            param_name="fix.delete_when",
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

    - `fix`:
        Only set by a config that works around a known problem.
    """

    name: str
    install_options: tuple[InstallOption, ...]
    detect: Detect | None = None
    links: tuple[ConfigLink, ...] = ()
    alternatives: str | None = None
    dependencies: tuple[str, ...] = ()
    generated_files: tuple[GeneratedFile, ...] = ()
    setup_steps: tuple[SetupStep, ...] = ()
    fix: Fix | None = None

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
