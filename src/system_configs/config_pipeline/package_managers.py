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
    "arch": ("pacman", "aur"),
    "ubuntu": ("apt", ),
    "macos": ("brew", ),
}

## `aur` is a repository rather than a program; `paru` is the program that installs from it.
CMD_BY_PACKAGE_MANAGER: dict[PackageManager, str] = {
    "pacman": "pacman",
    "aur": "paru",
    "brew": "brew",
    "apt": "apt-get",
}

## `apply` asks before it runs any of these, so pacman and apt don't ask again. An AUR package is built by a script
## that anyone can publish, so paru still shows it and asks.
INSTALL_CMD_BY_PACKAGE_MANAGER: dict[PackageManager, tuple[str, ...]] = {
    "pacman": ("sudo", "pacman", "-S", "--needed", "--noconfirm"),
    "aur": ("paru", "-S", "--needed"),
    "apt": ("sudo", "apt-get", "install", "--yes", "--no-upgrade"),
    "brew": ("brew", "install"),
}

## apt can't install from an old list of packages; this only updates the list. pacman has no safe equivalent, since a
## newer list without a full upgrade can break Arch.
PREPARE_CMD_BY_PACKAGE_MANAGER: dict[PackageManager, tuple[str, ...]] = {
    "apt": ("sudo", "apt-get", "update"),
}

SETUP_HELP_BY_PACKAGE_MANAGER: dict[PackageManager, str] = {
    "pacman": "it comes with Arch, so check that it is on your `PATH`",
    "aur": "install `paru` as in https://github.com/Morganamilo/paru#installation",
    "apt": "it comes with Ubuntu and Linux Mint, so check that it is on your `PATH`",
    "brew": "install Homebrew as in https://brew.sh",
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
