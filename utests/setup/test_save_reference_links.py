## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

## local
from scripts.setup import save_reference_links

##
## === TEST SUITE
##


class TestReferenceLinks_Setup(unittest.TestCase):

    def test_setup_scripts_still_make_the_saved_links(
        self,
    ) -> None:
        for profile_name in save_reference_links.PROFILE_NAMES:
            with self.subTest(profile_name=profile_name):
                self.assertEqual(
                    save_reference_links.collect_links(profile_name=profile_name),
                    save_reference_links.load_reference_links(profile_name=profile_name),
                    "if the change is meant, run `uv run -m scripts.setup.save_reference_links`",
                )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
