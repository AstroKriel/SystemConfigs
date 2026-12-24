## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import platform
import shutil

from collections.abc import Callable
from pathlib import Path

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import package_managers
from system_configs.config_pipeline import system_state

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
    os_release_path: Path = OS_RELEASE_PATH,
) -> system_state.SystemState:
    """
    Find out what this machine is, which package managers it has, and which `configs` are installed.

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
    return system_state.SystemState(
        platform_tags=platform_tags,
        package_managers=present_package_managers,
        installed_configs=tuple(
            _config.config_name for _config in configs if _check_config_is_installed(
                config=_config,
                find_program_fn=shutil.which,
            )
        ),
    )


def _get_platform_tags(
    *,
    system_name: str,
    os_release: dict[str, str] | None,
) -> tuple[str, ...]:
    """Return the operating system, and any known distribution that this one is or is based on."""
    if system_name == "Darwin":
        return ("macos",)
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
