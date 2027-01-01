## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

from pathlib import Path

## local
from system_configs.config_pipeline import load_system_profile
from utests.config_pipeline import make_configs

##
## === HELPERS
##


def _write_profile(
    *,
    test_case: unittest.TestCase,
    profile_text: str,
) -> Path:
    profile_path = make_configs.make_temporary_dir(test_case=test_case) / "profile.toml"
    profile_path.write_text(profile_text)
    return profile_path


##
## === TEST SUITE
##


class TestLoadSystemProfile_Fields(unittest.TestCase):

    def test_full_profile_parses(
        self,
    ) -> None:
        profile_path = _write_profile(
            test_case=self,
            profile_text="""
shell = "zsh"
platforms = ["linux", "arch"]
set_login_shell = false
tools = ["tmux", "ghostty"]
package_managers = ["brew"]
prefer_package_managers = ["cargo"]
exclude_package_managers = ["dnf"]
""",
        )
        profile = load_system_profile.load_system_profile(profile_path=profile_path)
        self.assertEqual(profile.shell, "zsh")
        self.assertEqual(profile.platform_tags, ("linux", "arch"))
        self.assertFalse(profile.set_login_shell)
        self.assertEqual(profile.tools, ("tmux", "ghostty"))
        self.assertEqual(profile.package_managers, ("brew", ))
        self.assertEqual(profile.prefer_package_managers, ("cargo", ))
        self.assertEqual(profile.exclude_package_managers, ("dnf", ))

    def test_missing_fields_default_empty(
        self,
    ) -> None:
        profile_path = _write_profile(
            test_case=self,
            profile_text="tools = [\"tmux\"]\n",
        )
        profile = load_system_profile.load_system_profile(profile_path=profile_path)
        self.assertEqual(profile.editors, ())
        self.assertEqual(profile.package_managers, ())
        self.assertIsNone(profile.shell)
        self.assertTrue(profile.set_login_shell)


class TestLoadSystemProfile_Packages(unittest.TestCase):

    def test_packages_are_kept_by_package_manager(
        self,
    ) -> None:
        profile_path = _write_profile(
            test_case=self,
            profile_text='[packages]\npacman = ["lua", "xdotool"]\naur = ["foo-bin"]\n',
        )
        profile = load_system_profile.load_system_profile(profile_path=profile_path)
        self.assertEqual(
            profile.packages,
            {
                "pacman": ("lua", "xdotool"),
                "aur": ("foo-bin", ),
            },
        )

    def test_unknown_package_manager_raises(
        self,
    ) -> None:
        profile_path = _write_profile(
            test_case=self,
            profile_text='[packages]\npacmann = ["lua"]\n',
        )
        with self.assertRaisesRegex(ValueError, "`packages` keys must be from .* got `pacmann`"):
            load_system_profile.load_system_profile(profile_path=profile_path)

    def test_excluded_package_manager_raises(
        self,
    ) -> None:
        profile_path = _write_profile(
            test_case=self,
            profile_text='exclude_package_managers = ["aur"]\n[packages]\naur = ["foo-bin"]\n',
        )
        with self.assertRaisesRegex(ValueError, "`aur`, which the profile excludes"):
            load_system_profile.load_system_profile(profile_path=profile_path)


class TestLoadSystemProfile_Errors(unittest.TestCase):

    def test_non_list_field_raises(
        self,
    ) -> None:
        profile_path = _write_profile(
            test_case=self,
            profile_text='tools = "tmux"\n',
        )
        with self.assertRaisesRegex(ValueError, "`tools` must be a list"):
            load_system_profile.load_system_profile(profile_path=profile_path)

    def test_non_string_item_raises(
        self,
    ) -> None:
        profile_path = _write_profile(
            test_case=self,
            profile_text="tools = [1, 2]\n",
        )
        with self.assertRaisesRegex(ValueError, "`tools` must contain only strings"):
            load_system_profile.load_system_profile(profile_path=profile_path)

    def test_invalid_toml_raises(
        self,
    ) -> None:
        profile_path = _write_profile(
            test_case=self,
            profile_text="tools = [",
        )
        with self.assertRaisesRegex(ValueError, "not valid TOML"):
            load_system_profile.load_system_profile(profile_path=profile_path)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
