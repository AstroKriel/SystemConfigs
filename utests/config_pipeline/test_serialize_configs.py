## { U-TEST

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
from system_configs.config_pipeline import serialize_configs

##
## === FIXTURES
##

TMUX = """
name = "Tmux"
[detect]
command = "tmux"
[[install]]
when = { package_manager = "pacman" }
package = "tmux"
[[link]]
source = "."
target = "~/.config/tmux"
mode   = "link"
"""

CONKY = """
name = "Conky"
dependencies = ["lua", "zathura"]
[[install]]
when = { package_manager = "pacman" }
package = "conky"
"""

## the canonical serialisation of a minimal one-config inventory, keys sorted.
## pins the on-disk lock format so a change to it is a deliberate, visible diff.
GOLDEN_MINIMAL = """{
  "tmux": {
    "alternatives": null,
    "dependencies": [],
    "detect": null,
    "installs": [
      {
        "kind": null,
        "package": "tmux",
        "when": {
          "package_manager": "pacman",
          "platform_tag": null
        }
      }
    ],
    "links": [],
    "name": "Tmux"
  }
}
"""

MINIMAL = """
name = "Tmux"
[[install]]
when = { package_manager = "pacman" }
package = "tmux"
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


class TestSerialize_RoundTrip(unittest.TestCase):

    def test_inventory_round_trips(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"tmux": TMUX, "conky": CONKY},
        )
        restored = serialize_configs.load_inventory(
            text=serialize_configs.dump_inventory(inventory=inventory),
        )
        ## `FUL-7`: `load(dump(r)) == r`.
        self.assertEqual(
            restored,
            inventory,
        )

    def test_selected_configs_round_trips(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"tmux": TMUX, "conky": CONKY},
        )
        filtered = config_inventory.SelectedConfigs(entries=inventory.entries)
        restored = serialize_configs.load_selected_configs(
            text=serialize_configs.dump_selected_configs(inventory=filtered),
        )
        self.assertEqual(
            restored,
            filtered,
        )

    def test_selected_configs_teardown_round_trips(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"tmux": TMUX},
        )
        ## `FIL-4`: `_configs_to_unlink` is part of the artefact, not a side channel.
        filtered = config_inventory.SelectedConfigs(
            entries=inventory.entries,
            configs_to_unlink=("shell-bash",),
        )
        restored = serialize_configs.load_selected_configs(
            text=serialize_configs.dump_selected_configs(inventory=filtered),
        )
        self.assertEqual(
            restored,
            filtered,
        )

    def test_inventory_dump_omits_teardown_key(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"tmux": TMUX},
        )
        self.assertNotIn(
            "_configs_to_unlink",
            serialize_configs.dump_inventory(inventory=inventory),
        )


class TestSerialize_Canonical(unittest.TestCase):

    def test_minimal_matches_golden(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"tmux": MINIMAL},
        )
        self.assertEqual(
            serialize_configs.dump_inventory(inventory=inventory),
            GOLDEN_MINIMAL,
        )

    def test_dump_is_stable(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"tmux": TMUX, "conky": CONKY},
        )
        ## `FUL-3`: identical input yields byte-identical output.
        self.assertEqual(
            serialize_configs.dump_inventory(inventory=inventory),
            serialize_configs.dump_inventory(inventory=inventory),
        )

    def test_top_level_keys_are_sorted(
        self,
    ):
        inventory = _make_inventory(
            test_case=self,
            manifests={"tmux": TMUX, "conky": CONKY},
        )
        text = serialize_configs.dump_inventory(inventory=inventory)
        ## `conky` sorts before `tmux` in the serialised document.
        self.assertLess(
            text.index('"conky"'),
            text.index('"tmux"'),
        )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
