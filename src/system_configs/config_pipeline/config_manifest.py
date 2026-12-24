## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import cast

## local
from system_configs.config_pipeline import config_problems

##
## === CONSTANTS
##

MANIFEST_FILENAME = "_manifest.toml"

ALLOWED_WHEN_KEYS = ("platform_tag", "package_manager")
INSTALL_KINDS = ("config-only", "script")
LINK_MODES = ("link", "copy")

##
## === TYPES
##


@dataclass(frozen=True)
class When:
    """A `[[install]]` or `[[link]]` predicate; keys are a subset of `ALLOWED_WHEN_KEYS`."""

    platform_tag: str | None
    package_manager: str | None


@dataclass(frozen=True)
class Detect:
    """The presence gate; not an action (`ov#6`)."""

    command: str | None
    macos_app: str | None
    file: str | None


@dataclass(frozen=True)
class InstallOption:
    """One acceptable way to install; `kind` omitted means a package install."""

    when: When | None
    kind: str | None
    package: str | None


@dataclass(frozen=True)
class ConfigLink:
    """One link entry; `source` is a filename or `"."` for the whole directory."""

    when: When | None
    source: str
    target: str
    mode: str


@dataclass(frozen=True)
class ConfigManifest:
    """A parsed `_manifest.toml`; relationships (`dependencies`, `alternatives`) kept raw."""

    name: str
    detect: Detect | None
    installs: tuple[InstallOption, ...]
    links: tuple[ConfigLink, ...]
    alternatives: str | None
    dependencies: tuple[str, ...]


##
## === PARSE
##


def load_config_manifest(
    *,
    config_dir: Path,
) -> ConfigManifest:
    """
    Load and validate the `_manifest.toml` in a config directory.

    Pure and total (`SPEC-8`): reads only the one file, and converts every
    failure into a typed `ConfigManifestError`; it never raises an untyped
    exception.
    """
    manifest_path = config_dir / MANIFEST_FILENAME
    if not manifest_path.is_file():
        raise config_problems.ConfigManifestMissingError(config_dir=config_dir)
    try:
        raw_text = manifest_path.read_text()
    except OSError as error:
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason="file could not be read",
        ) from error
    try:
        raw_manifest = tomllib.loads(raw_text)
    except tomllib.TOMLDecodeError as error:
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason="file is not valid TOML",
        ) from error
    return _build_config_manifest(
        manifest_path=manifest_path,
        raw_manifest=cast(dict[str, object], raw_manifest),
    )


def _build_config_manifest(
    *,
    manifest_path: Path,
    raw_manifest: dict[str, object],
) -> ConfigManifest:
    name = raw_manifest.get("name")
    if not isinstance(name, str) or not name.strip():
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason="`name` must be a non-empty string",
        )
    raw_installs = raw_manifest.get("install", [])
    if not isinstance(raw_installs, list) or len(cast(list[object], raw_installs)) == 0:
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason="at least one `[[install]]` is required",
        )
    installs = tuple(
        _build_install(
            manifest_path=manifest_path,
            raw_install=cast(dict[str, object], raw_install),
        )
        for raw_install in cast(list[object], raw_installs)
    )
    raw_links = raw_manifest.get("link", [])
    if not isinstance(raw_links, list):
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason="`link` must be a list of tables",
        )
    links = tuple(
        _build_link(
            manifest_path=manifest_path,
            raw_link=cast(dict[str, object], raw_link),
        )
        for raw_link in cast(list[object], raw_links)
    )
    detect = _build_detect(
        manifest_path=manifest_path,
        raw_detect=raw_manifest.get("detect"),
    )
    alternatives = _as_optional_str(
        manifest_path=manifest_path,
        field="alternatives",
        value=raw_manifest.get("alternatives"),
    )
    dependencies = _as_str_tuple(
        manifest_path=manifest_path,
        field="dependencies",
        value=raw_manifest.get("dependencies", []),
    )
    return ConfigManifest(
        name=name,
        detect=detect,
        installs=installs,
        links=links,
        alternatives=alternatives,
        dependencies=dependencies,
    )


def _build_install(
    *,
    manifest_path: Path,
    raw_install: dict[str, object],
) -> InstallOption:
    kind = raw_install.get("kind")
    if kind is not None and kind not in INSTALL_KINDS:
        allowed = ", ".join(f"`{value}`" for value in INSTALL_KINDS)
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason=f"`kind` must be one of {{{allowed}}} when set; got `{kind}`",
        )
    package = _as_optional_str(
        manifest_path=manifest_path,
        field="package",
        value=raw_install.get("package"),
    )
    has_package = package is not None
    if kind is None and not has_package:
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason="a package install requires `package`",
        )
    if kind is not None and has_package:
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason=f"`{kind}` install must not set `package`",
        )
    when = _build_when(
        manifest_path=manifest_path,
        raw_when=raw_install.get("when"),
    )
    return InstallOption(
        when=when,
        kind=kind,
        package=package,
    )


def _build_link(
    *,
    manifest_path: Path,
    raw_link: dict[str, object],
) -> ConfigLink:
    source = _as_required_str(
        manifest_path=manifest_path,
        field="link.source",
        value=raw_link.get("source"),
    )
    target = _as_required_str(
        manifest_path=manifest_path,
        field="link.target",
        value=raw_link.get("target"),
    )
    mode = raw_link.get("mode")
    if mode not in LINK_MODES:
        allowed = ", ".join(f"`{value}`" for value in LINK_MODES)
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason=f"`link.mode` must be one of {{{allowed}}}; got `{mode}`",
        )
    when = _build_when(
        manifest_path=manifest_path,
        raw_when=raw_link.get("when"),
    )
    return ConfigLink(
        when=when,
        source=source,
        target=target,
        mode=mode,
    )


def _build_when(
    *,
    manifest_path: Path,
    raw_when: object,
) -> When | None:
    if raw_when is None:
        return None
    if not isinstance(raw_when, dict):
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason="`when` must be a table",
        )
    when = cast(dict[str, object], raw_when)
    unknown_keys = tuple(key for key in when if key not in ALLOWED_WHEN_KEYS)
    if unknown_keys:
        joined = ", ".join(f"`{key}`" for key in unknown_keys)
        allowed = ", ".join(f"`{key}`" for key in ALLOWED_WHEN_KEYS)
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason=f"`when` has unknown key(s): {joined}; allowed: {allowed}",
        )
    return When(
        platform_tag=_as_optional_str(
            manifest_path=manifest_path,
            field="when.platform_tag",
            value=when.get("platform_tag"),
        ),
        package_manager=_as_optional_str(
            manifest_path=manifest_path,
            field="when.package_manager",
            value=when.get("package_manager"),
        ),
    )


def _build_detect(
    *,
    manifest_path: Path,
    raw_detect: object,
) -> Detect | None:
    if raw_detect is None:
        return None
    if not isinstance(raw_detect, dict):
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason="`[detect]` must be a table",
        )
    detect = cast(dict[str, object], raw_detect)
    command = _as_optional_str(
        manifest_path=manifest_path,
        field="detect.command",
        value=detect.get("command"),
    )
    macos_app = _as_optional_str(
        manifest_path=manifest_path,
        field="detect.macos_app",
        value=detect.get("macos_app"),
    )
    target_file = _as_optional_str(
        manifest_path=manifest_path,
        field="detect.file",
        value=detect.get("file"),
    )
    if command is None and macos_app is None and target_file is None:
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason="`[detect]` must set at least one of `command`, `macos_app`, `file`",
        )
    return Detect(
        command=command,
        macos_app=macos_app,
        file=target_file,
    )


##
## === FIELD COERCION
##


def _as_required_str(
    *,
    manifest_path: Path,
    field: str,
    value: object,
) -> str:
    if not isinstance(value, str) or not value:
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason=f"`{field}` must be a non-empty string",
        )
    return value


def _as_optional_str(
    *,
    manifest_path: Path,
    field: str,
    value: object,
) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason=f"`{field}` must be a string when set",
        )
    return value


def _as_str_tuple(
    *,
    manifest_path: Path,
    field: str,
    value: object,
) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason=f"`{field}` must be a list of strings",
        )
    items = cast(list[object], value)
    if not all(isinstance(item, str) for item in items):
        raise config_problems.ConfigManifestSchemaError(
            manifest_path=manifest_path,
            reason=f"`{field}` must contain only strings",
        )
    return tuple(cast(list[str], items))


## } MODULE
