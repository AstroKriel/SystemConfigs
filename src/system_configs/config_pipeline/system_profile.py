## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass

## local
from system_configs.config_pipeline import package_managers, validate_fields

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
        Config names, or the path of a file that a config links, such as `hpc/scheduler.sh`.

    - `package_managers`:
        Which this machine must have; one that is missing is a problem, even if nothing needs it.

    - `prefer_package_managers`:
        Which to try first, in order.

    - `exclude_package_managers`:
        Which never to use.

    - `packages`:
        The packages to have on this machine that no config needs, by package manager; `None` means
        that the profile does not keep track of them.
    """

    platform_tags: tuple[str, ...] = ()
    shell: str | None = None
    tools: tuple[str, ...] = ()
    editors: tuple[str, ...] = ()
    extras: tuple[str, ...] = ()
    set_login_shell: bool = True
    package_managers: tuple[str, ...] = ()
    prefer_package_managers: tuple[str, ...] = ()
    exclude_package_managers: tuple[str, ...] = ()
    packages: dict[str, tuple[str, ...]] | None = None

    def __post_init__(
        self,
    ) -> None:
        if self.packages is not None:
            validate_fields.ensure_known_keys(
                self.packages,
                known_keys=tuple(package_managers.CMD_BY_PACKAGE_MANAGER),
                param_name="packages",
            )
            self._ensure_packages_are_not_excluded(packages=self.packages)

    def _ensure_packages_are_not_excluded(
        self,
        *,
        packages: dict[str, tuple[str, ...]],
    ) -> None:
        for package_manager in packages:
            if package_manager in self.exclude_package_managers:
                raise ValueError(f"`packages` lists some for `{package_manager}`, which the profile excludes.")


## } MODULE
