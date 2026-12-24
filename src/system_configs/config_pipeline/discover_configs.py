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

##
## === CONSTANTS
##

## the group set is explicit, never inferred from the tree (`FUL-1`).
CATEGORIES = ("tools", "editors", "shell", "extras", "package_managers", "rules")

##
## === DISCOVER
##


def discover_configs(
    *,
    configs_root: Path,
    categories: tuple[str, ...] = CATEGORIES,
) -> config_inventory.ConfigInventory:
    """
    Scan `configs/<category>/<config>/_manifest.toml` and build the inventory.

    Pure and deterministic (`FUL-3`): the same tree yields an identical result.
    Every manifest error and every duplicate key is gathered and reported
    together (`ov#4`); a single fault fails the whole build with no partial
    registry (`FUL-6`). An unknown `dependencies` target is not checked here; the
    registry only records (`FUL-5`).

    `categories` defaults to the full `CATEGORIES` set (`FUL-1`); passing a
    narrower tuple is a scan-scoping escape hatch for partial backfill, not
    part of `FUL-1` itself, since discovery still fails the whole build on
    any config directory that lacks a manifest within a scanned group.
    """
    discovered = _scan_config_dirs(
        configs_root=configs_root,
        categories=categories,
    )
    collected_errors: list[config_problems.ConfigPipelineError] = []
    collected_errors.extend(
        _find_duplicate_key_errors(
            discovered=discovered,
        )
    )
    parsed: dict[config_inventory.ConfigName, config_manifest.ConfigManifest] = {}
    for key, config_dir in discovered:
        try:
            manifest = config_manifest.load_config_manifest(
                config_dir=config_dir,
            )
        except config_problems.ConfigManifestError as error:
            collected_errors.append(error)
            continue
        ## a duplicate key is already reported above; keep the first parse so a
        ## later collision does not overwrite it before the aggregate is raised.
        parsed.setdefault(key, manifest)
    if collected_errors:
        raise config_problems.AggregatedConfigError(
            errors=tuple(collected_errors),
        )
    entries = tuple(
        sorted(
            parsed.items(),
            key=lambda item: item[0],
        )
    )
    return config_inventory.ConfigInventory(
        entries=entries,
    )


##
## === SCAN
##


def _scan_config_dirs(
    *,
    configs_root: Path,
    categories: tuple[str, ...],
) -> tuple[tuple[config_inventory.ConfigName, Path], ...]:
    """
    Return `(config_name, config_dir)` for every config under a known group.

    Groups are visited in `categories` order and configs in sorted order, so the
    scan is deterministic; config directories outside the given group set
    are never seen (`FUL-1`).
    """
    discovered: list[tuple[config_inventory.ConfigName, Path]] = []
    for category in categories:
        category_dir = configs_root / category
        if not category_dir.is_dir():
            continue
        for config_dir in sorted(category_dir.iterdir()):
            if config_dir.is_dir():
                discovered.append((config_dir.name, config_dir))
    return tuple(discovered)


def _find_duplicate_key_errors(
    *,
    discovered: tuple[tuple[config_inventory.ConfigName, Path], ...],
) -> tuple[config_problems.ConfigNameError, ...]:
    """Report each `config_name` that appears under more than one path (`FUL-2`)."""
    paths_by_key: dict[config_inventory.ConfigName, list[Path]] = {}
    for key, config_dir in discovered:
        paths_by_key.setdefault(key, []).append(config_dir)
    return tuple(
        config_problems.ConfigNameError(
            config_name=key,
            paths=tuple(paths),
        )
        for key, paths in paths_by_key.items()
        if len(paths) > 1
    )


## } MODULE
