## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import tempfile
import unittest
from pathlib import Path

## local
from system_configs.config_pipeline import setup_plan
from system_configs.config_pipeline import system_profile
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import select_configs
from system_configs.config_pipeline import build_setup_plan
from system_configs.config_pipeline import system_state

##
## === HELPERS
##


def _install(
    *,
    manager: str | None = None,
    platform: str | None = None,
    package: str | None = "package",
    kind: str | None = None,
) -> config_manifest.InstallOption:
    when = None if manager is None and platform is None else config_manifest.When(platform_tag=platform, package_manager=manager)
    return config_manifest.InstallOption(when=when, kind=kind, package=package)


def planned_action(
    *,
    kind: str,
    config_name: str | None = None,
    package: str | None = None,
) -> setup_plan.PlannedAction:
    return setup_plan.PlannedAction(kind=kind, config_name=config_name, package=package)


def _make_selected_configs(
    *,
    test_case: unittest.TestCase,
    manifests: dict[str, str],
    profile: system_profile.SystemProfile,
) -> config_inventory.SelectedConfigs:
    """Parse each `{key: toml_body}`, then filter through the real `select_configs` pipeline."""
    temporary_dir = tempfile.TemporaryDirectory()
    test_case.addCleanup(temporary_dir.cleanup)
    root = Path(temporary_dir.name)
    entries: list[tuple[str, config_manifest.ConfigManifest]] = []
    for key, body in sorted(manifests.items()):
        config_dir = root / key
        config_dir.mkdir()
        (config_dir / config_manifest.MANIFEST_FILENAME).write_text(body)
        entries.append(
            (
                key,
                config_manifest.load_config_manifest(
                    config_dir=config_dir,
                ),
            )
        )
    inventory = config_inventory.ConfigInventory(
        entries=tuple(entries),
    )
    return select_configs.select_configs(
        inventory=inventory,
        profile=profile,
    )


##
## === TEST SUITE
##


class TestResolveConfig_AvenueSelection(unittest.TestCase):

    def test_avn1_capability_and_prefer_package_managers(
        self,
    ):
        ## the `fd` worked example in `overview.md` and `config_plan.md` AVN-1.
        installs = (
            _install(manager="brew", package="fd"),
            _install(manager="pacman", package="fd"),
            _install(manager="cargo", package="fd-find"),
        )
        state = system_state.SystemState(
            platform_tags=(),
            package_managers=("pacman", "cargo"),
        )
        chosen = build_setup_plan._select_install_option(
            installs=installs,
            state=state,
            profile=system_profile.SystemProfile(prefer_package_managers=("cargo",)),
        )
        self.assertIsNotNone(chosen)
        assert chosen is not None
        self.assertEqual(chosen.package, "fd-find")

    def test_avn1_without_prefer_package_managers_config_manifest_order_wins(
        self,
    ):
        installs = (
            _install(manager="brew", package="fd"),
            _install(manager="pacman", package="fd"),
            _install(manager="cargo", package="fd-find"),
        )
        state = system_state.SystemState(
            platform_tags=(),
            package_managers=("pacman", "cargo"),
        )
        chosen = build_setup_plan._select_install_option(
            installs=installs,
            state=state,
            profile=system_profile.SystemProfile(),
        )
        assert chosen is not None
        self.assertEqual(chosen.package, "fd")
        self.assertEqual(chosen.when.package_manager if chosen.when else None, "pacman")

    def test_sole_absent_manager_avenue_still_selected(
        self,
    ):
        ## precondition for `MGR-2`'s bootstrap example: a hard-stop here
        ## would make that scenario unreachable.
        installs = (_install(manager="brew", package="tmux"),)
        state = system_state.SystemState(
            platform_tags=("macos",),
            package_managers=(),
        )
        chosen = build_setup_plan._select_install_option(
            installs=installs,
            state=state,
            profile=system_profile.SystemProfile(),
        )
        assert chosen is not None
        self.assertEqual(chosen.package, "tmux")

    def test_absent_subscribed_manager_beats_absent_unsubscribed(
        self,
    ):
        ## both `aur` and `brew` are absent; only `brew` is subscribed for
        ## bootstrap, so it must win even though `aur` ranks first in the
        ## manifest's own install option order.
        installs = (
            _install(manager="aur", package="tmux"),
            _install(manager="brew", package="tmux"),
        )
        state = system_state.SystemState(
            platform_tags=(),
            package_managers=(),
        )
        chosen = build_setup_plan._select_install_option(
            installs=installs,
            state=state,
            profile=system_profile.SystemProfile(package_managers=("brew",)),
        )
        assert chosen is not None
        self.assertEqual(chosen.when.package_manager if chosen.when else None, "brew")

    def test_avn2_exclude_package_managers_removes_install_option(
        self,
    ):
        installs = (
            _install(manager="pacman", package="foo"),
            _install(manager="aur", package="foo"),
        )
        state = system_state.SystemState(
            platform_tags=(),
            package_managers=("pacman", "aur"),
        )
        chosen = build_setup_plan._select_install_option(
            installs=installs,
            state=state,
            profile=system_profile.SystemProfile(exclude_package_managers=("pacman",)),
        )
        assert chosen is not None
        self.assertEqual(chosen.when.package_manager if chosen.when else None, "aur")

    def test_avn3_prefer_package_managers_inert_when_target_absent(
        self,
    ):
        ## `ov#13` worked pair, case B: `prefer_package_managers` names an absent
        ## manager; detection alone decides.
        installs = (_install(manager="pacman", package="foo"),)
        state = system_state.SystemState(
            platform_tags=(),
            package_managers=("pacman",),
        )
        chosen = build_setup_plan._select_install_option(
            installs=installs,
            state=state,
            profile=system_profile.SystemProfile(prefer_package_managers=("aur",)),
        )
        assert chosen is not None
        self.assertEqual(chosen.when.package_manager if chosen.when else None, "pacman")

    def test_avn4_platform_mismatch_excludes_install_option(
        self,
    ):
        installs = (_install(platform="macos", kind="config-only", package=None),)
        state = system_state.SystemState(
            platform_tags=("linux",),
            package_managers=(),
        )
        chosen = build_setup_plan._select_install_option(
            installs=installs,
            state=state,
            profile=system_profile.SystemProfile(),
        )
        self.assertIsNone(chosen)

    def test_avn5_no_surviving_avenue_is_none(
        self,
    ):
        installs = (
            _install(platform="macos", kind="config-only", package=None),
            _install(manager="pacman", package="foo"),
        )
        state = system_state.SystemState(
            platform_tags=("linux",),
            package_managers=(),
        )
        chosen = build_setup_plan._select_install_option(
            installs=installs,
            state=state,
            profile=system_profile.SystemProfile(exclude_package_managers=("pacman",)),
        )
        self.assertIsNone(chosen)

    def test_avn6_single_avenue_is_non_negotiable(
        self,
    ):
        installs = (_install(manager="aur", package="bar"),)
        state = system_state.SystemState(
            platform_tags=(),
            package_managers=(),
        )
        chosen = build_setup_plan._select_install_option(
            installs=installs,
            state=state,
            ## `prefer_package_managers`/`exclude_package_managers` naming an unrelated
            ## manager cannot matter when the set has size one.
            profile=system_profile.SystemProfile(prefer_package_managers=("brew",), exclude_package_managers=("brew",)),
        )
        assert chosen is not None
        self.assertEqual(chosen.package, "bar")


##
## === FIXTURES
##

## `DEP-1`, `DEP-2`: a bare-package `dependencies` (`lua`, no such config key).
CONKY_NEEDS_LUA = """
name = "Conky"
dependencies = ["lua"]
[[install]]
when = { package_manager = "pacman" }
package = "conky"
[[link]]
source = "conky.conf"
target = "~/.config/conky/conky.conf"
mode   = "link"
"""

## `MGR-2`/`MGR-3`: `tmux`'s only install option needs `brew`.
TMUX_BREW_ONLY = """
name = "Tmux"
[[install]]
when = { package_manager = "brew" }
package = "tmux"
[[link]]
source = "tmux.conf"
target = "~/.config/tmux/tmux.conf"
mode   = "link"
"""

## a manager is itself a config, bootstrapped via `kind = "script"` (`ov#14`).
BREW = """
name = "Homebrew"
[detect]
command = "brew"
[[install]]
when = { platform_tag = "macos" }
kind = "script"
"""

SHELL_BASH = """
name = "Bash"
alternatives = "shell"
[[install]]
when = { package_manager = "pacman" }
package = "bash"
"""

SHELL_ZSH = """
name = "Zsh"
alternatives = "shell"
[[install]]
when = { package_manager = "pacman" }
package = "zsh"
[[link]]
source = "zshrc"
target = "~/.zshrc"
mode   = "link"
"""

## `PLN-6`: macOS-only install option, subscribed on linux.
ZATHURA_MACOS_ONLY = """
name = "Zathura"
[[install]]
when = { platform_tag = "macos" }
package = "zathura"
"""

## `PLN-6`: only install option needs an absent, unsubscribed manager.
QUX_NEEDS_NIX = """
name = "Qux"
[[install]]
when = { package_manager = "nix" }
package = "qux"
"""


##
## === TEST SUITE
##


class TestResolveConfig_Dependencies(unittest.TestCase):

    def test_dep1_dep2_bare_package_installs_before_dependent(
        self,
    ):
        filtered = _make_selected_configs(
            test_case=self,
            manifests={"conky": CONKY_NEEDS_LUA},
            profile=system_profile.SystemProfile(extras=("conky",)),
        )
        plan = build_setup_plan.build_setup_plan(
            selected_configs=filtered,
            state=system_state.SystemState(platform_tags=(), package_managers=("pacman",)),
            profile=system_profile.SystemProfile(extras=("conky",)),
        )
        self.assertEqual(
            plan.actions,
            (
                planned_action(kind="install", package="lua"),
                planned_action(kind="install", config_name="conky"),
                planned_action(kind="link", config_name="conky"),
            ),
        )


class TestResolveConfig_ManagerBootstrap(unittest.TestCase):

    def test_mgr2_bootstrap_inserted_when_subscribed(
        self,
    ):
        ## fresh macOS; `tmux` is brew-only; `brew` absent but subscribed
        ## (`ov#14`'s worked example): `[bootstrap brew, install tmux, link
        ## tmux]`. "bootstrap" materialises as `brew`'s own ordinary
        ## install action (`PLN-1` has no separate bootstrap kind).
        profile = system_profile.SystemProfile(tools=("tmux",), package_managers=("brew",))
        filtered = _make_selected_configs(
            test_case=self,
            manifests={"tmux": TMUX_BREW_ONLY, "brew": BREW},
            profile=profile,
        )
        plan = build_setup_plan.build_setup_plan(
            selected_configs=filtered,
            state=system_state.SystemState(platform_tags=("macos",), package_managers=()),
            profile=profile,
        )
        self.assertEqual(
            plan.actions,
            (
                planned_action(kind="install", config_name="brew"),
                planned_action(kind="install", config_name="tmux"),
                planned_action(kind="link", config_name="tmux"),
            ),
        )

    def test_mgr3_hard_stop_when_unsubscribed(
        self,
    ):
        profile = system_profile.SystemProfile(tools=("tmux",))
        filtered = _make_selected_configs(
            test_case=self,
            manifests={"tmux": TMUX_BREW_ONLY},
            profile=profile,
        )
        with self.assertRaises(config_problems.ResolutionError) as context:
            build_setup_plan.build_setup_plan(
                selected_configs=filtered,
                state=system_state.SystemState(platform_tags=("macos",), package_managers=()),
                profile=profile,
            )
        self.assertIn(
            "tmux: needs brew; absent and not subscribed",
            context.exception.causes,
        )


class TestResolveConfig_ChoiceGroupTeardown(unittest.TestCase):

    def test_grp2_teardown_step_after_kept_member(
        self,
    ):
        profile = system_profile.SystemProfile(shell=("shell-zsh",))
        filtered = _make_selected_configs(
            test_case=self,
            manifests={"shell-bash": SHELL_BASH, "shell-zsh": SHELL_ZSH},
            profile=profile,
        )
        plan = build_setup_plan.build_setup_plan(
            selected_configs=filtered,
            state=system_state.SystemState(platform_tags=(), package_managers=("pacman",)),
            profile=profile,
        )
        self.assertEqual(
            plan.actions,
            (
                planned_action(kind="install", config_name="shell-zsh"),
                planned_action(kind="link", config_name="shell-zsh"),
                planned_action(kind="unlink", config_name="shell-bash"),
            ),
        )


class TestResolveConfig_AggregatedErrors(unittest.TestCase):

    def test_pln6_aggregated_hard_stop_two_causes(
        self,
    ):
        profile = system_profile.SystemProfile(extras=("zathura", "qux"))
        filtered = _make_selected_configs(
            test_case=self,
            manifests={"zathura": ZATHURA_MACOS_ONLY, "qux": QUX_NEEDS_NIX},
            profile=profile,
        )
        with self.assertRaises(config_problems.ResolutionError) as context:
            build_setup_plan.build_setup_plan(
                selected_configs=filtered,
                state=system_state.SystemState(platform_tags=("linux",), package_managers=()),
                profile=profile,
            )
        ## `PLN-6`: both causes reported together, no partial plan.
        self.assertEqual(
            context.exception.causes,
            (
                "qux: needs nix; absent and not subscribed",
                "zathura: only available on [macos]",
            ),
        )


class TestResolveConfig_Properties(unittest.TestCase):

    def test_resolve_is_deterministic(
        self,
    ):
        profile = system_profile.SystemProfile(extras=("conky",))
        filtered = _make_selected_configs(
            test_case=self,
            manifests={"conky": CONKY_NEEDS_LUA},
            profile=profile,
        )
        state = system_state.SystemState(platform_tags=(), package_managers=("pacman",))
        first = build_setup_plan.build_setup_plan(selected_configs=filtered, state=state, profile=profile)
        second = build_setup_plan.build_setup_plan(selected_configs=filtered, state=state, profile=profile)
        ## `PLN-4`/`PLN-5`: identical inputs yield an identical plan.
        self.assertEqual(first, second)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
