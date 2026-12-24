## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import TypeAlias

## local
from system_configs.config_pipeline import config_manifest

##
## === TYPE ALIASES
##

ConfigName: TypeAlias = str

##
## === DATA TYPES
##


@dataclass(frozen=True)
class Config:
    """
    One thing the repo manages.

    Fields
    ---
    - `config_name`:
        The name of its folder or of its manifest, such as `tmux` or `path-aliases`.

    - `config_dir`:
        The folder that holds the manifest, relative to the repo, such as `configs/tools/tmux`.
    """

    config_name: ConfigName
    config_dir: str
    manifest: config_manifest.ConfigManifest


def get_repo_path(
    *,
    config: Config,
    path: str,
) -> str:
    """Return a path from the manifest of a config, relative to the repo; `"."` is the folder itself."""
    return PurePosixPath(config.config_dir, path).as_posix()


@dataclass(frozen=True)
class _ConfigCollection:
    """Configs sorted by name, looked up by name."""

    configs: tuple[Config, ...]

    def __contains__(
        self,
        config_name: object,
    ) -> bool:
        return config_name in self.config_names

    def __getitem__(
        self,
        config_name: ConfigName,
    ) -> Config:
        for config in self.configs:
            if config.config_name == config_name:
                return config
        raise KeyError(config_name)

    def __len__(
        self,
    ) -> int:
        return len(self.configs)

    @property
    def config_names(
        self,
    ) -> tuple[ConfigName, ...]:
        return tuple(_config.config_name for _config in self.configs)


@dataclass(frozen=True)
class ConfigInventory(_ConfigCollection):
    """Every config found by searching `configs/`."""


@dataclass(frozen=True)
class SelectedConfigs(_ConfigCollection):
    """
    The configs in a profile, plus the configs they depend on.

    `configs_to_unlink` names the alternatives that the profile did not choose, such as bash
    when it chose zsh.
    """

    configs_to_unlink: tuple[ConfigName, ...] = ()


## } MODULE
