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
        Words for what the machine is, such as `arch-x11`; matched against `when.platform_tag`.

    - `package_managers`:
        The package managers that are installed.
    """

    platform_tags: tuple[str, ...]
    package_managers: tuple[str, ...]


## } MODULE
