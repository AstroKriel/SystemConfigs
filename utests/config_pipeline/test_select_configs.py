## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import tempfile
import unittest
from pathlib import Path

## local
from system_configs.config_pipeline import system_profile
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import select_configs

##
## === FIXTURES
##

TMUX = """
name = "Tmux"
[[install]]
when = { package_manager = "pacman" }
package = "tmux"
"""

## `conky` needs a bare package (`lua`) and a config (`zathura`) (`FIL-3`).
CONKY = """
name = "Conky"
dependencies = ["lua", "zathura"]
[[install]]
when = { package_manager = "pacman" }
package = "conky"
"""

ZATHURA = """
name = "Zathura"
[[install]]
when = { package_manager = "pacman" }
package = "zathura"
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
"""


def _make_inventory(
    *,
    test_case: unittest.TestCase,
    manifests: dict[str, str],
) -> config_inventory.ConfigInventory:
    """Build a `ConfigInventory` by parsing each `{key: toml_body}` into a manifest."""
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
    return config_inventory.ConfigInventory(
        entries=tuple(entries),
    )


##
## === TEST SUITE
##


class TestFilter_Membership(unittest.TestCase):

    def test_subscribed_key_kept(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"tmux": TMUX, "zathura": ZATHURA},
        )
        filtered = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(tools=("tmux",)),
        )
        ## `FIL-5`: a strict subset of the full inventory.
        self.assertEqual(
            filtered.keys(),
            ("tmux",),
        )

    def test_needs_closure_pulls_concepts_not_packages(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"conky": CONKY, "zathura": ZATHURA},
        )
        filtered = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(extras=("conky",)),
        )
        ## `FIL-3`: `zathura` (a config) is pulled in; `lua` (bare package) is not.
        self.assertEqual(
            filtered.keys(),
            ("conky", "zathura"),
        )

    def test_relationships_preserved(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"conky": CONKY, "zathura": ZATHURA},
        )
        filtered = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(extras=("conky",)),
        )
        ## `FIL-5`: `dependencies` survives on the subset, bare package included.
        self.assertEqual(
            filtered["conky"].dependencies,
            ("lua", "zathura"),
        )

    def test_single_group_member_ok(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"shell-bash": SHELL_BASH, "shell-zsh": SHELL_ZSH},
        )
        filtered = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(shell=("shell-zsh",)),
        )
        self.assertEqual(
            filtered.keys(),
            ("shell-zsh",),
        )


class TestFilter_Teardown(unittest.TestCase):

    def test_unsubscribed_sibling_recorded_for_teardown(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"shell-bash": SHELL_BASH, "shell-zsh": SHELL_ZSH},
        )
        filtered = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(shell=("shell-zsh",)),
        )
        ## `FIL-4`: `shell-bash` is recorded, not a member.
        self.assertEqual(
            filtered.configs_to_unlink,
            ("shell-bash",),
        )
        self.assertNotIn(
            "shell-bash",
            filtered.keys(),
        )

    def test_no_group_subscribed_yields_no_teardown(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"tmux": TMUX},
        )
        filtered = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(tools=("tmux",)),
        )
        self.assertEqual(
            filtered.configs_to_unlink,
            (),
        )


class TestFilter_Properties(unittest.TestCase):

    def test_filter_is_deterministic(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"conky": CONKY, "zathura": ZATHURA},
        )
        profile = system_profile.SystemProfile(extras=("conky",))
        first = select_configs.select_configs(
            inventory=inventory,
            profile=profile,
        )
        second = select_configs.select_configs(
            inventory=inventory,
            profile=profile,
        )
        ## `FIL-6`: pure and deterministic given `(inventory, profile)`.
        self.assertEqual(
            first,
            second,
        )

    def test_filter_is_idempotent(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"conky": CONKY, "zathura": ZATHURA},
        )
        once = select_configs.select_configs(
            inventory=inventory,
            profile=system_profile.SystemProfile(extras=("conky",)),
        )
        ## re-filtering the result (subscribing all its keys) yields the same set.
        again_full = config_inventory.ConfigInventory(entries=once.entries)
        again = select_configs.select_configs(
            inventory=again_full,
            profile=system_profile.SystemProfile(extras=once.keys()),
        )
        self.assertEqual(
            once.entries,
            again.entries,
        )


class TestFilter_Errors(unittest.TestCase):

    def test_unknown_subscription_raises(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"tmux": TMUX},
        )
        with self.assertRaises(
            config_problems.AggregatedConfigError,
        ) as caught:
            select_configs.select_configs(
                inventory=inventory,
                profile=system_profile.SystemProfile(tools=("nope",)),
            )
        ## `FIL-2`: absent subscriptions surface as a typed `SubscriptionError`.
        self.assertTrue(
            any(
                isinstance(error, config_problems.SubscriptionError)
                for error in caught.exception.errors
            ),
        )

    def test_alternatives_collision_raises(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"shell-bash": SHELL_BASH, "shell-zsh": SHELL_ZSH},
        )
        with self.assertRaises(
            config_problems.AggregatedConfigError,
        ) as caught:
            select_configs.select_configs(
                inventory=inventory,
                profile=system_profile.SystemProfile(shell=("shell-bash", "shell-zsh")),
            )
        ## `FIL-4`: two subscribed members of one group is a `AlternativesError`.
        self.assertTrue(
            any(
                isinstance(error, config_problems.AlternativesError)
                for error in caught.exception.errors
            ),
        )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
