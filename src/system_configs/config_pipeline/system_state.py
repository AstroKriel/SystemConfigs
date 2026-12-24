## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass

##
## === DATA TYPES
##


@dataclass(frozen=True)
class SystemState:
    """
    What was found on this machine.

    Fields
    ---
    - `platform_tags`:
        The operating system and distribution, such as `linux` and `arch`. The profile holds the tags
        that can't be found out, such as `hpc`.

    - `package_managers`:
        The package managers that are installed.

    - `installed_configs`:
        The configs whose program is already on the machine.
    """

    platform_tags: tuple[str, ...]
    package_managers: tuple[str, ...]
    installed_configs: tuple[str, ...] = ()


## } MODULE
