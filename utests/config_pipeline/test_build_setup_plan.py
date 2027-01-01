## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

## local
from system_configs.config_pipeline import (
    build_setup_plan,
    config_problems,
    select_configs,
    setup_plan,
    system_profile,
    system_state,
)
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

## the login shell is not really a part of Zed, but one config can then show every kind of action.
ZED_MANIFEST = """
name = "Zed"
[[install]]
when = { package_manager = "pacman" }
package = "zed"
[[generate]]
source = "settings"
output = "settings.json"
[[link]]
source = "settings.json"
target = "~/.config/zed/settings.json"
mode = "link"
[[setup_step]]
kind = "set-login-shell"
arguments = { shell = "zsh" }
"""


def _build_plan(
    *,
    test_case: unittest.TestCase,
    manifest_texts: dict[str, str],
    profile: system_profile.SystemProfile,
    platform_tags: tuple[str, ...] = (),
    present: tuple[str, ...] = (),
    installed: tuple[str, ...] = (),
    installed_packages: tuple[str, ...] = (),
    links_only: bool = False,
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
            installed_configs=installed,
            installed_packages=installed_packages,
        ),
        profile=profile,
        links_only=links_only,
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
            profile=system_profile.SystemProfile(extras=("conky", )),
            present=("pacman", ),
        )
        lua_action, conky_action, _ = plan.actions
        self.assertEqual(
            lua_action.install,
            setup_plan.PlannedInstall(
                package_manager="pacman",
                package="lua",
            ),
        )
        self.assertEqual(conky_action.config_name, "conky")
        self.assertEqual(_summarise_plan(plan=plan), ["install lua", "install conky", "link conky"])

    def test_unchosen_alternative_is_unlinked_last(
        self,
    ) -> None:
        plan = _build_plan(
            test_case=self,
            manifest_texts={
                "shell-bash": BASH_MANIFEST,
                "shell-zsh": ZSH_MANIFEST,
            },
            profile=system_profile.SystemProfile(shell="shell-zsh"),
            present=("pacman", ),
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
                profile=system_profile.SystemProfile(extras=("conky", )),
                present=("pacman", ),
            ) for _ in range(2)
        )
        self.assertEqual(first_plan, second_plan)


class TestBuildSetupPlan_Details(unittest.TestCase):

    def test_generated_file_link_and_setup_step_follow_the_install(
        self,
    ) -> None:
        plan = _build_plan(
            test_case=self,
            manifest_texts={"zed": ZED_MANIFEST},
            profile=system_profile.SystemProfile(editors=("zed", )),
            present=("pacman", ),
        )
        self.assertEqual(
            _summarise_plan(plan=plan),
            ["install zed", "generate zed", "link zed", "setup-step zed"],
        )
        _, generate_action, link_action, _ = plan.actions
        assert generate_action.generated_file is not None
        self.assertEqual(generate_action.generated_file.output_path, "configs/zed/settings.json")
        self.assertEqual(
            link_action.link,
            setup_plan.PlannedLink(
                source_path="configs/zed/settings.json",
                target_path="~/.config/zed/settings.json",
            ),
        )

    def test_login_shell_is_left_alone_if_the_profile_says_so(
        self,
    ) -> None:
        plan = _build_plan(
            test_case=self,
            manifest_texts={"zed": ZED_MANIFEST},
            profile=system_profile.SystemProfile(
                editors=("zed", ),
                set_login_shell=False,
            ),
            present=("pacman", ),
        )
        self.assertEqual(_summarise_plan(plan=plan), ["install zed", "generate zed", "link zed"])

    def test_installed_program_is_not_installed_again(
        self,
    ) -> None:
        plan = _build_plan(
            test_case=self,
            manifest_texts={"tmux": TMUX_MANIFEST},
            profile=system_profile.SystemProfile(tools=("tmux", )),
            installed=("tmux", ),
        )
        self.assertEqual(_summarise_plan(plan=plan), ["link tmux"])

    def test_links_only_leaves_out_installs_and_setup_steps(
        self,
    ) -> None:
        plan = _build_plan(
            test_case=self,
            manifest_texts={
                "conky": CONKY_MANIFEST,
                "zsh": ZSH_MANIFEST,
            },
            profile=system_profile.SystemProfile(
                shell="zsh",
                extras=("conky", ),
            ),
            links_only=True,
        )
        self.assertEqual({_action.kind for _action in plan.actions}, {setup_plan.ActionKind.LINK})

    def test_missing_program_is_skipped_on_hpc(
        self,
    ) -> None:
        plan = _build_plan(
            test_case=self,
            manifest_texts={"tmux": TMUX_MANIFEST},
            profile=system_profile.SystemProfile(
                platform_tags=("hpc", ),
                tools=("tmux", ),
            ),
            present=("brew", ),
        )
        self.assertEqual(plan.actions, ())
        self.assertEqual(plan.skipped_configs, ("tmux", ))


class TestBuildSetupPlan_ListedPackages(unittest.TestCase):

    def _build_plan_with_packages(
        self,
        *,
        packages: dict[str, tuple[str, ...]],
        platform_tags: tuple[str, ...] = (),
        present: tuple[str, ...] = ("pacman", "aur"),
        installed_packages: tuple[str, ...] = (),
        links_only: bool = False,
    ) -> setup_plan.SetupPlan:
        return _build_plan(
            test_case=self,
            manifest_texts={"conky": CONKY_MANIFEST},
            profile=system_profile.SystemProfile(
                platform_tags=platform_tags,
                extras=("conky", ),
                packages=packages,
            ),
            present=present,
            installed=("conky", ),
            installed_packages=installed_packages,
            links_only=links_only,
        )

    def test_missing_ones_are_installed_after_the_configs(
        self,
    ) -> None:
        plan = self._build_plan_with_packages(
            packages={
                "pacman": ("gimp", "vlc"),
                "aur": ("foo-bin", ),
            },
            installed_packages=("lua", "vlc"),
        )
        self.assertEqual(_summarise_plan(plan=plan), ["link conky", "install gimp", "install foo-bin"])
        foo_install = plan.actions[-1].install
        assert foo_install is not None
        self.assertEqual(foo_install.package_manager, "aur")

    def test_one_that_a_config_needs_is_installed_once(
        self,
    ) -> None:
        plan = self._build_plan_with_packages(packages={"pacman": ("lua", )})
        self.assertEqual(_summarise_plan(plan=plan), ["install lua", "link conky"])

    def test_nothing_is_installed_on_hpc_or_with_links_only(
        self,
    ) -> None:
        hpc_plan = self._build_plan_with_packages(
            packages={"pacman": ("gimp", )},
            platform_tags=("hpc", ),
        )
        links_plan = self._build_plan_with_packages(
            packages={"pacman": ("gimp", )},
            links_only=True,
        )
        self.assertEqual(_summarise_plan(plan=hpc_plan), ["link conky"])
        self.assertEqual(_summarise_plan(plan=links_plan), ["link conky"])

    def test_missing_package_manager_is_a_problem(
        self,
    ) -> None:
        with self.assertRaises(config_problems.ConfigProblemsError) as caught:
            self._build_plan_with_packages(
                packages={"aur": ("foo-bin", )},
                present=("pacman", ),
                installed_packages=("lua", ),
            )
        problem, = caught.exception.problems
        self.assertIn("package manager is not installed: `aur`", problem)
        self.assertIn("needed by `foo-bin`.", problem)


class TestBuildSetupPlan_UnlistedPackages(unittest.TestCase):

    def _find_unlisted(
        self,
        *,
        packages: dict[str, tuple[str, ...]] | None,
    ) -> dict[str, tuple[str, ...]]:
        profile = system_profile.SystemProfile(
            extras=("conky", ),
            packages=packages,
        )
        return build_setup_plan.find_unlisted_packages(
            selected_configs=select_configs.select_configs(
                inventory=make_configs.make_inventory(
                    test_case=self,
                    manifest_texts={"conky": CONKY_MANIFEST},
                ),
                profile=profile,
            ),
            state=system_state.SystemState(
                platform_tags=("linux", "arch"),
                package_managers=("pacman", ),
                chosen_packages={
                    "pacman": ("conky", "gimp", "lua", "vlc"),
                    "aur": ("foo-bin", ),
                },
            ),
            profile=profile,
        )

    def test_only_what_neither_the_profile_nor_a_config_names_is_reported(
        self,
    ) -> None:
        unlisted_packages = self._find_unlisted(
            packages={
                "pacman": ("vlc", ),
                "aur": ("foo-bin", ),
            },
        )
        self.assertEqual(unlisted_packages, {"pacman": ("gimp", )})

    def test_profile_without_a_list_reports_nothing(
        self,
    ) -> None:
        self.assertEqual(self._find_unlisted(packages=None), {})


class TestBuildSetupPlan_Problems(unittest.TestCase):

    def test_missing_package_manager_is_one_problem_that_says_how_to_get_it(
        self,
    ) -> None:
        with self.assertRaises(config_problems.ConfigProblemsError) as caught:
            _build_plan(
                test_case=self,
                manifest_texts={
                    "tmux": TMUX_MANIFEST,
                    "zed": TMUX_MANIFEST,
                },
                profile=system_profile.SystemProfile(
                    tools=("tmux", "zed"),
                    package_managers=("brew", ),
                ),
                platform_tags=("macos", ),
            )
        problem, = caught.exception.problems
        self.assertIn("https://brew.sh", problem)
        self.assertIn("needed by `tmux`, `zed`, the profile.", problem)

    def test_missing_package_manager_does_not_matter_when_nothing_is_missing(
        self,
    ) -> None:
        plan = _build_plan(
            test_case=self,
            manifest_texts={"conky": CONKY_MANIFEST},
            profile=system_profile.SystemProfile(extras=("conky", )),
            platform_tags=("linux", "arch"),
            installed=("conky", ),
            installed_packages=("lua", ),
        )
        self.assertEqual(_summarise_plan(plan=plan), ["link conky"])

    def test_every_problem_is_reported_at_once(
        self,
    ) -> None:
        with self.assertRaises(config_problems.ConfigProblemsError) as caught:
            _build_plan(
                test_case=self,
                manifest_texts={
                    "zathura": ZATHURA_MANIFEST,
                    "qux": QUX_MANIFEST,
                },
                profile=system_profile.SystemProfile(
                    platform_tags=("linux", ),
                    extras=("zathura", "qux"),
                ),
                platform_tags=("linux", ),
            )
        self.assertEqual(
            caught.exception.problems,
            (
                "`qux` is not installed, and has no package for this system.",
                "`zathura` is only available on `macos`.",
            ),
        )

    def test_two_links_at_one_target_are_a_problem(
        self,
    ) -> None:
        with self.assertRaises(config_problems.ConfigProblemsError) as caught:
            _build_plan(
                test_case=self,
                manifest_texts={
                    "tmux": TMUX_MANIFEST,
                    "tmux-two": TMUX_MANIFEST,
                },
                profile=system_profile.SystemProfile(tools=("tmux", "tmux-two")),
                present=("brew", ),
            )
        problem, = caught.exception.problems
        self.assertIn("more than one link would be made at `~/.config/tmux/tmux.conf`", problem)

    def test_profile_for_another_system_is_a_problem(
        self,
    ) -> None:
        with self.assertRaises(config_problems.ConfigProblemsError) as caught:
            _build_plan(
                test_case=self,
                manifest_texts={},
                profile=system_profile.SystemProfile(platform_tags=("linux", "arch", "hpc")),
                platform_tags=("linux", "ubuntu"),
            )
        self.assertEqual(
            caught.exception.problems,
            ("the profile is for `arch`, which this machine is not.", ),
        )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
