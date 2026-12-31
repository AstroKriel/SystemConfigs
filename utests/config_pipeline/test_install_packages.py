## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import install_packages
from system_configs.config_pipeline import package_managers
from utests.config_pipeline import make_configs

##
## === TEST SUITE
##


class TestInstallPackages_Blocked(unittest.TestCase):

    def test_failure_blocks_everything_that_depends_on_it(
        self,
    ) -> None:
        dependencies_by_name = {
            "bar": '["lua"]',
            "baz": '["bar"]',
            "foo": "[]",
        }
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                _config_name:
                f'name = "x"\ndependencies = {_dependencies}\n[[install]]\nkind = "config-only"\n'
                for _config_name, _dependencies in dependencies_by_name.items()
            },
        )
        blocked_configs = install_packages.find_blocked_configs(
            failed_names=("lua", ),
            selected_configs=config_inventory.SelectedConfigs(configs=inventory.configs),
        )
        self.assertEqual(blocked_configs, ("bar", "baz"))


class TestInstallPackages_Commands(unittest.TestCase):

    def test_every_package_manager_can_install_and_has_help(
        self,
    ) -> None:
        known_names = set(package_managers.CMD_BY_PACKAGE_MANAGER)
        self.assertEqual(set(package_managers.INSTALL_CMD_BY_PACKAGE_MANAGER), known_names)
        self.assertEqual(set(package_managers.SETUP_HELP_BY_PACKAGE_MANAGER), known_names)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
