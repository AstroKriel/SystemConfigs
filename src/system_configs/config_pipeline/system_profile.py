## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass

## local
from system_configs.config_pipeline import config_inventory

##
## === TYPES
##


@dataclass(frozen=True)
class SystemProfile:
    """
    A profile's subscription intent (`FIL-1`): the config keys it opts into.

    The lists are grouped only for readability in the source TOML; the filter
    unions them into one subscription set. alternatives membership is not read
    from these lists, it comes from each `ConfigManifest.alternatives` (`FIL-4`). This is
    the pipeline-native profile; migrating the legacy `SystemProfile` (extras
    as file paths, scalar `shell`, no `package_managers`) is deferred (`overview.md`).
    """

    tools: tuple[str, ...] = ()
    editors: tuple[str, ...] = ()
    extras: tuple[str, ...] = ()
    shell: tuple[str, ...] = ()
    package_managers: tuple[str, ...] = ()

    ## install option-selection policy (`ov#13`), not subscription intent; excluded
    ## from `subscriptions` below.
    prefer_package_managers: tuple[str, ...] = ()
    exclude_package_managers: tuple[str, ...] = ()

    @property
    def subscriptions(
        self,
    ) -> tuple[config_inventory.ConfigName, ...]:
        """Every subscribed config key, de-duplicated and sorted for determinism."""
        merged = (
            *self.tools,
            *self.editors,
            *self.extras,
            *self.shell,
            *self.package_managers,
        )
        return tuple(sorted(set(merged)))


## } MODULE
