## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import json
import re

from pathlib import Path
from typing import cast

##
## === CONSTANTS
## a string comes first in each pattern, so that `//` in a web address is not taken for a comment.
##

_STRING_PATTERN = r'"(?:\\.|[^"\\])*"'
_COMMENT_PATTERN = re.compile(_STRING_PATTERN + r"|/\*.*?\*/|//[^\n]*", re.DOTALL)
_TRAILING_COMMA_PATTERN = re.compile(_STRING_PATTERN + r"|,(?=\s*[}\]])", re.DOTALL)

##
## === MERGE
##


def merge_jsonc_files(
    *,
    source_dir: Path,
) -> str:
    """
    Merge the `*.jsonc` files of a folder, in order of name, and return the text of one JSON file.

    Files that hold objects are merged, where a later file wins; files that hold arrays are joined.
    A folder that mixes the two raises a `ValueError`.
    """
    file_paths = sorted(source_dir.glob("*.jsonc"))
    contents = [_load_jsonc_file(file_path=_file_path) for _file_path in file_paths]
    files_were_found = len(contents) > 0
    if not files_were_found:
        raise ValueError(f"no `.jsonc` files found in {source_dir}.")
    merged_object: dict[str, object] = {}
    merged_array: list[object] = []
    for content in contents:
        if isinstance(content, dict):
            merged_object.update(content)
        else:
            merged_array.extend(content)
    all_are_objects = all(isinstance(_content, dict) for _content in contents)
    all_are_arrays = all(isinstance(_content, list) for _content in contents)
    if all_are_objects:
        return json.dumps(merged_object, indent=2)
    elif all_are_arrays:
        return json.dumps(merged_array, indent=2)
    else:
        raise ValueError(f"files must all hold objects or all hold arrays; got a mix in {source_dir}.")


def parse_jsonc(
    *,
    jsonc_text: str,
) -> object:
    """Return the content of JSON that may have comments and trailing commas."""
    json_text = _COMMENT_PATTERN.sub(
        _keep_string,
        jsonc_text,
    )
    json_text = _TRAILING_COMMA_PATTERN.sub(
        _keep_string,
        json_text,
    )
    return cast(object, json.loads(json_text))


def _load_jsonc_file(
    *,
    file_path: Path,
) -> dict[str, object] | list[object]:
    try:
        content = parse_jsonc(jsonc_text=file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"file is not valid JSON: {file_path}: {error}.") from error
    if isinstance(content, dict):
        return cast(dict[str, object], content)
    elif isinstance(content, list):
        return cast(list[object], content)
    else:
        raise ValueError(f"file must hold an object or an array: {file_path}.")


def _keep_string(
    match: re.Match[str],
) -> str:
    """Return a matched string as it is, and nothing for a matched comment or comma."""
    matched_text = match.group()
    if matched_text.startswith('"'):
        return matched_text
    else:
        return ""


## } MODULE
