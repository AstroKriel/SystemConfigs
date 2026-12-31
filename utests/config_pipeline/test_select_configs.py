## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import select_configs
from system_configs.config_pipeline import system_profile
from utests.config_pipeline import make_configs

##
## === FIXTURES
##

TMUX_MANIFEST = """
name = "Tmux"
[[install]]
when = { package_manager = "pacman" }
package = "tmux"
"""

## `lua` is a plain package and `zathura` is a config.
CONKY_MANIFEST = """
name = "Conky"
dependencies = ["lua", "zathura"]
[[install]]
when = { package_manager = "pacman" }
package = "conky"
"""

ZATHURA_MANIFEST = """
name = "Zathura"
[[install]]
when = { package_manager = "pacman" }
package = "zathura"
"""

BASH_MANIFEST = """
name = "Bash"
alternatives = "shell"
[[install]]
when = { package_manager = "pacman" }
package = "bash"
"""

ZSH_MANIFEST = """
name = "Zsh"
alternatives = "shell"
[[install]]
when = { package_manager = "pacman" }
package = "zsh"
"""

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


class TestSelectConfigs_Membership(unittest.TestCase):

    def test_config_in_the_profile_is_selected(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "tmux": TMUX_MANIFEST,
                "zathura": ZATHURA_MANIFEST,
            },
        )
        selected_configs = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(tools=("tmux", )),
        )
        self.assertEqual(
            selected_configs.config_names,
            ("tmux", ),
        )

    def test_dependencies_add_configs_but_not_packages(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "conky": CONKY_MANIFEST,
                "zathura": ZATHURA_MANIFEST,
            },
        )
        selected_configs = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(extras=("conky", )),
        )
        self.assertEqual(
            selected_configs.config_names,
            ("conky", "zathura"),
        )

    def test_dependencies_stay_on_the_manifest(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "conky": CONKY_MANIFEST,
                "zathura": ZATHURA_MANIFEST,
            },
        )
        selected_configs = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(extras=("conky", )),
        )
        self.assertEqual(
            selected_configs["conky"].manifest.dependencies,
            ("lua", "zathura"),
        )

    def test_one_alternative_is_allowed(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "shell-bash": BASH_MANIFEST,
                "shell-zsh": ZSH_MANIFEST,
            },
        )
        selected_configs = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(shell="shell-zsh"),
        )
        self.assertEqual(
            selected_configs.config_names,
            ("shell-zsh", ),
        )


class TestSelectConfigs_Alternatives(unittest.TestCase):

    def test_unchosen_alternative_is_unlinked(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "shell-bash": BASH_MANIFEST,
                "shell-zsh": ZSH_MANIFEST,
            },
        )
        selected_configs = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(shell="shell-zsh"),
        )
        self.assertEqual(
            selected_configs.configs_to_unlink,
            ("shell-bash", ),
        )
        self.assertNotIn(
            "shell-bash",
            selected_configs.config_names,
        )

    def test_nothing_is_unlinked_without_alternatives(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={"tmux": TMUX_MANIFEST},
        )
        selected_configs = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(tools=("tmux", )),
        )
        self.assertEqual(
            selected_configs.configs_to_unlink,
            (),
        )


class TestSelectConfigs_Repeatable(unittest.TestCase):

    def test_same_inputs_give_the_same_selection(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "conky": CONKY_MANIFEST,
                "zathura": ZATHURA_MANIFEST,
            },
        )
        profile = system_profile.SystemProfile(extras=("conky", ))
        first_selection = select_configs.select_configs(
            inventory=inventory,
            profile=profile,
        )
        second_selection = select_configs.select_configs(
            inventory=inventory,
            profile=profile,
        )
        self.assertEqual(
            first_selection,
            second_selection,
        )

    def test_selecting_a_selection_changes_nothing(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "conky": CONKY_MANIFEST,
                "zathura": ZATHURA_MANIFEST,
            },
        )
        first_selection = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(extras=("conky", )),
        )
        selected_inventory = config_inventory.ConfigInventory(configs=first_selection.configs)
        second_selection = select_configs.select_configs(
            inventory=selected_inventory,
            profile=system_profile.SystemProfile(extras=first_selection.config_names),
        )
        self.assertEqual(
            first_selection.configs,
            second_selection.configs,
        )


class TestSelectConfigs_TodaysProfiles(unittest.TestCase):

    def test_extra_can_be_the_path_of_a_linked_file(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "system/hpc": PBS_MANIFEST,
                "workarounds/fix": PBS_MANIFEST,
            },
        )
        for extra, config_name in (
            ("hpc/pbs.sh", "system/hpc"),
            (
                "workarounds/fix/pbs.sh",
                "workarounds/fix",
            ),
        ):
            with self.subTest(extra=extra):
                selected_configs = select_configs.select_configs(
                    inventory=inventory,
                    profile=system_profile.SystemProfile(extras=(extra, )),
                )
                self.assertEqual(selected_configs.config_names, (config_name, ))


class TestSelectConfigs_Problems(unittest.TestCase):

    def test_unknown_name_is_a_problem(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={"tmux": TMUX_MANIFEST},
        )
        with self.assertRaises(config_problems.ConfigProblemsError) as caught:
            select_configs.select_configs(
                inventory=inventory,
                profile=system_profile.SystemProfile(tools=("nope", )),
            )
        self.assertEqual(
            caught.exception.problems,
            ("configs in the profile were not found: `nope`.", ),
        )

    def test_two_alternatives_are_a_problem(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "shell-bash": BASH_MANIFEST,
                "shell-zsh": ZSH_MANIFEST,
            },
        )
        with self.assertRaises(config_problems.ConfigProblemsError) as caught:
            select_configs.select_configs(
                inventory=inventory,
                profile=system_profile.SystemProfile(tools=("shell-bash", "shell-zsh")),
            )
        self.assertEqual(
            caught.exception.problems,
            ("only one of the `shell` alternatives can be used; got `shell-bash`, `shell-zsh`.", ),
        )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
