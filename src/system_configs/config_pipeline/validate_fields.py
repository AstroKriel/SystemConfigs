## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from enum import Enum
from typing import TypeVar, cast

##
## === TYPE ALIASES
##

EnumType = TypeVar("EnumType", bound=Enum)

##
## === CHECK VALUES
##


def ensure_non_empty_text(
    value: str,
    *,
    param_name: str,
) -> None:
    """Raise unless `value` has at least one non-space character."""
    value_is_blank = value.strip() == ""
    if value_is_blank:
        raise ValueError(f"`{param_name}` must not be empty.")


def ensure_known_keys(
    table: dict[str, object],
    *,
    known_keys: tuple[str, ...],
    param_name: str,
) -> None:
    """Raise if a table has a key that is not in `known_keys`, such as a misspelt one."""
    unknown_keys = [_key for _key in table if _key not in known_keys]
    unknown_keys_were_found = len(unknown_keys) > 0
    if unknown_keys_were_found:
        joined_unknown_keys = ", ".join(f"`{_key}`" for _key in unknown_keys)
        joined_known_keys = ", ".join(f"`{_key}`" for _key in known_keys)
        raise ValueError(
            f"`{param_name}` keys must be from {{{joined_known_keys}}}; got {joined_unknown_keys}.",
        )


##
## === RESOLVE RAW VALUES
## for values straight out of TOML or JSON, where the type is not known yet.
##


def as_text(
    value: object,
    *,
    param_name: str,
) -> str:
    """Return a raw value as a string; raise if it is anything else, or missing."""
    if value is None:
        raise ValueError(f"`{param_name}` is required.")
    if not isinstance(value, str):
        raise TypeError(f"`{param_name}` must be a string; got `{type(value).__name__}`.")
    return value


def as_optional_text(
    value: object,
    *,
    param_name: str,
) -> str | None:
    """Return a raw value as a string, or `None` when it is not set."""
    if value is None:
        return None
    return as_text(
        value,
        param_name=param_name,
    )


def as_bool(
    value: object,
    *,
    param_name: str,
) -> bool:
    """Return a raw value as a boolean; raise if it is anything else."""
    if not isinstance(value, bool):
        raise TypeError(f"`{param_name}` must be a boolean; got `{type(value).__name__}`.")
    return value


def as_table(
    value: object,
    *,
    param_name: str,
) -> dict[str, object]:
    """Return a raw value as a table; raise if it is anything else."""
    if not isinstance(value, dict):
        raise TypeError(f"`{param_name}` must be a table; got `{type(value).__name__}`.")
    return cast(dict[str, object], value)


def as_tables(
    value: object,
    *,
    param_name: str,
) -> tuple[dict[str, object], ...]:
    """Return a raw value as a tuple of tables; raise if it is not a list of them."""
    if not isinstance(value, list):
        raise TypeError(f"`{param_name}` must be a list of tables; got `{type(value).__name__}`.")
    return tuple(as_table(
        _item,
        param_name=param_name,
    ) for _item in cast(list[object], value))


def as_texts(
    value: object,
    *,
    param_name: str,
) -> tuple[str, ...]:
    """Return a raw value as a tuple of strings; raise if it is not a list of them."""
    if not isinstance(value, list):
        raise TypeError(f"`{param_name}` must be a list of strings; got `{type(value).__name__}`.")
    items = cast(list[object], value)
    items_are_text = all(isinstance(_item, str) for _item in items)
    if not items_are_text:
        raise TypeError(f"`{param_name}` must contain only strings.")
    return tuple(
        cast(
            list[str],
            items,
        ),
    )


def as_enum_member(
    value: object,
    *,
    enum_type: type[EnumType],
    param_name: str,
) -> EnumType:
    """Return the member of `enum_type` that holds `value`; raise if there is none."""
    for member in enum_type:
        if member.value == value:
            return member
    options = ", ".join(f"`{_member.value}`" for _member in enum_type)
    raise ValueError(f"`{param_name}` must be one of {{{options}}}; got `{value}`.")


## } MODULE
