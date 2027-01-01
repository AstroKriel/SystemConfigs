## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from pathlib import Path

## local
from system_configs.config_pipeline import (
    load_toml_file,
    package_managers,
    system_profile,
    validate_fields,
)

##
## === LOAD
##


def load_system_profile(
    *,
    profile_path: Path,
) -> system_profile.SystemProfile:
    """Load `this-system.toml`, or a profile under `config-profiles/`; every key is optional."""
    raw_profile = load_toml_file.load_toml_file(file_path=profile_path)
    try:
        profile = _create_profile(raw_profile=raw_profile)
    except (TypeError, ValueError) as error:
        raise ValueError(f"profile error: {profile_path}: {error}") from error
    return profile


def _create_profile(
    *,
    raw_profile: dict[str, object],
) -> system_profile.SystemProfile:
    return system_profile.SystemProfile(
        platform_tags=validate_fields.as_texts(raw_profile.get("platforms", []), param_name="platforms"),
        shell=validate_fields.as_optional_text(raw_profile.get("shell"), param_name="shell"),
        tools=validate_fields.as_texts(raw_profile.get("tools", []), param_name="tools"),
        editors=validate_fields.as_texts(raw_profile.get("editors", []), param_name="editors"),
        extras=validate_fields.as_texts(raw_profile.get("extras", []), param_name="extras"),
        set_login_shell=validate_fields.as_bool(
            raw_profile.get("set_login_shell", True),
            param_name="set_login_shell",
        ),
        package_managers=validate_fields.as_texts(
            raw_profile.get("package_managers", []),
            param_name="package_managers",
        ),
        prefer_package_managers=validate_fields.as_texts(
            raw_profile.get("prefer_package_managers", []),
            param_name="prefer_package_managers",
        ),
        exclude_package_managers=validate_fields.as_texts(
            raw_profile.get("exclude_package_managers", []),
            param_name="exclude_package_managers",
        ),
        packages=_create_packages(raw_packages=raw_profile.get("packages")),
    )


def _create_packages(
    *,
    raw_packages: object,
) -> dict[package_managers.PackageManager, tuple[str, ...]] | None:
    if raw_packages is None:
        return None
    packages_table = validate_fields.as_table(raw_packages, param_name="packages")
    return {
        _package_manager: validate_fields.as_texts(_raw_names, param_name=f"packages.{_package_manager}")
        for _package_manager, _raw_names in packages_table.items()
    }


## } MODULE
