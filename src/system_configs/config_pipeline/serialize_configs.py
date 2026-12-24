## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import json
from typing import cast

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_manifest

##
## === DUMP
##


def dump_inventory(
    *,
    inventory: config_inventory.ConfigInventory,
) -> str:
    """Serialise the full registry to canonical JSON, keys sorted (`FUL-7`, `ov#18`)."""
    return _dump_entries(
        entries=inventory.entries,
    )


def dump_selected_configs(
    *,
    inventory: config_inventory.SelectedConfigs,
) -> str:
    """
    Serialise the filtered registry to canonical JSON, keys sorted (`FIL-6`).

    Carries a `_configs_to_unlink` array of the derived teardown config keys
    alongside the config entries (`FIL-4`); underscore-prefixed so it never
    collides with a config key (`_manifest.toml` reserves that prefix).
    """
    return _dump_entries(
        entries=inventory.entries,
        configs_to_unlink=inventory.configs_to_unlink,
    )


def _dump_entries(
    *,
    entries: tuple[tuple[config_inventory.ConfigName, config_manifest.ConfigManifest], ...],
    configs_to_unlink: tuple[config_inventory.ConfigName, ...] = (),
) -> str:
    """
    Render `config_name -> ConfigManifest` entries as full-fidelity JSON.

    `sort_keys` makes the output canonical and diffable; a trailing newline
    keeps the tracked lock file POSIX-clean. Serialisation is full fidelity so
    it round-trips (`FUL-7`): every `ConfigManifest` field is emitted. `configs_to_unlink`
    is omitted entirely when empty, so `inventory` output (which
    never carries configs_to_unlink) is unaffected.
    """
    document: dict[str, object] = {key: _manifest_to_jsonable(manifest=manifest) for key, manifest in entries}
    if configs_to_unlink:
        document["_configs_to_unlink"] = list(configs_to_unlink)
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def _manifest_to_jsonable(
    *,
    manifest: config_manifest.ConfigManifest,
) -> dict[str, object]:
    return {
        "name": manifest.name,
        "detect": _detect_to_jsonable(detect=manifest.detect),
        "installs": [_install_to_jsonable(install=install) for install in manifest.installs],
        "links": [_link_to_jsonable(link=link) for link in manifest.links],
        "alternatives": manifest.alternatives,
        "dependencies": list(manifest.dependencies),
    }


def _detect_to_jsonable(
    *,
    detect: config_manifest.Detect | None,
) -> dict[str, object] | None:
    if detect is None:
        return None
    return {
        "command": detect.command,
        "macos_app": detect.macos_app,
        "file": detect.file,
    }


def _install_to_jsonable(
    *,
    install: config_manifest.InstallOption,
) -> dict[str, object]:
    return {
        "when": _when_to_jsonable(when=install.when),
        "kind": install.kind,
        "package": install.package,
    }


def _link_to_jsonable(
    *,
    link: config_manifest.ConfigLink,
) -> dict[str, object]:
    return {
        "when": _when_to_jsonable(when=link.when),
        "source": link.source,
        "target": link.target,
        "mode": link.mode,
    }


def _when_to_jsonable(
    *,
    when: config_manifest.When | None,
) -> dict[str, object] | None:
    if when is None:
        return None
    return {
        "platform_tag": when.platform_tag,
        "package_manager": when.package_manager,
    }


##
## === LOAD
##


def load_inventory(
    *,
    text: str,
) -> config_inventory.ConfigInventory:
    """Reconstruct a full registry from its JSON serialisation (`FUL-7`)."""
    return config_inventory.ConfigInventory(
        entries=_load_entries(text=text),
    )


def load_selected_configs(
    *,
    text: str,
) -> config_inventory.SelectedConfigs:
    """Reconstruct a filtered inventory, `_configs_to_unlink` included, from its JSON serialisation."""
    document = cast(dict[str, object], json.loads(text))
    return config_inventory.SelectedConfigs(
        entries=_entries_from_document(document=document),
        configs_to_unlink=tuple(sorted(cast("list[str]", document.get("_configs_to_unlink", [])))),
    )


def _load_entries(
    *,
    text: str,
) -> tuple[tuple[config_inventory.ConfigName, config_manifest.ConfigManifest], ...]:
    return _entries_from_document(document=cast(dict[str, object], json.loads(text)))


def _entries_from_document(
    *,
    document: dict[str, object],
) -> tuple[tuple[config_inventory.ConfigName, config_manifest.ConfigManifest], ...]:
    return tuple(
        sorted(
            (
                (key, _manifest_from_jsonable(raw_manifest=cast(dict[str, object], raw_manifest)))
                for key, raw_manifest in document.items()
                if key != "_configs_to_unlink"
            ),
            key=lambda item: item[0],
        )
    )


def _manifest_from_jsonable(
    *,
    raw_manifest: dict[str, object],
) -> config_manifest.ConfigManifest:
    return config_manifest.ConfigManifest(
        name=cast(str, raw_manifest["name"]),
        detect=_detect_from_jsonable(raw_detect=cast("dict[str, object] | None", raw_manifest["detect"])),
        installs=tuple(
            _install_from_jsonable(raw_install=cast(dict[str, object], raw_install))
            for raw_install in cast(list[object], raw_manifest["installs"])
        ),
        links=tuple(
            _link_from_jsonable(raw_link=cast(dict[str, object], raw_link))
            for raw_link in cast(list[object], raw_manifest["links"])
        ),
        alternatives=cast("str | None", raw_manifest["alternatives"]),
        dependencies=tuple(cast(list[str], raw_manifest["dependencies"])),
    )


def _detect_from_jsonable(
    *,
    raw_detect: dict[str, object] | None,
) -> config_manifest.Detect | None:
    if raw_detect is None:
        return None
    return config_manifest.Detect(
        command=cast("str | None", raw_detect["command"]),
        macos_app=cast("str | None", raw_detect["macos_app"]),
        file=cast("str | None", raw_detect["file"]),
    )


def _install_from_jsonable(
    *,
    raw_install: dict[str, object],
) -> config_manifest.InstallOption:
    return config_manifest.InstallOption(
        when=_when_from_jsonable(raw_when=cast("dict[str, object] | None", raw_install["when"])),
        kind=cast("str | None", raw_install["kind"]),
        package=cast("str | None", raw_install["package"]),
    )


def _link_from_jsonable(
    *,
    raw_link: dict[str, object],
) -> config_manifest.ConfigLink:
    return config_manifest.ConfigLink(
        when=_when_from_jsonable(raw_when=cast("dict[str, object] | None", raw_link["when"])),
        source=cast(str, raw_link["source"]),
        target=cast(str, raw_link["target"]),
        mode=cast(str, raw_link["mode"]),
    )


def _when_from_jsonable(
    *,
    raw_when: dict[str, object] | None,
) -> config_manifest.When | None:
    if raw_when is None:
        return None
    return config_manifest.When(
        platform_tag=cast("str | None", raw_when["platform_tag"]),
        package_manager=cast("str | None", raw_when["package_manager"]),
    )


## } MODULE
