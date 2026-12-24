## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from pathlib import Path

## local
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import load_toml_file
from system_configs.config_pipeline import validate_fields

##
## === CONSTANTS
##

ALLOWED_WHEN_KEYS: tuple[str, ...] = ("platform_tag", "package_manager")

##
## === LOAD
##


def load_config_manifest(
    *,
    config_dir: Path,
) -> config_manifest.ConfigManifest:
    """
    Load and check the `_manifest.toml` in the folder of a config.

    Every failure raises a `FileNotFoundError`, `RuntimeError` or `ValueError` that names the file.
    """
    manifest_path = config_dir / config_manifest.MANIFEST_FILENAME
    raw_manifest = load_toml_file.load_toml_file(file_path=manifest_path)
    try:
        manifest = _create_manifest(raw_manifest=raw_manifest)
    except (TypeError, ValueError) as error:
        raise ValueError(f"manifest error: {manifest_path}: {error}") from error
    return manifest


##
## === CREATE FROM RAW TABLES
## the types check their own values; these only pick the values out of the TOML.
##


def _create_manifest(
    *,
    raw_manifest: dict[str, object],
) -> config_manifest.ConfigManifest:
    raw_install_options = validate_fields.as_tables(
        raw_manifest.get("install", []),
        param_name="install",
    )
    raw_links = validate_fields.as_tables(
        raw_manifest.get("link", []),
        param_name="link",
    )
    return config_manifest.ConfigManifest(
        name=validate_fields.as_text(
            raw_manifest.get("name"),
            param_name="name",
        ),
        install_options=tuple(
            _create_install_option(raw_install_option=_raw_install_option) for _raw_install_option in raw_install_options
        ),
        detect=_create_detect(raw_detect=raw_manifest.get("detect")),
        links=tuple(_create_link(raw_link=_raw_link) for _raw_link in raw_links),
        alternatives=validate_fields.as_optional_text(
            raw_manifest.get("alternatives"),
            param_name="alternatives",
        ),
        dependencies=validate_fields.as_texts(
            raw_manifest.get("dependencies", []),
            param_name="dependencies",
        ),
    )


def _create_install_option(
    *,
    raw_install_option: dict[str, object],
) -> config_manifest.InstallOption:
    raw_kind = raw_install_option.get("kind")
    if raw_kind is None:
        kind = None
    else:
        kind = validate_fields.as_enum_member(
            raw_kind,
            enum_type=config_manifest.InstallKind,
            param_name="install.kind",
        )
    return config_manifest.InstallOption(
        when=_create_when(raw_when=raw_install_option.get("when")),
        kind=kind,
        package=validate_fields.as_optional_text(
            raw_install_option.get("package"),
            param_name="install.package",
        ),
    )


def _create_link(
    *,
    raw_link: dict[str, object],
) -> config_manifest.ConfigLink:
    return config_manifest.ConfigLink(
        source_path=validate_fields.as_text(
            raw_link.get("source"),
            param_name="link.source",
        ),
        target_path=validate_fields.as_text(
            raw_link.get("target"),
            param_name="link.target",
        ),
        mode=validate_fields.as_enum_member(
            raw_link.get("mode"),
            enum_type=config_manifest.LinkMode,
            param_name="link.mode",
        ),
        when=_create_when(raw_when=raw_link.get("when")),
    )


def _create_when(
    *,
    raw_when: object,
) -> config_manifest.When | None:
    if raw_when is None:
        return None
    when_table = validate_fields.as_table(
        raw_when,
        param_name="when",
    )
    unknown_keys = [_key for _key in when_table if _key not in ALLOWED_WHEN_KEYS]
    unknown_keys_are_present = len(unknown_keys) > 0
    if unknown_keys_are_present:
        joined_unknown_keys = ", ".join(f"`{_key}`" for _key in unknown_keys)
        joined_allowed_keys = ", ".join(f"`{_key}`" for _key in ALLOWED_WHEN_KEYS)
        raise ValueError(f"`when` keys must be from {{{joined_allowed_keys}}}; got {joined_unknown_keys}.")
    return config_manifest.When(
        platform_tag=validate_fields.as_optional_text(
            when_table.get("platform_tag"),
            param_name="when.platform_tag",
        ),
        package_manager=validate_fields.as_optional_text(
            when_table.get("package_manager"),
            param_name="when.package_manager",
        ),
    )


def _create_detect(
    *,
    raw_detect: object,
) -> config_manifest.Detect | None:
    if raw_detect is None:
        return None
    detect_table = validate_fields.as_table(
        raw_detect,
        param_name="detect",
    )
    return config_manifest.Detect(
        command=validate_fields.as_optional_text(
            detect_table.get("command"),
            param_name="detect.command",
        ),
        macos_app=validate_fields.as_optional_text(
            detect_table.get("macos_app"),
            param_name="detect.macos_app",
        ),
        file=validate_fields.as_optional_text(
            detect_table.get("file"),
            param_name="detect.file",
        ),
    )


## } MODULE
