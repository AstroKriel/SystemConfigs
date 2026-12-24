## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass

## local
from system_configs.config_pipeline import config_inventory

##
## === DATA TYPES
##


@dataclass(frozen=True)
class SystemProfile:
    """
    The configs one machine should have, and which package managers it may use.

    The config lists are only split by category to make the TOML easier to read. This is not the
    `SystemProfile` in `load_profiles.py`, which the live scripts still use.

    Fields
    ---
    - `package_managers`:
        Package managers to set up if they are missing, each one a config like any other.

    - `prefer_package_managers`:
        Which to try first, in order.

    - `exclude_package_managers`:
        Which never to use.
    """

    tools: tuple[str, ...] = ()
    editors: tuple[str, ...] = ()
    extras: tuple[str, ...] = ()
    shell: tuple[str, ...] = ()
    package_managers: tuple[str, ...] = ()
    prefer_package_managers: tuple[str, ...] = ()
    exclude_package_managers: tuple[str, ...] = ()

    @property
    def config_names(
        self,
    ) -> tuple[config_inventory.ConfigName, ...]:
        """Every config the profile lists, sorted, without repeats."""
        listed_names = {
            *self.tools,
            *self.editors,
            *self.extras,
            *self.shell,
            *self.package_managers,
        }
        return tuple(sorted(listed_names))


## } MODULE
