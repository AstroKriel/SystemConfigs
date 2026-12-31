## { SCRIPT

##
## === DEPENDENCIES
##

## stdlib
import argparse

from pathlib import Path
from typing import cast
## local
from scripts.setup._extras import (
    arch_x11,
    hpc,
    macos,
    pc,
)
from scripts.setup._extras.config import ExtraConfig
from system_configs import load_profiles
from system_configs import log_messages, apply_shell_actions

##
## === EXTRA REGISTRY
##

SCRIPT_NAME = Path(__file__).name

LOG_MESSAGE = log_messages.make_logger_fn(SCRIPT_NAME)

EXTRAS: dict[str, ExtraConfig] = {
    **macos.EXTRAS,
    **arch_x11.EXTRAS,
    **hpc.EXTRAS,
    **pc.EXTRAS,
}

##
## === EXTRA HELPERS
##


def setup_extra(
    *,
    extra: ExtraConfig,
    dry_run: bool,
    platform_tags: tuple[str, ...] | None = None,
) -> None:
    """Symlink one extra config file if the active profile satisfies its requirements."""
    if platform_tags is not None:
        missing = sorted(set(extra.required_platforms) - set(platform_tags))
        if missing:
            LOG_MESSAGE(f"Skipping {extra.name}; missing profile platform tag(s): {', '.join(missing)}")
            return
    apply_shell_actions.ensure_dir_exists(
        directory=extra.target_path.parent,
        logger_fn=LOG_MESSAGE,
        dry_run=dry_run,
        requires_sudo=extra.requires_sudo,
    )
    apply_shell_actions.create_symlink(
        source_path=extra.source_path,
        target_path=extra.target_path,
        logger_fn=LOG_MESSAGE,
        dry_run=dry_run,
        requires_sudo=extra.requires_sudo,
    )


def get_selected_extras(
    *,
    extra_keys: tuple[str, ...] | None,
) -> dict[str, ExtraConfig]:
    """Return extra configs selected by the active system profile."""
    if extra_keys is None:
        return EXTRAS
    unknown_extra_keys = sorted(set(extra_keys) - set(EXTRAS))
    if unknown_extra_keys:
        raise KeyError(f"Unknown `--which` extra(s): {', '.join(unknown_extra_keys)}")
    return {extra_key: EXTRAS[extra_key] for extra_key in extra_keys}


def resolve_selected_extras(
    *,
    subscribed_extra_keys: tuple[str, ...],
    requested_extra_keys: tuple[str, ...],
    include_all: bool,
) -> tuple[str, ...]:
    if include_all:
        return subscribed_extra_keys
    get_selected_extras(extra_keys=requested_extra_keys)
    unsubscribed_extra_keys = sorted(set(requested_extra_keys) - set(subscribed_extra_keys))
    if unsubscribed_extra_keys:
        raise KeyError(
            "Requested `--which` extra(s) are not subscribed in `this-system.toml`: "
            f"{', '.join(unsubscribed_extra_keys)}",
        )
    return requested_extra_keys


##
## === PROGRAM MAIN
##


def remove_symlinks(
    *,
    dry_run: bool,
    extra_keys: tuple[str, ...] | None = None,
) -> None:
    log_messages.configure_logger(write_to_file=not dry_run)
    LOG_MESSAGE(
        log_messages.format_dry_run(
            message="Started removing extra config symlinks",
            dry_run=dry_run,
        ),
    )
    selected_extra_configs = get_selected_extras(extra_keys=extra_keys)
    for extra in selected_extra_configs.values():
        apply_shell_actions.remove_symlink(
            target_path=extra.target_path,
            logger_fn=LOG_MESSAGE,
            dry_run=dry_run,
            requires_sudo=extra.requires_sudo,
        )
    LOG_MESSAGE(
        log_messages.format_dry_run(
            message="Finished removing extra config symlinks",
            dry_run=dry_run,
        ),
    )


def run(
    *,
    dry_run: bool,
    extra_keys: tuple[str, ...] | None = None,
    platform_tags: tuple[str, ...] | None = None,
) -> None:
    log_messages.configure_logger(write_to_file=not dry_run)
    LOG_MESSAGE(
        log_messages.format_dry_run(
            message="Started setting up extra configs",
            dry_run=dry_run,
        ),
    )
    selected_extra_configs = get_selected_extras(extra_keys=extra_keys)
    for extra in selected_extra_configs.values():
        setup_extra(
            extra=extra,
            dry_run=dry_run,
            platform_tags=platform_tags,
        )
    LOG_MESSAGE(
        log_messages.format_dry_run(
            message="Finished setting up extra configs",
            dry_run=dry_run,
        ),
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Symlink optional extra config files.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print actions without applying them",
    )
    parser.add_argument(
        "--remove",
        action="store_true",
        help="Remove symlinks instead of creating them",
    )
    parser.add_argument(
        "--which",
        action="append",
        choices=sorted(EXTRAS),
        default=[],
        metavar="EXTRA",
        help="Target one subscribed extra. Can be passed multiple times",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Target all subscribed extras from `this-system.toml`",
    )
    args = parser.parse_args()
    include_all = cast(bool, args.all)
    requested_extra_keys = tuple(
        cast(
            list[str],
            args.which,
        ),
    )
    dry_run = cast(bool, args.dry_run)
    remove = cast(bool, args.remove)
    if include_all and requested_extra_keys:
        parser.error("`--all` cannot be combined with `--which`")
    if not include_all and not requested_extra_keys:
        parser.error("pass `--all` or at least one `--which`")
    profile = load_profiles.load_profile(required=True)
    if profile is None:
        parser.error("`this-system.toml` is required")
    extra_keys = resolve_selected_extras(
        subscribed_extra_keys=profile.extras,
        requested_extra_keys=requested_extra_keys,
        include_all=include_all,
    )
    if remove:
        remove_symlinks(
            dry_run=dry_run,
            extra_keys=extra_keys,
        )
    else:
        run(
            dry_run=dry_run,
            extra_keys=extra_keys,
            platform_tags=profile.platforms,
        )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    main()

## } SCRIPT
