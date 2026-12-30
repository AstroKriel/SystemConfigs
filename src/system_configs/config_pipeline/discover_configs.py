## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from pathlib import Path

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import load_config_manifest

##
## === DISCOVER
##


def discover_configs(
    *,
    configs_root: Path,
) -> config_inventory.ConfigInventory:
    """
    Build the inventory from every manifest under `configs_root`, at any depth.

    Every manifest must be valid, have a name of its own, and only name sources that exist;
    otherwise all the problems are raised together and there is no inventory.
    """
    manifest_paths = tuple(sorted(configs_root.rglob(f"*{config_manifest.MANIFEST_FILENAME}")))
    problems = _find_repeated_names(manifest_paths=manifest_paths)
    configs: list[config_inventory.Config] = []
    for manifest_path in manifest_paths:
        try:
            manifest = load_config_manifest.load_config_manifest(manifest_path=manifest_path)
        except (FileNotFoundError, RuntimeError, ValueError) as error:
            problems.append(str(error))
        else:
            config = config_inventory.Config(
                config_name=_get_config_name(manifest_path=manifest_path),
                config_dir=manifest_path.parent.relative_to(configs_root.parent).as_posix(),
                manifest=manifest,
            )
            configs.append(config)
            problems.extend(
                _find_missing_sources(
                    config=config,
                    repo_dir=configs_root.parent,
                ),
            )
    problems_were_found = len(problems) > 0
    if problems_were_found:
        raise config_problems.ConfigProblemsError(problems=tuple(problems))
    sorted_configs = sorted(
        configs,
        key=lambda _config: _config.config_name,
    )
    return config_inventory.ConfigInventory(configs=tuple(sorted_configs))


def _get_config_name(
    *,
    manifest_path: Path,
) -> config_inventory.ConfigName:
    """Return what comes before `_manifest.toml`, or the name of the folder when nothing does."""
    name_prefix = manifest_path.name.removesuffix(config_manifest.MANIFEST_FILENAME)
    if name_prefix == "":
        return manifest_path.parent.name
    else:
        return name_prefix


##
## === PROBLEMS
##


def _find_repeated_names(
    *,
    manifest_paths: tuple[Path, ...],
) -> list[str]:
    """Return a problem for each config name that is used by more than one manifest."""
    paths_by_name: dict[config_inventory.ConfigName, list[Path]] = {}
    for manifest_path in manifest_paths:
        paths_by_name.setdefault(_get_config_name(manifest_path=manifest_path), []).append(manifest_path)
    problems: list[str] = []
    for config_name, same_name_paths in paths_by_name.items():
        name_is_repeated = len(same_name_paths) > 1
        if name_is_repeated:
            joined_paths = ", ".join(str(_path) for _path in same_name_paths)
            problems.append(f"config name is used more than once: `{config_name}`; found in {joined_paths}.")
    return problems


def _find_missing_sources(
    *,
    config: config_inventory.Config,
    repo_dir: Path,
) -> list[str]:
    """Return a problem for each source that does not exist; a generated file may not have been made yet."""
    manifest = config.manifest
    output_paths = {_file.output_path for _file in manifest.generated_files}
    source_paths = [_link.source_path for _link in manifest.links if _link.source_path not in output_paths]
    source_paths.extend(_file.source_path for _file in manifest.generated_files)
    problems: list[str] = []
    for source_path in source_paths:
        repo_path = config_inventory.get_repo_path(
            config=config,
            path=source_path,
        )
        source_exists = (repo_dir / repo_path).exists()
        if not source_exists:
            problems.append(f"`{config.config_name}` names a source that does not exist: {repo_path}.")
    return problems


## } MODULE
