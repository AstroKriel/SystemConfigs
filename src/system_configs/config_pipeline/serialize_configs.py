## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses
import json

from enum import Enum
from typing import cast

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import validate_fields

##
## === CONSTANTS
##

## starts with an underscore so that it can't clash with the name of a config.
UNLINK_KEY: str = "_configs_to_unlink"

##
## === DUMP
##


def dump_inventory(
    *,
    inventory: config_inventory.ConfigInventory,
) -> str:
    """Return the inventory as JSON with sorted keys, so that two dumps can be compared line by line."""
    return _dump_document(document=_configs_to_document(configs=inventory.configs))


def dump_selected_configs(
    *,
    selected_configs: config_inventory.SelectedConfigs,
) -> str:
    """Return the selected configs as JSON with sorted keys; includes the ones to unlink, if there are any."""
    document = _configs_to_document(configs=selected_configs.configs)
    configs_are_unlinked = len(selected_configs.configs_to_unlink) > 0
    if configs_are_unlinked:
        document[UNLINK_KEY] = list(selected_configs.configs_to_unlink)
    return _dump_document(document=document)


def _dump_document(
    *,
    document: dict[str, object],
) -> str:
    text = json.dumps(
        document,
        indent=2,
        sort_keys=True,
    )
    return text + "\n"


def _configs_to_document(
    *,
    configs: tuple[config_inventory.Config, ...],
) -> dict[str, object]:
    return {
        _config.config_name: {
            "config_dir": _config.config_dir,
            **_manifest_to_table(manifest=_config.manifest),
        }
        for _config in configs
    }


def _manifest_to_table(
    *,
    manifest: config_manifest.ConfigManifest,
) -> dict[str, object]:
    return {
        "name":
        manifest.name,
        "detect":
        _detect_to_table(detect=manifest.detect),
        "install_options":
        [_install_option_to_table(install_option=_option) for _option in manifest.install_options],
        "links": [_link_to_table(link=_link) for _link in manifest.links],
        "alternatives":
        manifest.alternatives,
        "dependencies":
        list(manifest.dependencies),
        "generated_files": [dataclasses.asdict(_file) for _file in manifest.generated_files],
        "setup_steps": [_setup_step_to_table(setup_step=_step) for _step in manifest.setup_steps],
        "fix":
        _fix_to_table(fix=manifest.fix),
    }


def _setup_step_to_table(
    *,
    setup_step: config_manifest.SetupStep,
) -> dict[str, object]:
    return {
        "when": _when_to_table(when=setup_step.when),
        "kind": _enum_member_to_text(member=setup_step.kind),
        "arguments": dict(setup_step.arguments),
    }


def _fix_to_table(
    *,
    fix: config_manifest.Fix | None,
) -> dict[str, object] | None:
    if fix is None:
        return None
    return dataclasses.asdict(fix)


def _detect_to_table(
    *,
    detect: config_manifest.Detect | None,
) -> dict[str, object] | None:
    if detect is None:
        return None
    return {
        "commands": list(detect.commands),
        "macos_app": detect.macos_app,
        "file": detect.file,
    }


def _install_option_to_table(
    *,
    install_option: config_manifest.InstallOption,
) -> dict[str, object]:
    return {
        "when": _when_to_table(when=install_option.when),
        "kind": _enum_member_to_text(member=install_option.kind),
        "package": install_option.package,
    }


def _link_to_table(
    *,
    link: config_manifest.ConfigLink,
) -> dict[str, object]:
    return {
        "when": _when_to_table(when=link.when),
        "source_path": link.source_path,
        "target_path": link.target_path,
        "mode": _enum_member_to_text(member=link.mode),
        "requires_sudo": link.requires_sudo,
    }


def _when_to_table(
    *,
    when: config_manifest.When | None,
) -> dict[str, object] | None:
    if when is None:
        return None
    return {
        "platform_tag": when.platform_tag,
        "package_manager": when.package_manager,
    }


def _enum_member_to_text(
    *,
    member: Enum | None,
) -> str | None:
    if member is None:
        return None
    return str(member.value)


##
## === LOAD
##


def load_inventory(
    *,
    text: str,
) -> config_inventory.ConfigInventory:
    """Rebuild an inventory from the output of `dump_inventory`."""
    document = _load_document(text=text)
    return config_inventory.ConfigInventory(configs=_configs_from_document(document=document))


def load_selected_configs(
    *,
    text: str,
) -> config_inventory.SelectedConfigs:
    """Rebuild selected configs from the output of `dump_selected_configs`."""
    document = _load_document(text=text)
    configs_to_unlink = validate_fields.as_texts(
        document.pop(UNLINK_KEY, []),
        param_name=UNLINK_KEY,
    )
    return config_inventory.SelectedConfigs(
        configs=_configs_from_document(document=document),
        configs_to_unlink=tuple(sorted(configs_to_unlink)),
    )


def _load_document(
    *,
    text: str,
) -> dict[str, object]:
    return validate_fields.as_table(
        cast(object, json.loads(text)),
        param_name="document",
    )


def _configs_from_document(
    *,
    document: dict[str, object],
) -> tuple[config_inventory.Config, ...]:
    configs: list[config_inventory.Config] = []
    for config_name, raw_manifest in sorted(document.items()):
        manifest_table = validate_fields.as_table(
            raw_manifest,
            param_name=config_name,
        )
        config = config_inventory.Config(
            config_name=config_name,
            config_dir=cast(str, manifest_table["config_dir"]),
            manifest=_manifest_from_table(table=manifest_table),
        )
        configs.append(config)
    return tuple(configs)


def _manifest_from_table(
    *,
    table: dict[str, object],
) -> config_manifest.ConfigManifest:
    install_option_tables = validate_fields.as_tables(
        table["install_options"],
        param_name="install_options",
    )
    link_tables = validate_fields.as_tables(
        table["links"],
        param_name="links",
    )
    generated_file_tables = validate_fields.as_tables(
        table["generated_files"],
        param_name="generated_files",
    )
    setup_step_tables = validate_fields.as_tables(
        table["setup_steps"],
        param_name="setup_steps",
    )
    return config_manifest.ConfigManifest(
        name=cast(str, table["name"]),
        detect=_detect_from_table(
            table=cast(
                "dict[str, object] | None",
                table["detect"],
            ),
        ),
        install_options=tuple(_install_option_from_table(table=_table) for _table in install_option_tables),
        links=tuple(_link_from_table(table=_table) for _table in link_tables),
        alternatives=cast("str | None", table["alternatives"]),
        dependencies=tuple(
            cast(
                list[str],
                table["dependencies"],
            ),
        ),
        generated_files=tuple(
            config_manifest.GeneratedFile(
                **cast(
                    dict[str, str],
                    _table,
                ),
            ) for _table in generated_file_tables
        ),
        setup_steps=tuple(_setup_step_from_table(table=_table) for _table in setup_step_tables),
        fix=_fix_from_table(
            table=cast(
                "dict[str, str] | None",
                table["fix"],
            ),
        ),
    )


def _setup_step_from_table(
    *,
    table: dict[str, object],
) -> config_manifest.SetupStep:
    return config_manifest.SetupStep(
        kind=config_manifest.SetupStepKind(table["kind"]),
        arguments=cast(dict[str, str], table["arguments"]),
        when=_when_from_table(
            table=cast(
                "dict[str, str | None] | None",
                table["when"],
            ),
        ),
    )


def _fix_from_table(
    *,
    table: dict[str, str] | None,
) -> config_manifest.Fix | None:
    if table is None:
        return None
    return config_manifest.Fix(**table)


def _detect_from_table(
    *,
    table: dict[str, object] | None,
) -> config_manifest.Detect | None:
    if table is None:
        return None
    return config_manifest.Detect(
        commands=tuple(
            cast(
                list[str],
                table["commands"],
            ),
        ),
        macos_app=cast("str | None", table["macos_app"]),
        file=cast("str | None", table["file"]),
    )


def _install_option_from_table(
    *,
    table: dict[str, object],
) -> config_manifest.InstallOption:
    raw_kind = table["kind"]
    if raw_kind is None:
        kind = None
    else:
        kind = config_manifest.InstallKind(raw_kind)
    return config_manifest.InstallOption(
        when=_when_from_table(
            table=cast(
                "dict[str, str | None] | None",
                table["when"],
            ),
        ),
        kind=kind,
        package=cast("str | None", table["package"]),
    )


def _link_from_table(
    *,
    table: dict[str, object],
) -> config_manifest.ConfigLink:
    return config_manifest.ConfigLink(
        source_path=cast(str, table["source_path"]),
        target_path=cast(str, table["target_path"]),
        mode=config_manifest.LinkMode(table["mode"]),
        requires_sudo=cast(bool, table["requires_sudo"]),
        when=_when_from_table(
            table=cast(
                "dict[str, str | None] | None",
                table["when"],
            ),
        ),
    )


def _when_from_table(
    *,
    table: dict[str, str | None] | None,
) -> config_manifest.When | None:
    if table is None:
        return None
    return config_manifest.When(
        platform_tag=table["platform_tag"],
        package_manager=table["package_manager"],
    )


## } MODULE
