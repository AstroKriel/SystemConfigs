## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

## local
from system_configs.config_pipeline import discover_configs
from system_configs.config_pipeline import find_unowned_files
from utests.config_pipeline import make_configs

##
## === FIXTURES
##

PBS_MANIFEST = """
name = "PBS"
[[install]]
kind = "config-only"
[[link]]
source = "pbs.sh"
target = "~/.shell_hpc"
mode = "link"
"""

##
## === TEST SUITE
##


class TestFindUnownedFiles_LooseFiles(unittest.TestCase):

    def test_only_the_forgotten_file_is_found(
        self,
    ) -> None:
        configs_root = make_configs.make_temporary_dir(test_case=self) / "configs"
        configs_root.mkdir()
        (configs_root / "pbs_manifest.toml").write_text(PBS_MANIFEST)
        for file_name in ("pbs.sh", "slurm.sh", "README.md", ".DS_Store"):
            (configs_root / file_name).touch()
        unowned_files = find_unowned_files.find_unowned_files(
            configs_root=configs_root,
            inventory=discover_configs.discover_configs(configs_root=configs_root),
        )
        self.assertEqual(unowned_files, ("configs/slurm.sh", ))


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
