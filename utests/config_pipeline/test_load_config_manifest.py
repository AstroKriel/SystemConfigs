## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

from pathlib import Path

## local
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import load_config_manifest
from utests.config_pipeline import make_configs

##
## === FIXTURES
##

TMUX_MANIFEST = """
name = "Tmux"
[[install]]
when = { package_manager = "brew" }
package = "tmux"
"""

RULES_MANIFEST = """
name = "Rules"
[[install]]
kind = "config-only"
[[link]]
source = "."
target = "~/.rules"
mode = "link-each-file"
"""


def _write_manifest(
    *,
    test_case: unittest.TestCase,
    manifest_text: str | None,
) -> Path:
    """Return the path of a manifest in a temporary folder; write it iff `manifest_text` is set."""
    manifest_path = make_configs.make_temporary_dir(test_case=test_case) / config_manifest.MANIFEST_FILENAME
    if manifest_text is not None:
        manifest_path.write_text(manifest_text)
    return manifest_path


##
## === TEST SUITE
##


class TestLoadConfigManifest_Required(unittest.TestCase):

    def test_missing_file_raises(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text=None,
        )
        with self.assertRaisesRegex(
            FileNotFoundError,
            "file not found",
        ):
            load_config_manifest.load_config_manifest(
                manifest_path=manifest_path,
            )

    def test_smallest_manifest_loads(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text=TMUX_MANIFEST,
        )
        manifest = load_config_manifest.load_config_manifest(
            manifest_path=manifest_path,
        )
        self.assertEqual(
            manifest.name,
            "Tmux",
        )
        self.assertEqual(
            len(manifest.install_options),
            1,
        )

    def test_blank_name_raises(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "  "\n[[install]]\npackage = "x"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`name` must not be empty",
        ):
            load_config_manifest.load_config_manifest(
                manifest_path=manifest_path,
            )

    def test_no_install_raises(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "Tmux"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            r"at least one `\[\[install\]\]`",
        ):
            load_config_manifest.load_config_manifest(
                manifest_path=manifest_path,
            )


class TestLoadConfigManifest_Install(unittest.TestCase):

    def test_package_install_requires_package(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nwhen = { package_manager = "brew" }\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "must set `package`",
        ):
            load_config_manifest.load_config_manifest(
                manifest_path=manifest_path,
            )

    def test_config_only_forbids_package(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nkind = "config-only"\npackage = "x"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "must not set `package`",
        ):
            load_config_manifest.load_config_manifest(
                manifest_path=manifest_path,
            )

    def test_config_only_without_package_parses(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nkind = "config-only"\n',
        )
        manifest = load_config_manifest.load_config_manifest(
            manifest_path=manifest_path,
        )
        self.assertEqual(
            manifest.install_options[0].kind,
            config_manifest.InstallKind.CONFIG_ONLY,
        )

    def test_unknown_kind_raises(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nkind = "brew-cask"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`install.kind` must be one of",
        ):
            load_config_manifest.load_config_manifest(
                manifest_path=manifest_path,
            )


class TestLoadConfigManifest_When(unittest.TestCase):

    def test_unknown_when_key_raises(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nwhen = { platform_tag = "macos", arch = "arm64" }\npackage = "x"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`when` keys must be from",
        ):
            load_config_manifest.load_config_manifest(
                manifest_path=manifest_path,
            )

    def test_allowed_when_keys_parse(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nwhen = { platform_tag = "macos", package_manager = "brew" }\npackage = "x"\n',
        )
        manifest = load_config_manifest.load_config_manifest(
            manifest_path=manifest_path,
        )
        self.assertEqual(
            manifest.install_options[0].when,
            config_manifest.When(
                platform_tag="macos",
                package_manager="brew",
            ),
        )


class TestLoadConfigManifest_Link(unittest.TestCase):

    def test_link_missing_field_raises(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nkind = "config-only"\n[[link]]\nsource = "f"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`link.target` is required",
        ):
            load_config_manifest.load_config_manifest(
                manifest_path=manifest_path,
            )

    def test_bad_link_mode_raises(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nkind = "config-only"\n[[link]]\nsource = "f"\ntarget = "~/.f"\nmode = "hardlink"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`link.mode` must be one of",
        ):
            load_config_manifest.load_config_manifest(
                manifest_path=manifest_path,
            )

    def test_valid_link_parses(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nkind = "config-only"\n[[link]]\nsource = "f"\ntarget = "~/.f"\nmode = "link"\n',
        )
        manifest = load_config_manifest.load_config_manifest(
            manifest_path=manifest_path,
        )
        self.assertEqual(
            manifest.links[0],
            config_manifest.ConfigLink(
                source_path="f",
                target_path="~/.f",
                mode=config_manifest.LinkMode.LINK,
            ),
        )


class TestLoadConfigManifest_Relations(unittest.TestCase):

    def test_dependencies_are_kept_as_written(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "Conky"\ndependencies = ["lua", "zathura"]\n[[install]]\npackage = "conky"\n',
        )
        manifest = load_config_manifest.load_config_manifest(
            manifest_path=manifest_path,
        )
        self.assertEqual(
            manifest.dependencies,
            ("lua", "zathura"),
        )

    def test_mixed_dependency_types_raise(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "X"\ndependencies = ["lua", 1]\n[[install]]\npackage = "x"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`dependencies` must contain only strings",
        ):
            load_config_manifest.load_config_manifest(
                manifest_path=manifest_path,
            )

    def test_alternatives_must_be_string(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "X"\nalternatives = 3\n[[install]]\npackage = "x"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`alternatives` must be a string",
        ):
            load_config_manifest.load_config_manifest(
                manifest_path=manifest_path,
            )

    def test_invalid_toml_raises(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text='name = "X\n[[install]]\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "not valid TOML",
        ):
            load_config_manifest.load_config_manifest(
                manifest_path=manifest_path,
            )


class TestLoadConfigManifest_Links(unittest.TestCase):

    def test_link_each_file_becomes_one_link_per_file(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text=RULES_MANIFEST,
        )
        code_dir = manifest_path.parent / "code"
        code_dir.mkdir()
        for file_path in (code_dir / "naming.md", manifest_path.parent / "notes.md", code_dir / ".DS_Store"):
            file_path.touch()
        manifest = load_config_manifest.load_config_manifest(manifest_path=manifest_path)
        self.assertEqual(
            [(_link.source_path, _link.target_path) for _link in manifest.links],
            [("code/naming.md", "~/.rules/code/naming.md"), ("notes.md", "~/.rules/notes.md")],
        )

    def test_target_outside_home_must_ask_for_sudo(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text=TMUX_MANIFEST + """
[[link]]
source = "."
target = "/etc/tmux"
mode = "link"
""",
        )
        with self.assertRaisesRegex(
            ValueError,
            "requires_sudo",
        ):
            load_config_manifest.load_config_manifest(manifest_path=manifest_path)

    def test_misspelt_key_raises(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text=TMUX_MANIFEST + """
[[link]]
source = "."
target = "/etc/tmux"
mode = "link"
require_sudo = true
""",
        )
        with self.assertRaisesRegex(
            ValueError,
            "`require_sudo`",
        ):
            load_config_manifest.load_config_manifest(manifest_path=manifest_path)


class TestLoadConfigManifest_SetupSteps(unittest.TestCase):

    def test_setup_step_keeps_its_arguments(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text=TMUX_MANIFEST + """
[[setup_step]]
kind = "join-group"
arguments = { group = "input" }
""",
        )
        manifest = load_config_manifest.load_config_manifest(manifest_path=manifest_path)
        setup_step, = manifest.setup_steps
        self.assertIs(setup_step.kind, config_manifest.SetupStepKind.JOIN_GROUP)
        self.assertEqual(setup_step.arguments, {"group": "input"})

    def test_missing_argument_raises(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text=TMUX_MANIFEST + """
[[setup_step]]
kind = "join-group"
""",
        )
        with self.assertRaisesRegex(
            ValueError,
            "must set exactly `group`",
        ):
            load_config_manifest.load_config_manifest(manifest_path=manifest_path)

    def test_fix_must_say_when_to_delete_it(
        self,
    ) -> None:
        manifest_path = _write_manifest(
            test_case=self,
            manifest_text=TMUX_MANIFEST + """
[fix]
problem = "Tmux crashes."
""",
        )
        with self.assertRaisesRegex(
            ValueError,
            "`fix.delete_when` is required",
        ):
            load_config_manifest.load_config_manifest(manifest_path=manifest_path)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
