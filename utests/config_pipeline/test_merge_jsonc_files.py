## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import json
import unittest

from pathlib import Path

## local
from system_configs.config_pipeline import merge_jsonc_files
from utests.config_pipeline import make_configs

##
## === HELPERS
##


def _merge_texts(
    *,
    test_case: unittest.TestCase,
    texts: dict[str, str],
) -> object:
    source_dir: Path = make_configs.make_temporary_dir(test_case=test_case)
    for file_name, text in texts.items():
        (source_dir / file_name).write_text(text)
    return json.loads(merge_jsonc_files.merge_jsonc_files(source_dir=source_dir))


##
## === TEST SUITE
##


class TestMergeJsoncFiles_Merge(unittest.TestCase):

    def test_later_object_wins(
        self,
    ) -> None:
        merged = _merge_texts(
            test_case=self,
            texts={
                "b.jsonc": '{"size": 2}',
                "a.jsonc": '{"size": 1, "theme": "dark"}',
            },
        )
        self.assertEqual(merged, {"size": 2, "theme": "dark"})

    def test_arrays_are_joined_in_order_of_name(
        self,
    ) -> None:
        merged = _merge_texts(
            test_case=self,
            texts={
                "b.jsonc": "[2]",
                "a.jsonc": "[1]",
            },
        )
        self.assertEqual(merged, [1, 2])

    def test_comments_and_trailing_commas_are_removed_but_strings_are_kept(
        self,
    ) -> None:
        merged = _merge_texts(
            test_case=self,
            texts={"a.jsonc": '{\n  // note\n  "url": "https://x.org/*a*/", /* note */\n  "text": "a,]",\n}'},
        )
        self.assertEqual(merged, {"url": "https://x.org/*a*/", "text": "a,]"})


class TestMergeJsoncFiles_Problems(unittest.TestCase):

    def test_bad_folders_are_rejected(
        self,
    ) -> None:
        bad_texts: dict[str, dict[str, str]] = {
            "empty folder": {},
            "mix": {
                "a.jsonc": "{}",
                "b.jsonc": "[]",
            },
            "invalid JSON": {
                "a.jsonc": "{",
            },
            "neither": {
                "a.jsonc": "1",
            },
        }
        for reason, texts in bad_texts.items():
            with self.subTest(reason=reason), self.assertRaises(ValueError):
                _merge_texts(
                    test_case=self,
                    texts=texts,
                )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
