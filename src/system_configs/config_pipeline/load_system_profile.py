## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import tomllib
from pathlib import Path
from typing import cast

## local
from system_configs.config_pipeline import system_profile
from system_configs.config_pipeline import config_problems

##
## === CONSTANTS
##

PROFILE_FIELDS = ("tools", "editors", "extras", "shell", "package_managers", "prefer_package_managers", "exclude_package_managers")

##
## === LOAD
##


def load_system_profile(
    *,
    profile_path: Path,
) -> system_profile.SystemProfile:
    """
    Parse the pipeline-native profile shape (`SystemProfile`): a flat TOML of
    string-array subscription and policy fields.

    Distinct from `system_configs.load_profiles.load_profile`, which reads the
    legacy `SystemProfile` shape (`this-system.toml`: scalar `shell`, extras
    as file paths, no `package_managers`/`prefer_package_managers`/`exclude_package_managers`).
    `overview.md`'s closing note defers migrating the tracked
    `config-profiles/*.toml` files to this shape; this loader is for the new
    format wherever it lands until then.
    """
    try:
        raw_text = profile_path.read_text()
    except OSError as error:
        raise config_problems.SystemProfileError(
            profile_path=profile_path,
            reason="file could not be read",
        ) from error
    try:
        raw_profile = tomllib.loads(raw_text)
    except tomllib.TOMLDecodeError as error:
        raise config_problems.SystemProfileError(
            profile_path=profile_path,
            reason="file is not valid TOML",
        ) from error
    fields: dict[str, tuple[str, ...]] = {}
    for field in PROFILE_FIELDS:
        value = raw_profile.get(field, [])
        if not isinstance(value, list) or not all(isinstance(item, str) for item in cast(list[object], value)):
            raise config_problems.SystemProfileError(
                profile_path=profile_path,
                reason=f"`{field}` must be a list of strings",
            )
        fields[field] = tuple(cast(list[str], value))
    return system_profile.SystemProfile(**fields)


## } MODULE
