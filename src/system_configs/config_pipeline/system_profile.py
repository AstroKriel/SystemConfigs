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
class SystemProfile:
    """
    The configs one machine should have, and which package managers it may use.

    This is not the `SystemProfile` in `load_profiles.py`, which the live scripts still use, but both
    read the same `this-system.toml`.

    Fields
    ---
    - `platform_tags`:
        What the machine is, such as `linux`, `x11` or `hpc`; matched against `when.platform_tag`.

    - `extras`:
        Config names, or the path of a file that a config links, such as `hpc/pbs.sh`.

    - `link_rules`:
        Whether to use the `rules` config.

    - `package_managers`:
        Which this machine must have; one that is missing is a problem, even if nothing needs it.

    - `prefer_package_managers`:
        Which to try first, in order.

    - `exclude_package_managers`:
        Which never to use.
    """

    platform_tags: tuple[str, ...] = ()
    shell: str | None = None
    tools: tuple[str, ...] = ()
    editors: tuple[str, ...] = ()
    extras: tuple[str, ...] = ()
    link_rules: bool = False
    set_login_shell: bool = True
    package_managers: tuple[str, ...] = ()
    prefer_package_managers: tuple[str, ...] = ()
    exclude_package_managers: tuple[str, ...] = ()


## } MODULE
