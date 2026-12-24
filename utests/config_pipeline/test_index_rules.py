## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

## local
from system_configs.config_pipeline import index_rules
from utests.config_pipeline import make_configs

##
## === TEST SUITE
##


class TestIndexRules_Entries(unittest.TestCase):

    def test_title_and_first_lines_are_listed_in_order_of_path(
        self,
    ) -> None:
        source_dir = make_configs.make_temporary_dir(test_case=self)
        (source_dir / "code").mkdir()
        (source_dir / "writing.md").write_text("no title here\n")
        (source_dir / "code/bash.md").write_text("# Bash\n\nHow to write\nscripts.\n\n---\n\nNot this.\n")
        (source_dir / "README.md").write_text("# Old index\n")
        text = index_rules.index_rules(
            source_dir=source_dir,
            shown_rules_dir="~/repo/rules",
            shown_repo_dir="~/repo",
        )
        _, entries = text.split("---\n\n")
        self.assertEqual(
            entries,
            "## [`code/bash.md`](code/bash.md): Bash\n\nHow to write scripts.\n\n## [`writing.md`](writing.md)\n\n\n",
        )
        self.assertIn("the canonical source is `~/repo/rules/`", text)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
