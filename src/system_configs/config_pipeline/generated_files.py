## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import json

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import cast

## local
from system_configs.config_pipeline import merge_jsonc_files

##
## === DATA TYPES
##


class FileState(str, Enum):
    """How a generated file on disk compares with what its source files give now."""

    UP_TO_DATE = "up to date"
    OUTDATED = "outdated"
    CHANGED_OUTSIDE = "changed outside"


@dataclass(frozen=True)
class ComparedFile:
    """
    A generated file, and how it compares with its source files.

    `CHANGED_OUTSIDE` is a file that something other than this repo wrote to, such as an editor that
    saves its own settings. Writing it again would lose those changes, so it is left alone.

    Fields
    ---
    - `new_text`:
        What the source files give now.

    - `differences`:
        One line for each setting that differs from the source files, for a file changed outside.
    """

    config_name: str
    source_dir: Path
    output_path: Path
    new_text: str
    file_state: FileState
    differences: tuple[str, ...] = ()


##
## === COMPARE
##


def compare_file(
    *,
    config_name: str,
    source_dir: Path,
    output_path: Path,
    written_text: str | None,
) -> ComparedFile:
    """
    Compare a generated file with its source files; `written_text` is what this repo last wrote to it.

    A file is only outdated when it still holds `written_text`. Without a record of that, as after the
    older setup scripts, any difference counts as changed outside.
    """
    new_text = merge_jsonc_files.merge_jsonc_files(source_dir=source_dir)
    differences: tuple[str, ...] = ()
    file_exists = output_path.is_file()
    if not file_exists:
        file_state = FileState.OUTDATED
    else:
        current_text = output_path.read_text(encoding="utf-8")
        differences = _find_differences(
            current_text=current_text,
            new_text=new_text,
        )
        content_matches = len(differences) == 0
        if content_matches:
            file_state = FileState.UP_TO_DATE
        elif current_text == written_text:
            file_state = FileState.OUTDATED
        else:
            file_state = FileState.CHANGED_OUTSIDE
    return ComparedFile(
        config_name=config_name,
        source_dir=source_dir,
        output_path=output_path,
        new_text=new_text,
        file_state=file_state,
        differences=differences,
    )


def _find_differences(
    *,
    current_text: str,
    new_text: str,
) -> tuple[str, ...]:
    """Return a line for each setting that differs; how the file is laid out does not count."""
    try:
        current_content = merge_jsonc_files.parse_jsonc(jsonc_text=current_text)
    except json.JSONDecodeError as error:
        return (f"the file is not valid JSON: {error}", )
    new_content = merge_jsonc_files.parse_jsonc(jsonc_text=new_text)
    return tuple(
        _describe_differences(
            setting_name="",
            current_value=current_content,
            new_value=new_content,
        ),
    )


def _describe_differences(
    *,
    setting_name: str,
    current_value: object,
    new_value: object,
) -> list[str]:
    if current_value == new_value:
        return []
    both_are_objects = isinstance(current_value, dict) and isinstance(new_value, dict)
    if not both_are_objects:
        ## a list has no names to tell its items apart by, so it is compared as a whole.
        shown_name = setting_name or "the whole file"
        if isinstance(current_value, list):
            return [f"{shown_name}: the list differs from the source files"]
        return [
            f"{shown_name}: {json.dumps(current_value)} in the file, {json.dumps(new_value)} in the source files",
        ]
    current_settings = cast(dict[str, object], current_value)
    new_settings = cast(dict[str, object], new_value)
    descriptions: list[str] = []
    for key in sorted({*current_settings, *new_settings}):
        nested_name = f"{setting_name}.{key}".removeprefix(".")
        if key not in new_settings:
            descriptions.append(f"{nested_name}: only in the file, as {json.dumps(current_settings[key])}")
        elif key not in current_settings:
            descriptions.append(
                f"{nested_name}: only in the source files, as {json.dumps(new_settings[key])}",
            )
        else:
            descriptions.extend(
                _describe_differences(
                    setting_name=nested_name,
                    current_value=current_settings[key],
                    new_value=new_settings[key],
                ),
            )
    return descriptions


##
## === RECORD
##


def load_written_texts(
    *,
    record_path: Path,
) -> dict[str, str]:
    """Return what this repo last wrote to each generated file, by full path; empty when nothing is recorded."""
    record_exists = record_path.exists()
    if not record_exists:
        return {}
    try:
        return cast(dict[str, str], json.loads(record_path.read_text(encoding="utf-8")))
    except json.JSONDecodeError as error:
        raise ValueError(f"record of generated files can't be read: {record_path}.") from error


def save_written_text(
    *,
    output_path: Path,
    text: str,
    record_path: Path,
) -> None:
    """Record what a generated file holds; the record is swapped in, so it is never half written."""
    written_texts = load_written_texts(record_path=record_path)
    text_is_recorded = written_texts.get(str(output_path)) == text
    if text_is_recorded:
        return
    written_texts[str(output_path)] = text
    record_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    new_record_path = record_path.with_name(f"{record_path.name}.new")
    new_record_path.write_text(
        json.dumps(
            written_texts,
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )
    new_record_path.replace(record_path)


## } MODULE
