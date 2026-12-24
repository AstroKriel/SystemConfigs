## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

## local
from system_configs.config_pipeline import package_managers

##
## === TEST SUITE
##


class TestPackageManagers_Candidates(unittest.TestCase):

    def test_single_platform_returns_its_candidates(
        self,
    ) -> None:
        self.assertEqual(
            package_managers.get_candidate_package_managers(platform_tags=("arch-x11",)),
            ("pacman", "aur"),
        )

    def test_multiple_platforms_union_in_first_seen_order(
        self,
    ) -> None:
        self.assertEqual(
            package_managers.get_candidate_package_managers(platform_tags=("macos", "arch-x11")),
            ("brew", "pacman", "aur"),
        )

    def test_unknown_platform_contributes_nothing(
        self,
    ) -> None:
        self.assertEqual(
            package_managers.get_candidate_package_managers(platform_tags=("hpc",)),
            (),
        )

    def test_no_platform_tags_returns_empty(
        self,
    ) -> None:
        self.assertEqual(
            package_managers.get_candidate_package_managers(platform_tags=()),
            (),
        )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
