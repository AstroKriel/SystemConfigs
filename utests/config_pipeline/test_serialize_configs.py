## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import serialize_configs
from utests.config_pipeline import make_configs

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

## the exact text of a dump, so that any change to the format shows up in a diff.
EXPECTED_DUMP = """{
  "tmux": {
    "alternatives": null,
    "config_dir": "configs/tmux",
    "dependencies": [],
    "detect": null,
    "fix": null,
    "generated_files": [],
    "install_options": [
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
    "name": "Tmux",
    "setup_steps": []
  }
}
"""

MINIMAL = """
name = "Tmux"
[[install]]
when = { package_manager = "pacman" }
package = "tmux"
"""

##
## === TEST SUITE
##


class TestSerializeConfigs_RoundTrip(unittest.TestCase):

    def test_inventory_round_trips(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "tmux": TMUX,
                "conky": CONKY,
            },
        )
        restored = serialize_configs.load_inventory(
            text=serialize_configs.dump_inventory(inventory=inventory),
        )
        self.assertEqual(
            restored,
            inventory,
        )

    def test_selected_configs_round_trips(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "tmux": TMUX,
                "conky": CONKY,
            },
        )
        selected_configs = config_inventory.SelectedConfigs(configs=inventory.configs)
        restored = serialize_configs.load_selected_configs(
            text=serialize_configs.dump_selected_configs(selected_configs=selected_configs),
        )
        self.assertEqual(
            restored,
            selected_configs,
        )

    def test_configs_to_unlink_round_trip(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={"tmux": TMUX},
        )
        selected_configs = config_inventory.SelectedConfigs(
            configs=inventory.configs,
            configs_to_unlink=("shell-bash", ),
        )
        restored = serialize_configs.load_selected_configs(
            text=serialize_configs.dump_selected_configs(selected_configs=selected_configs),
        )
        self.assertEqual(
            restored,
            selected_configs,
        )

    def test_inventory_dump_has_no_configs_to_unlink(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={"tmux": TMUX},
        )
        self.assertNotIn(
            "_configs_to_unlink",
            serialize_configs.dump_inventory(inventory=inventory),
        )


class TestSerializeConfigs_Format(unittest.TestCase):

    def test_dump_matches_expected_text(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={"tmux": MINIMAL},
        )
        self.assertEqual(
            serialize_configs.dump_inventory(inventory=inventory),
            EXPECTED_DUMP,
        )

    def test_dump_is_stable(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "tmux": TMUX,
                "conky": CONKY,
            },
        )
        self.assertEqual(
            serialize_configs.dump_inventory(inventory=inventory),
            serialize_configs.dump_inventory(inventory=inventory),
        )

    def test_configs_are_sorted_by_name(
        self,
    ) -> None:
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={
                "tmux": TMUX,
                "conky": CONKY,
            },
        )
        text = serialize_configs.dump_inventory(inventory=inventory)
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
