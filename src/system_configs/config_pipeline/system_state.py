## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass, field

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

    - `installed_packages`:
        The packages that are already on the machine, out of those that a config depends on without
        there being a config for them, or that the profile lists.

    - `chosen_packages`:
        The packages that were asked for by name, not pulled in by another one, by package manager.
        Only known on Arch.
    """

    platform_tags: tuple[str, ...]
    package_managers: tuple[str, ...]
    installed_configs: tuple[str, ...] = ()
    installed_packages: tuple[str, ...] = ()
    chosen_packages: dict[str, tuple[str, ...]] = field(default_factory=dict)


## } MODULE
