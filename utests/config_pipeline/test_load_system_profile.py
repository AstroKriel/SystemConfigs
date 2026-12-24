## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import tempfile
import unittest
from pathlib import Path

## local
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import load_system_profile

##
## === HELPERS
##


def _write_profile(
    *,
    test_case: unittest.TestCase,
    body: str,
) -> Path:
    temporary_dir = tempfile.TemporaryDirectory()
    test_case.addCleanup(temporary_dir.cleanup)
    profile_path = Path(temporary_dir.name) / "profile.toml"
    profile_path.write_text(body)
    return profile_path


##
## === TEST SUITE
##


class TestLoadSystemProfile_Happy(unittest.TestCase):

    def test_full_profile_parses(
        self,
    ):
        profile_path = _write_profile(
            test_case=self,
            body="""
tools = ["tmux", "ghostty"]
package_managers = ["brew"]
prefer_package_managers = ["cargo"]
exclude_package_managers = ["dnf"]
""",
        )
        profile = load_system_profile.load_system_profile(profile_path=profile_path)
        self.assertEqual(profile.tools, ("tmux", "ghostty"))
        self.assertEqual(profile.package_managers, ("brew",))
        self.assertEqual(profile.prefer_package_managers, ("cargo",))
        self.assertEqual(profile.exclude_package_managers, ("dnf",))

    def test_missing_fields_default_empty(
        self,
    ):
        profile_path = _write_profile(
            test_case=self,
            body="tools = [\"tmux\"]\n",
        )
        profile = load_system_profile.load_system_profile(profile_path=profile_path)
        self.assertEqual(profile.editors, ())
        self.assertEqual(profile.package_managers, ())


class TestLoadSystemProfile_Errors(unittest.TestCase):

    def test_non_list_field_raises(
        self,
    ):
        profile_path = _write_profile(
            test_case=self,
            body='tools = "tmux"\n',
        )
        with self.assertRaises(config_problems.SystemProfileError):
            load_system_profile.load_system_profile(profile_path=profile_path)

    def test_non_string_item_raises(
        self,
    ):
        profile_path = _write_profile(
            test_case=self,
            body="tools = [1, 2]\n",
        )
        with self.assertRaises(config_problems.SystemProfileError):
            load_system_profile.load_system_profile(profile_path=profile_path)

    def test_invalid_toml_raises(
        self,
    ):
        profile_path = _write_profile(
            test_case=self,
            body="tools = [",
        )
        with self.assertRaises(config_problems.SystemProfileError):
            load_system_profile.load_system_profile(profile_path=profile_path)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
