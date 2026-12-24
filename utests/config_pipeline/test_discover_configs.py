## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

from pathlib import Path

## local
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import discover_configs
from utests.config_pipeline import make_configs

##
## === FIXTURES
##

TMUX = """
name = "Tmux"
[[install]]
when = { package_manager = "pacman" }
package = "tmux"
"""

## `lua` is a plain package, since there is no config with that name.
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
    configs_root = make_configs.make_temporary_dir(test_case=test_case)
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


class TestDiscoverConfigs_Inventory(unittest.TestCase):

    def test_configs_in_two_categories_are_found(
        self,
    ) -> None:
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
            inventory.config_names,
            ("conky", "tmux"),
        )

    def test_only_the_given_categories_are_searched(
        self,
    ) -> None:
        ## `broken` has no manifest, so this would raise if `extras` were searched.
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
            inventory.config_names,
            ("tmux",),
        )

    def test_names_are_sorted(
        self,
    ) -> None:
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
            list(inventory.config_names),
            sorted(inventory.config_names),
        )

    def test_unknown_dependency_is_kept(
        self,
    ) -> None:
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "extras": {"conky": CONKY},
            },
        )
        inventory = discover_configs.discover_configs(
            configs_root=configs_root,
        )
        self.assertEqual(
            inventory["conky"].manifest.dependencies,
            ("lua",),
        )

    def test_same_folders_give_the_same_inventory(
        self,
    ) -> None:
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
        self.assertEqual(
            first,
            second,
        )

    def test_unknown_category_is_ignored(
        self,
    ) -> None:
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
        self.assertEqual(
            inventory.config_names,
            ("tmux",),
        )

    def test_missing_category_is_skipped(
        self,
    ) -> None:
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


class TestDiscoverConfigs_Problems(unittest.TestCase):

    def test_repeated_name_is_a_problem(
        self,
    ) -> None:
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "tools": {"fd": TMUX},
                "extras": {"fd": CONKY},
            },
        )
        with self.assertRaises(
            config_problems.ConfigProblemsError,
        ) as caught:
            discover_configs.discover_configs(
                configs_root=configs_root,
            )
        problem, = caught.exception.problems
        self.assertIn("config name is used more than once: `fd`", problem)

    def test_one_bad_manifest_stops_everything(
        self,
    ) -> None:
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "tools": {"tmux": TMUX, "broken": BAD_WHEN_KEY},
            },
        )
        with self.assertRaises(
            config_problems.ConfigProblemsError,
        ):
            discover_configs.discover_configs(
                configs_root=configs_root,
            )

    def test_every_problem_is_reported_at_once(
        self,
    ) -> None:
        configs_root = _make_configs_root(
            test_case=self,
            tree={
                "tools": {"missing": None},
                "extras": {"broken": BAD_WHEN_KEY},
            },
        )
        with self.assertRaises(
            config_problems.ConfigProblemsError,
        ) as caught:
            discover_configs.discover_configs(
                configs_root=configs_root,
            )
        self.assertEqual(
            len(caught.exception.problems),
            2,
        )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
