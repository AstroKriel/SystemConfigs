## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import platform
import shutil

from collections.abc import Callable
from pathlib import Path

## third-party
from huginn import manage_shell

## local
from system_configs.config_pipeline import (
    config_inventory,
    package_managers,
    system_profile,
    system_state,
)

##
## === CONSTANTS
##

OS_RELEASE_PATH: Path = Path("/etc/os-release")
MACOS_APP_DIRS: tuple[Path, ...] = (Path("/Applications"), Path("~/Applications"))

## Linux Mint says it is like `ubuntu`, so it gets that tag.
KNOWN_DISTRIBUTIONS: tuple[str, ...] = ("arch", "ubuntu", "fedora")

## tags that can be found out, so a profile that has one can be checked against the machine.
DETECTABLE_PLATFORM_TAGS: tuple[str, ...] = ("linux", "macos", *KNOWN_DISTRIBUTIONS)

##
## === DETECT
##


def detect_system_state(
    *,
    configs: tuple[config_inventory.Config, ...] = (),
    profile: system_profile.SystemProfile | None = None,
    os_release_path: Path = OS_RELEASE_PATH,
) -> system_state.SystemState:
    """
    Find out what this machine is, which package managers it has, and which `configs` are installed.

    The packages that were asked for by name are only looked up for a `profile` that keeps track of them.

    This is the only stage that looks at the machine; the others are given the `SystemState`.
    """
    platform_tags = _get_platform_tags(
        system_name=platform.system(),
        os_release=_load_os_release(os_release_path=os_release_path),
    )
    candidates = package_managers.get_candidate_package_managers(platform_tags=platform_tags)
    present_package_managers = _get_present_package_managers(
        candidates=candidates,
        find_program_fn=shutil.which,
    )
    config_names = {_config.config_name for _config in configs}
    dependencies = {_dependency for _config in configs for _dependency in _config.manifest.dependencies}
    if (profile is None) or (profile.packages is None):
        listed_packages: set[str] = set()
        chosen_packages: dict[package_managers.PackageManager, tuple[str, ...]] = {}
    else:
        listed_packages = {_package for _names in profile.packages.values() for _package in _names}
        chosen_packages = _find_chosen_packages(present_package_managers=present_package_managers)
    return system_state.SystemState(
        platform_tags=platform_tags,
        package_managers=present_package_managers,
        installed_configs=tuple(
            _config.config_name for _config in configs if _check_config_is_installed(
                config=_config,
                find_program_fn=shutil.which,
            )
        ),
        installed_packages=_find_installed_packages(
            packages=tuple(sorted((dependencies - config_names) | listed_packages)),
            present_package_managers=present_package_managers,
        ),
        chosen_packages=chosen_packages,
    )


def _get_platform_tags(
    *,
    system_name: str,
    os_release: dict[str, str] | None,
) -> tuple[str, ...]:
    """Return the operating system, and any known distribution that this one is or is based on."""
    if system_name == "Darwin":
        return ("macos", )
    elif system_name != "Linux":
        return ()
    if os_release is None:
        distributions = []
    else:
        distributions = [os_release.get("ID", ""), *os_release.get("ID_LIKE", "").split()]
    known_distributions = tuple(_name for _name in KNOWN_DISTRIBUTIONS if _name in distributions)
    return ("linux", *known_distributions)


def _check_config_is_installed(
    *,
    config: config_inventory.Config,
    find_program_fn: Callable[[str], str | None],
) -> bool:
    """`True` iff any of the signs in `detect` is there; a config without `detect` has no program."""
    detect = config.manifest.detect
    if detect is None:
        return False
    command_is_found = any(find_program_fn(_command) is not None for _command in detect.commands)
    app_is_found = (detect.macos_app is not None) and any(
        (_apps_dir.expanduser() / detect.macos_app).exists() for _apps_dir in MACOS_APP_DIRS
    )
    file_is_found = (detect.file is not None) and Path(detect.file).expanduser().exists()
    return command_is_found or app_is_found or file_is_found


def _get_present_package_managers(
    *,
    candidates: tuple[str, ...],
    find_program_fn: Callable[[str], str | None],
) -> tuple[str, ...]:
    present_package_managers: list[str] = []
    for package_manager in candidates:
        package_manager_cmd = package_managers.CMD_BY_PACKAGE_MANAGER.get(package_manager, package_manager)
        program_path = find_program_fn(package_manager_cmd)
        if program_path is not None:
            present_package_managers.append(package_manager)
    return tuple(present_package_managers)


def _find_installed_packages(
    *,
    packages: tuple[str, ...],
    present_package_managers: tuple[str, ...],
) -> tuple[str, ...]:
    """Ask the package manager of this system which of `packages` it has; paru shares the list of pacman."""
    packages_are_given = len(packages) > 0
    if not packages_are_given:
        return ()
    if "pacman" in present_package_managers:
        ## this prints the packages that are missing, and counts one that provides another.
        output = _query_packages(cmd_parts=["pacman", "-T", *packages])
        missing_packages = output.split()
        return tuple(_package for _package in packages if _package not in missing_packages)
    elif "apt" in present_package_managers:
        output = _query_packages(
            cmd_parts=["dpkg-query", "--show", "--showformat=${db:Status-Status} ${Package}\\n", *packages],
        )
        return tuple(_package for _package in packages if f"installed {_package}" in output.splitlines())
    elif "brew" in present_package_managers:
        output = _query_packages(cmd_parts=["brew", "list", "--versions", *packages])
        found_packages = [_line.split()[0] for _line in output.splitlines() if _line.strip() != ""]
        return tuple(_package for _package in packages if _package in found_packages)
    else:
        return ()


def _find_chosen_packages(
    *,
    present_package_managers: tuple[str, ...],
) -> dict[package_managers.PackageManager, tuple[str, ...]]:
    """Return the packages that were asked for by name; one that pacman has no source for counts as from the AUR."""
    if "pacman" not in present_package_managers:
        return {}
    return {
        "pacman": tuple(_query_packages(cmd_parts=["pacman", "-Qqen"]).split()),
        "aur": tuple(_query_packages(cmd_parts=["pacman", "-Qqem"]).split()),
    }


def _query_packages(
    *,
    cmd_parts: list[str],
) -> str:
    """Return what the package manager prints; it fails when any package is missing, which is an answer too."""
    return manage_shell.query_cmd_and_capture_outcome(cmd_parts=cmd_parts).stdout


def _load_os_release(
    *,
    os_release_path: Path,
) -> dict[str, str] | None:
    """Read the `KEY=value` lines of `/etc/os-release`; `None` when there is no such file, as on macOS."""
    file_exists = os_release_path.is_file()
    if not file_exists:
        return None
    fields: dict[str, str] = {}
    for line in os_release_path.read_text().splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            fields[key.strip()] = value.strip().strip('"')
    return fields


## } MODULE
