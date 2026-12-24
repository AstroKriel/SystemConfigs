## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses

from pathlib import Path

## local
from system_configs.config_pipeline import load_toml_file
from system_configs.config_pipeline import system_profile
from system_configs.config_pipeline import validate_fields

##
## === LOAD
##


def load_system_profile(
    *,
    profile_path: Path,
) -> system_profile.SystemProfile:
    """
    Load a profile whose fields are all lists of names; a field that is left out is empty.

    This does not read `this-system.toml` yet, which has a different format;
    `load_profiles.load_profile` does.
    """
    raw_profile = load_toml_file.load_toml_file(file_path=profile_path)
    try:
        profile = _create_profile(raw_profile=raw_profile)
    except TypeError as error:
        raise ValueError(f"profile error: {profile_path}: {error}") from error
    return profile


def _create_profile(
    *,
    raw_profile: dict[str, object],
) -> system_profile.SystemProfile:
    names_by_field = {
        _field.name: validate_fields.as_texts(
            raw_profile.get(_field.name, []),
            param_name=_field.name,
        )
        for _field in dataclasses.fields(system_profile.SystemProfile)
    }
    return system_profile.SystemProfile(**names_by_field)


## } MODULE
