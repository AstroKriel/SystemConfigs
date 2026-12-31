## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import tomllib

from pathlib import Path
from typing import cast

##
## === LOAD
##


def load_toml_file(
    *,
    file_path: Path,
) -> dict[str, object]:
    """Read one TOML file; every way of failing raises an error that names the file."""
    file_exists = file_path.is_file()
    if not file_exists:
        raise FileNotFoundError(f"file not found: {file_path}.")
    try:
        text = file_path.read_text(encoding="utf-8")
    except OSError as error:
        raise RuntimeError(f"file could not be read: {file_path}.") from error
    except UnicodeDecodeError as error:
        raise ValueError(f"file is not valid UTF-8: {file_path}.") from error
    try:
        raw_table = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"file is not valid TOML: {file_path}.") from error
    return cast(dict[str, object], raw_table)


## } MODULE
