## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from pathlib import Path

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_manifest

##
## === CONSTANTS
##

## files that describe a folder, so they never belong to a config.
IGNORED_FILENAMES: tuple[str, ...] = ("README.md",)

##
## === FIND
##


def find_unowned_files(
    *,
    configs_root: Path,
    inventory: config_inventory.ConfigInventory,
) -> tuple[str, ...]:
    """
    Return every file under `configs_root` that no manifest uses, relative to the repo.

    This catches a new file that was never added to a manifest, and so would never be linked.
    """
    owned_paths = tuple(Path(_path) for _config in inventory.configs for _path in _get_owned_paths(config=_config))
    unowned_files: list[str] = []
    for file_path in sorted(configs_root.rglob("*")):
        file_name = file_path.name
        file_is_ignored = (
            not file_path.is_file()
            or file_name.startswith(".")
            or file_name.endswith(config_manifest.MANIFEST_FILENAME)
            or file_name in IGNORED_FILENAMES
        )
        repo_path = file_path.relative_to(configs_root.parent)
        file_is_owned = any(repo_path.is_relative_to(_owned_path) for _owned_path in owned_paths)
        if not (file_is_ignored or file_is_owned):
            unowned_files.append(repo_path.as_posix())
    return tuple(unowned_files)


def _get_owned_paths(
    *,
    config: config_inventory.Config,
) -> tuple[str, ...]:
    """Return every file and folder that a manifest names, relative to the repo."""
    manifest = config.manifest
    paths = [_link.source_path for _link in manifest.links]
    for generated_file in manifest.generated_files:
        paths.extend((generated_file.source_path, generated_file.output_path))
    for setup_step in manifest.setup_steps:
        if setup_step.kind is config_manifest.SetupStepKind.INSTALL_EXTENSIONS:
            paths.append(setup_step.arguments["file"])
    return tuple(
        config_inventory.get_repo_path(
            config=config,
            path=_path,
        ) for _path in paths
    )


## } MODULE
