## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import tempfile
import unittest

from pathlib import Path

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import load_config_manifest

##
## === MAKE TEST CONFIGS
##


def make_temporary_dir(
    *,
    test_case: unittest.TestCase,
) -> Path:
    """Create a folder that is deleted when the test ends."""
    temporary_dir = tempfile.TemporaryDirectory()
    test_case.addCleanup(temporary_dir.cleanup)
    return Path(temporary_dir.name)


def make_inventory(
    *,
    test_case: unittest.TestCase,
    manifest_texts: dict[str, str],
) -> config_inventory.ConfigInventory:
    """Build an inventory from the text of each manifest, by config name."""
    configs_dir = make_temporary_dir(test_case=test_case)
    configs: list[config_inventory.Config] = []
    for config_name, manifest_text in sorted(manifest_texts.items()):
        config_dir = configs_dir / config_name
        config_dir.mkdir(parents=True)
        manifest_path = config_dir / config_manifest.MANIFEST_FILENAME
        manifest_path.write_text(manifest_text)
        manifest = load_config_manifest.load_config_manifest(manifest_path=manifest_path)
        config = config_inventory.Config(
            config_name=config_name,
            config_dir=f"configs/{config_name}",
            manifest=manifest,
        )
        configs.append(config)
    return config_inventory.ConfigInventory(configs=tuple(configs))


## } MODULE
