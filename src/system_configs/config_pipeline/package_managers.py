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
## === CAPABILITY MAP
##

## `platform -> [managers]` candidate list (`ov#5` "Resolver precedence");
## detection (`SystemState.package_managers`) confirms which of these are
## actually present. One shared place, not duplicated per profile (`ov#16`).
CANDIDATES_BY_PLATFORM_TAG: dict[PlatformTag, tuple[PackageManager, ...]] = {
    "arch-x11": ("pacman", "aur"),
    "macos": ("brew",),
    "fedora": ("dnf",),
}

## the resolver precedence ladder's last tie-break, when neither the
## manifest order nor `prefer_package_managers` decides (`ov#5` action 5).
DEFAULT_RANKING: tuple[PackageManager, ...] = (
    "brew",
    "pacman",
    "dnf",
    "aur",
    "cargo",
)

## assumed present; never bootstrapped (`ov#14`, `MGR-4`).
SYSTEM_PACKAGE_MANAGERS: tuple[PackageManager, ...] = ("pacman", "dnf", "apt")

## the executable `detect_system_state.py` checks for with each manager key; `aur`
## has no binary of its own, so it maps to this machine's AUR helper (`paru`).
CMD_BY_PACKAGE_MANAGER: dict[PackageManager, str] = {
    "pacman": "pacman",
    "aur": "paru",
    "brew": "brew",
    "dnf": "dnf",
    "apt": "apt",
    "cargo": "cargo",
}


def get_candidate_package_managers(
    *,
    platform_tags: tuple[PlatformTag, ...],
) -> tuple[PackageManager, ...]:
    """
    The union of candidate managers over every platform tag a host carries,
    in first-seen order across `platform_tags`.

    A platform tag absent from `CANDIDATES_BY_PLATFORM_TAG` contributes no
    candidates; it is not an error here, since a host may carry tags this map
    has no opinion on.
    """
    candidates: list[PackageManager] = []
    for tag in platform_tags:
        for manager in CANDIDATES_BY_PLATFORM_TAG.get(tag, ()):
            if manager not in candidates:
                candidates.append(manager)
    return tuple(candidates)


## } MODULE
