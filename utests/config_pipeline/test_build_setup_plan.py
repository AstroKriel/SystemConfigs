## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

## local
from system_configs.config_pipeline import build_setup_plan
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import select_configs
from system_configs.config_pipeline import setup_plan
from system_configs.config_pipeline import system_profile
from system_configs.config_pipeline import system_state
from utests.config_pipeline import make_configs

##
## === FIXTURES
##

## `lua` is a plain package, since there is no config with that name.
CONKY_MANIFEST = """
name = "Conky"
dependencies = ["lua"]
[[install]]
when = { package_manager = "pacman" }
package = "conky"
[[link]]
source = "conky.conf"
target = "~/.config/conky/conky.conf"
mode = "link"
"""

TMUX_MANIFEST = """
name = "Tmux"
[[install]]
when = { package_manager = "brew" }
package = "tmux"
[[link]]
source = "tmux.conf"
target = "~/.config/tmux/tmux.conf"
mode = "link"
"""

## a package manager is a config too, set up by a script.
BREW_MANIFEST = """
name = "Homebrew"
[detect]
command = "brew"
[[install]]
when = { platform_tag = "macos" }
kind = "script"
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
[[link]]
source = "zshrc"
target = "~/.zshrc"
mode = "link"
"""

ZATHURA_MANIFEST = """
name = "Zathura"
[[install]]
when = { platform_tag = "macos" }
package = "zathura"
"""

QUX_MANIFEST = """
name = "Qux"
[[install]]
when = { package_manager = "nix" }
package = "qux"
"""


def _build_plan(
    *,
    test_case: unittest.TestCase,
    manifest_texts: dict[str, str],
    profile: system_profile.SystemProfile,
    platform_tags: tuple[str, ...] = (),
    present: tuple[str, ...] = (),
) -> setup_plan.SetupPlan:
    inventory = make_configs.make_inventory(
        test_case=test_case,
        manifest_texts=manifest_texts,
    )
    selected_configs = select_configs.select_configs(
        inventory=inventory,
        profile=profile,
    )
    return build_setup_plan.build_setup_plan(
        selected_configs=selected_configs,
        state=system_state.SystemState(
            platform_tags=platform_tags,
            package_managers=present,
        ),
        profile=profile,
    )


def _summarise_plan(
    *,
    plan: setup_plan.SetupPlan,
) -> list[str]:
    return [f"{_action.kind.value} {_action.subject}" for _action in plan.actions]


##
## === TEST SUITE
##


class TestBuildSetupPlan_Order(unittest.TestCase):

    def test_plain_package_is_installed_before_the_config_that_needs_it(
        self,
    ) -> None:
        plan = _build_plan(
            test_case=self,
            manifest_texts={"conky": CONKY_MANIFEST},
            profile=system_profile.SystemProfile(extras=("conky",)),
            present=("pacman",),
        )
        lua_action, conky_action, _ = plan.actions
        self.assertEqual(lua_action.package, "lua")
        self.assertEqual(conky_action.config_name, "conky")
        self.assertEqual(_summarise_plan(plan=plan), ["install lua", "install conky", "link conky"])

    def test_missing_package_manager_in_the_profile_is_installed_first(
        self,
    ) -> None:
        plan = _build_plan(
            test_case=self,
            manifest_texts={"tmux": TMUX_MANIFEST, "brew": BREW_MANIFEST},
            profile=system_profile.SystemProfile(
                tools=("tmux",),
                package_managers=("brew",),
            ),
            platform_tags=("macos",),
        )
        self.assertEqual(_summarise_plan(plan=plan), ["install brew", "install tmux", "link tmux"])

    def test_unchosen_alternative_is_unlinked_last(
        self,
    ) -> None:
        plan = _build_plan(
            test_case=self,
            manifest_texts={"shell-bash": BASH_MANIFEST, "shell-zsh": ZSH_MANIFEST},
            profile=system_profile.SystemProfile(shell=("shell-zsh",)),
            present=("pacman",),
        )
        self.assertEqual(
            _summarise_plan(plan=plan),
            ["install shell-zsh", "link shell-zsh", "unlink shell-bash"],
        )

    def test_same_inputs_give_the_same_plan(
        self,
    ) -> None:
        first_plan, second_plan = (
            _build_plan(
                test_case=self,
                manifest_texts={"conky": CONKY_MANIFEST},
                profile=system_profile.SystemProfile(extras=("conky",)),
                present=("pacman",),
            )
            for _ in range(2)
        )
        self.assertEqual(first_plan, second_plan)


class TestBuildSetupPlan_Problems(unittest.TestCase):

    def test_missing_package_manager_outside_the_profile_is_a_problem(
        self,
    ) -> None:
        with self.assertRaises(config_problems.ConfigProblemsError) as caught:
            _build_plan(
                test_case=self,
                manifest_texts={"tmux": TMUX_MANIFEST},
                profile=system_profile.SystemProfile(tools=("tmux",)),
                platform_tags=("macos",),
            )
        self.assertEqual(
            caught.exception.problems,
            ("`tmux` needs `brew`, which is not installed and not in the profile.",),
        )

    def test_every_problem_is_reported_at_once(
        self,
    ) -> None:
        with self.assertRaises(config_problems.ConfigProblemsError) as caught:
            _build_plan(
                test_case=self,
                manifest_texts={"zathura": ZATHURA_MANIFEST, "qux": QUX_MANIFEST},
                profile=system_profile.SystemProfile(extras=("zathura", "qux")),
                platform_tags=("linux",),
            )
        self.assertEqual(
            caught.exception.problems,
            (
                "`qux` needs `nix`, which is not installed and not in the profile.",
                "`zathura` is only available on `macos`.",
            ),
        )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
