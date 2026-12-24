## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass

##
## === TYPES
##


@dataclass(frozen=True)
class SystemState:
    """
    The detected fact a host presents to `build_setup_plan`: platform tags and
    present package managers (`ov#13`).

    `platform_tags` carries compound platform keys (`"arch-x11"`, `"macos"`,
    `"fedora"`), matched against `ConfigManifest` `when.platform_tag` and looked up in
    `package_managers.CANDIDATES_BY_PLATFORM_TAG`; not the legacy profile's
    generic tag list (`"linux"`, `"x11"`, ...).

    Always hand-constructed in tests, never probed (`config_plan.md`
    "Isolation"). The impure host probe that builds one for real belongs to
    `detect_system_state.py`, not yet written.
    """

    platform_tags: tuple[str, ...]
    package_managers: tuple[str, ...]


## } MODULE
