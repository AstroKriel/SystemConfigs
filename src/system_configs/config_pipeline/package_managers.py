## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from typing import TypeAlias

##
## === TYPE ALIASES
##

PackageManager: TypeAlias = str
PlatformTag: TypeAlias = str

##
## === KNOWN PACKAGE MANAGERS
##

## what to look for on each platform; only the ones found on the machine are used.
CANDIDATES_BY_PLATFORM_TAG: dict[PlatformTag, tuple[PackageManager, ...]] = {
    "arch-x11": ("pacman", "aur"),
    "macos": ("brew",),
    "fedora": ("dnf",),
}

## breaks ties between usable package managers that the profile does not rank.
DEFAULT_RANKING: tuple[PackageManager, ...] = (
    "brew",
    "pacman",
    "dnf",
    "aur",
    "cargo",
)

## come with the operating system, so they are assumed to be there and never set up.
SYSTEM_PACKAGE_MANAGERS: tuple[PackageManager, ...] = ("pacman", "dnf", "apt")

## `aur` is a repository rather than a program; `paru` is the program that installs from it.
CMD_BY_PACKAGE_MANAGER: dict[PackageManager, str] = {
    "pacman": "pacman",
    "aur": "paru",
    "brew": "brew",
    "dnf": "dnf",
    "apt": "apt",
    "cargo": "cargo",
}

##
## === LOOK UP
##


def get_candidate_package_managers(
    *,
    platform_tags: tuple[PlatformTag, ...],
) -> tuple[PackageManager, ...]:
    """Return the package managers to look for, in the order of `platform_tags`; unknown tags add none."""
    candidates: list[PackageManager] = []
    for platform_tag in platform_tags:
        for package_manager in CANDIDATES_BY_PLATFORM_TAG.get(platform_tag, ()):
            if package_manager not in candidates:
                candidates.append(package_manager)
    return tuple(candidates)


## } MODULE
