## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import tempfile
import unittest
from pathlib import Path

## local
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import discover_configs
from system_configs.config_pipeline import config_problems

##
## === FIXTURES
##

TMUX = """
name = "Tmux"
[[install]]
when = { package_manager = "pacman" }
package = "tmux"
"""

## config-level `dependencies` with a target that is not itself a config (`FUL-5`).
CONKY = """
name = "Conky"
dependencies = ["lua"]
[[install]]
when = { package_manager = "pacman" }
package = "conky"
"""

BAD_WHEN_KEY = """
name = "Broken"
[[install]]
when = { os = "linux" }
package = "broken"
"""


def _make_configs_root(
    *,
    test_case: unittest.TestCase,
    tree: dict[str, dict[str, str | None]],
) -> Path:
    """
    Build a temporary `configs/` tree from `{group: {config: body_or_None}}`.

    A `None` body creates the config directory without a `_manifest.toml`,
    for the missing-manifest case.
    """
    temporary_dir = tempfile.TemporaryDirectory()
    test_case.addCleanup(temporary_dir.cleanup)
    configs_root = Path(temporary_dir.name)
    for category, configs in tree.items():
        for config, body in configs.items():
            config_dir = configs_root / category / config
            config_dir.mkdir(parents=True)
            if body is not None:
                (config_dir / config_manifest.MANIFEST_FILENAME).write_text(body)
    return configs_root


##
## === TEST SUITE
##


class TestDiscover_Happy(unittest.TestCase):

    def test_two_concepts_across_groups_discovered(
        self,
    ):
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "tools": {"tmux": TMUX},
                "extras": {"conky": CONKY},
            },
        )
        inventory = discover_configs.discover_configs(
            configs_root=configs_root,
        )
        self.assertEqual(
            inventory.keys(),
            ("conky", "tmux"),
        )

    def test_groups_override_scopes_the_scan(
        self,
    ):
        ## a config dir with no manifest sits under a group not passed in
        ## `categories`; it must never be visited, or this would raise.
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "tools": {"tmux": TMUX},
                "extras": {"broken": None},
            },
        )
        inventory = discover_configs.discover_configs(
            configs_root=configs_root,
            categories=("tools",),
        )
        self.assertEqual(
            inventory.keys(),
            ("tmux",),
        )

    def test_keys_are_sorted(
        self,
    ):
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "tools": {"tmux": TMUX, "conky": CONKY},
            },
        )
        inventory = discover_configs.discover_configs(
            configs_root=configs_root,
        )
        self.assertEqual(
            list(inventory.keys()),
            sorted(inventory.keys()),
        )

    def test_relationships_preserved(
        self,
    ):
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "extras": {"conky": CONKY},
            },
        )
        inventory = discover_configs.discover_configs(
            configs_root=configs_root,
        )
        ## `FUL-4`: `dependencies` recorded, not flattened. `FUL-5`: unknown target kept.
        self.assertEqual(
            inventory["conky"].dependencies,
            ("lua",),
        )

    def test_discovery_is_deterministic(
        self,
    ):
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "tools": {"tmux": TMUX},
                "extras": {"conky": CONKY},
            },
        )
        first = discover_configs.discover_configs(
            configs_root=configs_root,
        )
        second = discover_configs.discover_configs(
            configs_root=configs_root,
        )
        ## `FUL-3`: same tree yields an equal inventory.
        self.assertEqual(
            first,
            second,
        )

    def test_unknown_group_ignored(
        self,
    ):
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "tools": {"tmux": TMUX},
                "randomgroup": {"conky": CONKY},
            },
        )
        inventory = discover_configs.discover_configs(
            configs_root=configs_root,
        )
        ## `FUL-1`: the group set is explicit; `randomgroup` is never scanned.
        self.assertEqual(
            inventory.keys(),
            ("tmux",),
        )

    def test_missing_category_dir_is_skipped(
        self,
    ):
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "tools": {"tmux": TMUX},
            },
        )
        inventory = discover_configs.discover_configs(
            configs_root=configs_root,
        )
        self.assertEqual(
            len(inventory),
            1,
        )


class TestDiscover_Errors(unittest.TestCase):

    def test_duplicate_key_across_groups_raises(
        self,
    ):
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "tools": {"fd": TMUX},
                "extras": {"fd": CONKY},
            },
        )
        with self.assertRaises(
            config_problems.AggregatedConfigError,
        ) as caught:
            discover_configs.discover_configs(
                configs_root=configs_root,
            )
        ## `FUL-2`: the duplicate surfaces as a typed `ConfigNameError`.
        self.assertTrue(
            any(
                isinstance(error, config_problems.ConfigNameError)
                for error in caught.exception.errors
            ),
        )

    def test_one_malformed_spec_fails_whole_build(
        self,
    ):
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "tools": {"tmux": TMUX, "broken": BAD_WHEN_KEY},
            },
        )
        ## `FUL-6`: no partial registry is returned; the build raises.
        with self.assertRaises(
            config_problems.AggregatedConfigError,
        ):
            discover_configs.discover_configs(
                configs_root=configs_root,
            )

    def test_two_faults_both_reported(
        self,
    ):
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "tools": {"missing": None},
                "extras": {"broken": BAD_WHEN_KEY},
            },
        )
        with self.assertRaises(
            config_problems.AggregatedConfigError,
        ) as caught:
            discover_configs.discover_configs(
                configs_root=configs_root,
            )
        ## aggregation reports every fault before exiting, not just the first.
        self.assertEqual(
            len(caught.exception.errors),
            2,
        )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
