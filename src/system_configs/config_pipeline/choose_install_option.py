## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from enum import Enum

## local
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import package_managers
from system_configs.config_pipeline import system_profile
from system_configs.config_pipeline import system_state

##
## === DATA TYPES
##


class Availability(Enum):
    """Whether a package manager can be used; lower values are tried first."""

    USABLE = 0
    NEEDS_SETUP = 1
    MISSING = 2


##
## === CHOOSE
##


def choose_install_option(
    *,
    install_options: tuple[config_manifest.InstallOption, ...],
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> config_manifest.InstallOption | None:
    """
    Return the best install option for this machine; `None` when every one is ruled out.

    An option is ruled out by its platform tag, or by a package manager that the profile excludes.
    A missing package manager only moves an option to the back, so the caller can say what is missing.
    """
    allowed_options = [
        _option
        for _option in install_options
        if _check_option_is_allowed(
            install_option=_option,
            state=state,
            profile=profile,
        )
    ]
    options_are_exhausted = len(allowed_options) == 0
    if options_are_exhausted:
        return None
    ## `min` returns the first of equals, so the order in the manifest breaks any tie that is left.
    return min(
        allowed_options,
        key=lambda _option: _get_rank(
            package_manager=get_package_manager(install_option=_option),
            state=state,
            profile=profile,
        ),
    )


def get_package_manager(
    *,
    install_option: config_manifest.InstallOption,
) -> package_managers.PackageManager | None:
    """Return the package manager an install option needs, if it needs one."""
    if install_option.when is None:
        return None
    else:
        return install_option.when.package_manager


def get_availability(
    *,
    package_manager: package_managers.PackageManager | None,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> Availability:
    """Return whether a package manager can be used now, after setting it up, or not at all."""
    if package_manager is None:
        return Availability.USABLE
    elif package_manager in state.package_managers:
        return Availability.USABLE
    elif package_manager in package_managers.SYSTEM_PACKAGE_MANAGERS:
        return Availability.USABLE
    elif package_manager in profile.package_managers:
        return Availability.NEEDS_SETUP
    else:
        return Availability.MISSING


def check_platform_matches(
    *,
    when: config_manifest.When | None,
    platform_tags: tuple[str, ...],
) -> bool:
    """`True` iff `when` names no platform tag, or one that this machine has."""
    if when is None:
        return True
    elif when.platform_tag is None:
        return True
    else:
        return when.platform_tag in platform_tags


##
## === RANK
##


def _check_option_is_allowed(
    *,
    install_option: config_manifest.InstallOption,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> bool:
    platform_matches = check_platform_matches(
        when=install_option.when,
        platform_tags=state.platform_tags,
    )
    package_manager = get_package_manager(install_option=install_option)
    return platform_matches and (package_manager not in profile.exclude_package_managers)


def _get_rank(
    *,
    package_manager: package_managers.PackageManager | None,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> tuple[int, int, int]:
    """Return a sort key: what is available first, then the order in the profile, then the default order."""
    availability = get_availability(
        package_manager=package_manager,
        state=state,
        profile=profile,
    )
    profile_position = _get_position(
        package_manager=package_manager,
        ranking=profile.prefer_package_managers,
    )
    default_position = _get_position(
        package_manager=package_manager,
        ranking=package_managers.DEFAULT_RANKING,
    )
    return (availability.value, profile_position, default_position)


def _get_position(
    *,
    package_manager: package_managers.PackageManager | None,
    ranking: tuple[package_managers.PackageManager, ...],
) -> int:
    """Return the position in `ranking`; one past the end when it is not listed."""
    if (package_manager is not None) and (package_manager in ranking):
        return ranking.index(package_manager)
    else:
        return len(ranking)


## } MODULE
