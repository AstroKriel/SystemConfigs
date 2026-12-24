## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass
from typing import TypeAlias

## local
from system_configs.config_pipeline import config_manifest

##
## === TYPE ALIASES
##

ConfigName: TypeAlias = str

##
## === TYPES
##


@dataclass(frozen=True)
class _ConfigCollection:
    """
    Read-only, mapping-like access over sorted `config_name -> ConfigManifest`
    entries, shared by the full and filtered registries so they present the
    same interface (`FIL-5`: a filtered registry is a subset, not a new shape).
    """

    entries: tuple[tuple[ConfigName, config_manifest.ConfigManifest], ...]
    configs_to_unlink: tuple[ConfigName, ...] = ()

    def keys(
        self,
    ) -> tuple[ConfigName, ...]:
        return tuple(key for key, _ in self.entries)

    def as_map(
        self,
    ) -> dict[ConfigName, config_manifest.ConfigManifest]:
        return {key: manifest for key, manifest in self.entries}

    def __contains__(
        self,
        key: object,
    ) -> bool:
        return any(key == existing for existing, _ in self.entries)

    def __getitem__(
        self,
        key: ConfigName,
    ) -> config_manifest.ConfigManifest:
        for existing, manifest in self.entries:
            if existing == key:
                return manifest
        raise KeyError(key)

    def __len__(
        self,
    ) -> int:
        return len(self.entries)


@dataclass(frozen=True)
class ConfigInventory(_ConfigCollection):
    """
    The whole `configs/` tree as a `config_name -> ConfigManifest` map (`FUL`).

    Keys are unique across groups (`FUL-2`) and `entries` are stored sorted by
    key, so the registry is a deterministic function of the tree (`FUL-3`).
    Relationships (`dependencies`, `alternatives`) live on each `ConfigManifest`, kept raw
    (`FUL-4`, `FUL-5`); this type does not flatten them.
    """


@dataclass(frozen=True)
class SelectedConfigs(_ConfigCollection):
    """
    A `ConfigInventory` restricted to a profile's subscriptions plus their
    `dependencies`-closure over configs (`FIL`).

    Structurally identical to `ConfigInventory`: a strict subset with
    relationships intact (`FIL-5`), entries sorted by key (`FIL-6`).

    `configs_to_unlink` holds the unsubscribed sibling of each subscribed alternatives
    member, sorted, for `build_setup_plan` to emit as derived teardown actions
    (`FIL-4`, `ov#15`); it is always empty on a `ConfigInventory`.
    """


## } MODULE
