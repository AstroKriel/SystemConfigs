## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from pathlib import Path

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import load_config_manifest

##
## === CONSTANTS
##

## folders under `configs/` that are searched; any other folder is ignored.
CATEGORIES: tuple[str, ...] = ("tools", "editors", "shell", "extras", "package_managers", "rules")

##
## === DISCOVER
##


def discover_configs(
    *,
    configs_root: Path,
    categories: tuple[str, ...] = CATEGORIES,
) -> config_inventory.ConfigInventory:
    """
    Build the inventory from every `configs/<category>/<config>/_manifest.toml`.

    Every config folder in a searched category must have a valid manifest and a name of its own;
    otherwise all the problems are raised together and there is no inventory. Pass fewer
    `categories` while some of them have no manifests yet.
    """
    config_dirs = _get_config_dirs(
        configs_root=configs_root,
        categories=categories,
    )
    problems = _find_repeated_names(config_dirs=config_dirs)
    configs: list[config_inventory.Config] = []
    for config_dir in config_dirs:
        try:
            manifest = load_config_manifest.load_config_manifest(config_dir=config_dir)
        except (FileNotFoundError, RuntimeError, ValueError) as error:
            problems.append(str(error))
        else:
            config = config_inventory.Config(
                config_name=config_dir.name,
                manifest=manifest,
            )
            configs.append(config)
    problems_were_found = len(problems) > 0
    if problems_were_found:
        raise config_problems.ConfigProblemsError(problems=tuple(problems))
    sorted_configs = sorted(
        configs,
        key=lambda _config: _config.config_name,
    )
    return config_inventory.ConfigInventory(configs=tuple(sorted_configs))


def _get_config_dirs(
    *,
    configs_root: Path,
    categories: tuple[str, ...],
) -> tuple[Path, ...]:
    """Return every config folder, in the order of `categories` and then by name."""
    config_dirs: list[Path] = []
    for category in categories:
        category_dir = configs_root / category
        category_exists = category_dir.is_dir()
        if category_exists:
            config_dirs.extend(sorted(_path for _path in category_dir.iterdir() if _path.is_dir()))
    return tuple(config_dirs)


def _find_repeated_names(
    *,
    config_dirs: tuple[Path, ...],
) -> list[str]:
    """Return a problem for each config name that is used by more than one folder."""
    dirs_by_name: dict[config_inventory.ConfigName, list[Path]] = {}
    for config_dir in config_dirs:
        dirs_by_name.setdefault(config_dir.name, []).append(config_dir)
    problems: list[str] = []
    for config_name, same_name_dirs in dirs_by_name.items():
        name_is_repeated = len(same_name_dirs) > 1
        if name_is_repeated:
            joined_dirs = ", ".join(str(_dir) for _dir in same_name_dirs)
            problems.append(f"config name is used more than once: `{config_name}`; found in {joined_dirs}.")
    return problems


## } MODULE
