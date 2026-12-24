## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import os
import platform
import shutil

from collections.abc import Callable
from pathlib import Path

## local
from system_configs.config_pipeline import package_managers
from system_configs.config_pipeline import system_state

##
## === CONSTANTS
##

OS_RELEASE_PATH: Path = Path("/etc/os-release")

##
## === DETECT
##


def detect_system_state(
    *,
    os_release_path: Path = OS_RELEASE_PATH,
) -> system_state.SystemState:
    """
    Find out what this machine is and which package managers it has.

    This is the only stage that looks at the machine; the others are given the `SystemState`.
    """
    platform_tags = _get_platform_tags(
        system_name=platform.system(),
        os_release=_load_os_release(os_release_path=os_release_path),
        session_type=os.environ.get("XDG_SESSION_TYPE"),
    )
    candidates = package_managers.get_candidate_package_managers(platform_tags=platform_tags)
    present_package_managers = _get_present_package_managers(
        candidates=candidates,
        find_program_fn=shutil.which,
    )
    return system_state.SystemState(
        platform_tags=platform_tags,
        package_managers=present_package_managers,
    )


def _get_platform_tags(
    *,
    system_name: str,
    os_release: dict[str, str] | None,
    session_type: str | None,
) -> tuple[str, ...]:
    """Return the platform tags for these facts; only Arch on X11 and macOS are known so far."""
    if os_release is None:
        distribution = None
    else:
        distribution = os_release.get("ID")
    if system_name == "Darwin":
        return ("macos",)
    elif (system_name == "Linux") and (distribution == "arch") and (session_type == "x11"):
        return ("arch-x11",)
    else:
        return ()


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
