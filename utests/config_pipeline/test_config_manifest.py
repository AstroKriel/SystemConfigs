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
from system_configs.config_pipeline import config_problems

##
## === FIXTURES
##

VALID_MINIMAL = """
name = "Tmux"
[[install]]
when = { package_manager = "brew" }
package = "tmux"
"""


def _make_config_dir(
    *,
    test_case: unittest.TestCase,
    body: str | None,
) -> Path:
    """Create a temporary config directory; write `_manifest.toml` iff `body` is set."""
    temporary_dir = tempfile.TemporaryDirectory()
    test_case.addCleanup(temporary_dir.cleanup)
    config_dir = Path(temporary_dir.name)
    if body is not None:
        (config_dir / config_manifest.MANIFEST_FILENAME).write_text(body)
    return config_dir


##
## === TEST SUITE
##


class TestConfigManifest_Required(unittest.TestCase):

    def test_missing_file_raises_missing_error(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body=None,
        )
        with self.assertRaises(
            config_problems.ConfigManifestMissingError,
        ):
            config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_minimal_spec_parses(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body=VALID_MINIMAL,
        )
        manifest = config_manifest.load_config_manifest(
            config_dir=config_dir,
        )
        self.assertEqual(
            manifest.name,
            "Tmux",
        )
        self.assertEqual(
            len(manifest.installs),
            1,
        )

    def test_blank_name_raises_schema_error(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "  "\n[[install]]\npackage = "x"\n',
        )
        with self.assertRaises(
            config_problems.ConfigManifestSchemaError,
        ):
            config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_no_install_raises_schema_error(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "Tmux"\n',
        )
        with self.assertRaises(
            config_problems.ConfigManifestSchemaError,
        ):
            config_manifest.load_config_manifest(
                config_dir=config_dir,
            )


class TestConfigManifest_Install(unittest.TestCase):

    def test_package_install_requires_package(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "X"\n[[install]]\nwhen = { package_manager = "brew" }\n',
        )
        with self.assertRaises(
            config_problems.ConfigManifestSchemaError,
        ):
            config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_config_only_forbids_package(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "X"\n[[install]]\nkind = "config-only"\npackage = "x"\n',
        )
        with self.assertRaises(
            config_problems.ConfigManifestSchemaError,
        ):
            config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_config_only_without_pkg_parses(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "X"\n[[install]]\nkind = "config-only"\n',
        )
        manifest = config_manifest.load_config_manifest(
            config_dir=config_dir,
        )
        self.assertEqual(
            manifest.installs[0].kind,
            "config-only",
        )

    def test_unknown_kind_raises_schema_error(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "X"\n[[install]]\nkind = "brew-cask"\n',
        )
        with self.assertRaises(
            config_problems.ConfigManifestSchemaError,
        ):
            config_manifest.load_config_manifest(
                config_dir=config_dir,
            )


class TestConfigManifest_When(unittest.TestCase):

    def test_unknown_when_key_raises_schema_error(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "X"\n[[install]]\nwhen = { platform_tag = "macos", arch = "arm64" }\npackage = "x"\n',
        )
        with self.assertRaises(
            config_problems.ConfigManifestSchemaError,
        ):
            config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_allowed_when_keys_parse(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "X"\n[[install]]\nwhen = { platform_tag = "macos", package_manager = "brew" }\npackage = "x"\n',
        )
        manifest = config_manifest.load_config_manifest(
            config_dir=config_dir,
        )
        self.assertEqual(
            manifest.installs[0].when,
            config_manifest.When(platform_tag="macos", package_manager="brew"),
        )


class TestConfigManifest_Link(unittest.TestCase):

    def test_link_missing_field_raises_schema_error(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "X"\n[[install]]\nkind = "config-only"\n[[link]]\nsource = "f"\n',
        )
        with self.assertRaises(
            config_problems.ConfigManifestSchemaError,
        ):
            config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_bad_link_mode_raises_schema_error(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "X"\n[[install]]\nkind = "config-only"\n[[link]]\nsource = "f"\ntarget = "~/.f"\nmode = "hardlink"\n',
        )
        with self.assertRaises(
            config_problems.ConfigManifestSchemaError,
        ):
            config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_valid_link_parses(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "X"\n[[install]]\nkind = "config-only"\n[[link]]\nsource = "f"\ntarget = "~/.f"\nmode = "link"\n',
        )
        manifest = config_manifest.load_config_manifest(
            config_dir=config_dir,
        )
        self.assertEqual(
            manifest.links[0],
            config_manifest.ConfigLink(when=None, source="f", target="~/.f", mode="link"),
        )


class TestConfigManifest_Misc(unittest.TestCase):

    def test_needs_kept_raw(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "Conky"\ndependencies = ["lua", "zathura"]\n[[install]]\npackage = "conky"\n',
        )
        manifest = config_manifest.load_config_manifest(
            config_dir=config_dir,
        )
        self.assertEqual(
            manifest.dependencies,
            ("lua", "zathura"),
        )

    def test_needs_mixed_types_raise_schema_error(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "X"\ndependencies = ["lua", 1]\n[[install]]\npackage = "x"\n',
        )
        with self.assertRaises(
            config_problems.ConfigManifestSchemaError,
        ):
            config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_group_must_be_string(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "X"\nalternatives = 3\n[[install]]\npackage = "x"\n',
        )
        with self.assertRaises(
            config_problems.ConfigManifestSchemaError,
        ):
            config_manifest.load_config_manifest(
                config_dir=config_dir,
            )

    def test_invalid_toml_raises_typed_schema_error(
        self,
    ):
        config_dir = _make_config_dir(
            test_case=self,
            body='name = "X\n[[install]]\n',
        )
        with self.assertRaises(
            config_problems.ConfigManifestSchemaError,
        ):
            config_manifest.load_config_manifest(
                config_dir=config_dir,
            )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
