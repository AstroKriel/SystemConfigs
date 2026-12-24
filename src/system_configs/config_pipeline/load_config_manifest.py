## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses

from pathlib import Path

## local
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import load_toml_file
from system_configs.config_pipeline import validate_fields

##
## === CONSTANTS
##

MANIFEST_KEYS: tuple[str, ...] = (
    "name",
    "alternatives",
    "dependencies",
    "detect",
    "install",
    "generate",
    "link",
    "setup_step",
    "fix",
)
WHEN_KEYS: tuple[str, ...] = ("platform_tag", "package_manager")
DETECT_KEYS: tuple[str, ...] = ("command", "macos_app", "file")
INSTALL_KEYS: tuple[str, ...] = ("when", "kind", "package")
GENERATE_KEYS: tuple[str, ...] = ("kind", "source", "output")
LINK_KEYS: tuple[str, ...] = ("when", "source", "target", "mode", "requires_sudo")
SETUP_STEP_KEYS: tuple[str, ...] = ("when", "kind", "arguments")
FIX_KEYS: tuple[str, ...] = ("problem", "delete_when")

##
## === LOAD
##


def load_config_manifest(
    *,
    manifest_path: Path,
) -> config_manifest.ConfigManifest:
    """
    Load and check a manifest, and replace each `link-each-file` with one link per file.

    Every failure raises a `FileNotFoundError`, `RuntimeError` or `ValueError` that names the file.
    """
    raw_manifest = load_toml_file.load_toml_file(file_path=manifest_path)
    try:
        manifest = _create_manifest(raw_manifest=raw_manifest)
        links = _expand_links(
            links=manifest.links,
            generated_paths=tuple(_file.output_path for _file in manifest.generated_files),
            config_dir=manifest_path.parent,
        )
    except (TypeError, ValueError) as error:
        raise ValueError(f"manifest error: {manifest_path}: {error}") from error
    return dataclasses.replace(
        manifest,
        links=links,
    )


def _expand_links(
    *,
    links: tuple[config_manifest.ConfigLink, ...],
    generated_paths: tuple[str, ...],
    config_dir: Path,
) -> tuple[config_manifest.ConfigLink, ...]:
    """
    Replace each `link-each-file` with a link for every file in its source folder, at any depth.

    A generated file is left out, so that the links are the same before and after it is made; it
    needs a link of its own.
    """
    expanded_links: list[config_manifest.ConfigLink] = []
    for link in links:
        if link.mode is config_manifest.LinkMode.LINK_EACH_FILE:
            source_dir = config_dir / link.source_path
            for file_path in sorted(source_dir.rglob("*")):
                file_is_generated = file_path.relative_to(config_dir).as_posix() in generated_paths
                file_is_skipped = file_is_generated or _check_file_is_skipped(file_name=file_path.name)
                file_is_linked = file_path.is_file() and not file_is_skipped
                if file_is_linked:
                    expanded_link = dataclasses.replace(
                        link,
                        source_path=file_path.relative_to(config_dir).as_posix(),
                        target_path=f"{link.target_path}/{file_path.relative_to(source_dir).as_posix()}",
                        mode=config_manifest.LinkMode.LINK,
                    )
                    expanded_links.append(expanded_link)
        else:
            expanded_links.append(link)
    return tuple(expanded_links)


def _check_file_is_skipped(
    *,
    file_name: str,
) -> bool:
    """`True` iff a file is a manifest or is hidden, such as `.DS_Store`."""
    return file_name.startswith(".") or file_name.endswith(config_manifest.MANIFEST_FILENAME)


##
## === CREATE FROM RAW TABLES
## the types check their own values; these only pick the values out of the TOML.
##


def _create_manifest(
    *,
    raw_manifest: dict[str, object],
) -> config_manifest.ConfigManifest:
    validate_fields.ensure_known_keys(
        raw_manifest,
        known_keys=MANIFEST_KEYS,
        param_name="manifest",
    )
    raw_install_options = validate_fields.as_tables(
        raw_manifest.get("install", []),
        param_name="install",
    )
    raw_links = validate_fields.as_tables(
        raw_manifest.get("link", []),
        param_name="link",
    )
    raw_generated_files = validate_fields.as_tables(
        raw_manifest.get("generate", []),
        param_name="generate",
    )
    raw_setup_steps = validate_fields.as_tables(
        raw_manifest.get("setup_step", []),
        param_name="setup_step",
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
        generated_files=tuple(
            _create_generated_file(raw_generated_file=_raw_file) for _raw_file in raw_generated_files
        ),
        setup_steps=tuple(_create_setup_step(raw_setup_step=_raw_setup_step) for _raw_setup_step in raw_setup_steps),
        fix=_create_fix(raw_fix=raw_manifest.get("fix")),
    )


def _create_install_option(
    *,
    raw_install_option: dict[str, object],
) -> config_manifest.InstallOption:
    validate_fields.ensure_known_keys(
        raw_install_option,
        known_keys=INSTALL_KEYS,
        param_name="install",
    )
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
    validate_fields.ensure_known_keys(
        raw_link,
        known_keys=LINK_KEYS,
        param_name="link",
    )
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
        requires_sudo=validate_fields.as_bool(
            raw_link.get("requires_sudo", False),
            param_name="link.requires_sudo",
        ),
    )


def _create_generated_file(
    *,
    raw_generated_file: dict[str, object],
) -> config_manifest.GeneratedFile:
    validate_fields.ensure_known_keys(
        raw_generated_file,
        known_keys=GENERATE_KEYS,
        param_name="generate",
    )
    return config_manifest.GeneratedFile(
        source_path=validate_fields.as_text(
            raw_generated_file.get("source"),
            param_name="generate.source",
        ),
        output_path=validate_fields.as_text(
            raw_generated_file.get("output"),
            param_name="generate.output",
        ),
        kind=validate_fields.as_enum_member(
            raw_generated_file.get("kind", config_manifest.GenerateKind.MERGE_JSONC.value),
            enum_type=config_manifest.GenerateKind,
            param_name="generate.kind",
        ),
    )


def _create_setup_step(
    *,
    raw_setup_step: dict[str, object],
) -> config_manifest.SetupStep:
    validate_fields.ensure_known_keys(
        raw_setup_step,
        known_keys=SETUP_STEP_KEYS,
        param_name="setup_step",
    )
    raw_arguments = validate_fields.as_table(
        raw_setup_step.get("arguments", {}),
        param_name="setup_step.arguments",
    )
    return config_manifest.SetupStep(
        kind=validate_fields.as_enum_member(
            raw_setup_step.get("kind"),
            enum_type=config_manifest.SetupStepKind,
            param_name="setup_step.kind",
        ),
        arguments={
            _argument_name: validate_fields.as_text(
                _raw_argument,
                param_name=f"setup_step.arguments.{_argument_name}",
            )
            for _argument_name, _raw_argument in raw_arguments.items()
        },
        when=_create_when(raw_when=raw_setup_step.get("when")),
    )


def _create_fix(
    *,
    raw_fix: object,
) -> config_manifest.Fix | None:
    if raw_fix is None:
        return None
    fix_table = validate_fields.as_table(
        raw_fix,
        param_name="fix",
    )
    validate_fields.ensure_known_keys(
        fix_table,
        known_keys=FIX_KEYS,
        param_name="fix",
    )
    return config_manifest.Fix(
        problem=validate_fields.as_text(
            fix_table.get("problem"),
            param_name="fix.problem",
        ),
        delete_when=validate_fields.as_text(
            fix_table.get("delete_when"),
            param_name="fix.delete_when",
        ),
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
    validate_fields.ensure_known_keys(
        when_table,
        known_keys=WHEN_KEYS,
        param_name="when",
    )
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
    validate_fields.ensure_known_keys(
        detect_table,
        known_keys=DETECT_KEYS,
        param_name="detect",
    )
    raw_command = detect_table.get("command", [])
    if isinstance(raw_command, str):
        commands = (raw_command,)
    else:
        commands = validate_fields.as_texts(
            raw_command,
            param_name="detect.command",
        )
    return config_manifest.Detect(
        commands=commands,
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
