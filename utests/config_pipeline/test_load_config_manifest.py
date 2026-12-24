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


def _make_config_dir(
    *,
    test_case: unittest.TestCase,
    manifest_text: str | None,
) -> Path:
    """Create a temporary config directory; write `_manifest.toml` iff `manifest_text` is set."""
    config_dir = make_configs.make_temporary_dir(test_case=test_case)
    if manifest_text is not None:
        (config_dir / config_manifest.MANIFEST_FILENAME).write_text(manifest_text)
    return config_dir


##
## === TEST SUITE
##


class TestLoadConfigManifest_Required(unittest.TestCase):

    def test_missing_file_raises(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text=None,
        )
        with self.assertRaisesRegex(
            FileNotFoundError,
            "file not found",
        ):
            load_config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_smallest_manifest_loads(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text=TMUX_MANIFEST,
        )
        manifest = load_config_manifest.load_config_manifest(
            config_dir=config_dir,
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
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "  "\n[[install]]\npackage = "x"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`name` must not be empty",
        ):
            load_config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_no_install_raises(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "Tmux"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            r"at least one `\[\[install\]\]`",
        ):
            load_config_manifest.load_config_manifest(
                config_dir=config_dir,
            )


class TestLoadConfigManifest_Install(unittest.TestCase):

    def test_package_install_requires_package(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nwhen = { package_manager = "brew" }\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "must set `package`",
        ):
            load_config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_config_only_forbids_package(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nkind = "config-only"\npackage = "x"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "must not set `package`",
        ):
            load_config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_config_only_without_package_parses(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nkind = "config-only"\n',
        )
        manifest = load_config_manifest.load_config_manifest(
            config_dir=config_dir,
        )
        self.assertEqual(
            manifest.install_options[0].kind,
            config_manifest.InstallKind.CONFIG_ONLY,
        )

    def test_unknown_kind_raises(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nkind = "brew-cask"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`install.kind` must be one of",
        ):
            load_config_manifest.load_config_manifest(
                config_dir=config_dir,
            )


class TestLoadConfigManifest_When(unittest.TestCase):

    def test_unknown_when_key_raises(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nwhen = { platform_tag = "macos", arch = "arm64" }\npackage = "x"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`when` keys must be from",
        ):
            load_config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_allowed_when_keys_parse(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nwhen = { platform_tag = "macos", package_manager = "brew" }\npackage = "x"\n',
        )
        manifest = load_config_manifest.load_config_manifest(
            config_dir=config_dir,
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
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nkind = "config-only"\n[[link]]\nsource = "f"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`link.target` is required",
        ):
            load_config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_bad_link_mode_raises(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nkind = "config-only"\n[[link]]\nsource = "f"\ntarget = "~/.f"\nmode = "hardlink"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`link.mode` must be one of",
        ):
            load_config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_valid_link_parses(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "X"\n[[install]]\nkind = "config-only"\n[[link]]\nsource = "f"\ntarget = "~/.f"\nmode = "link"\n',
        )
        manifest = load_config_manifest.load_config_manifest(
            config_dir=config_dir,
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
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "Conky"\ndependencies = ["lua", "zathura"]\n[[install]]\npackage = "conky"\n',
        )
        manifest = load_config_manifest.load_config_manifest(
            config_dir=config_dir,
        )
        self.assertEqual(
            manifest.dependencies,
            ("lua", "zathura"),
        )

    def test_mixed_dependency_types_raise(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "X"\ndependencies = ["lua", 1]\n[[install]]\npackage = "x"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`dependencies` must contain only strings",
        ):
            load_config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_alternatives_must_be_string(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "X"\nalternatives = 3\n[[install]]\npackage = "x"\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "`alternatives` must be a string",
        ):
            load_config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_invalid_toml_raises(
        self,
    ) -> None:
        config_dir = _make_config_dir(
            test_case=self,
            manifest_text='name = "X\n[[install]]\n',
        )
        with self.assertRaisesRegex(
            ValueError,
            "not valid TOML",
        ):
            load_config_manifest.load_config_manifest(
                config_dir=config_dir,
            )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
