## { SCRIPT

##
## === DEPENDENCIES
##

## stdlib
import argparse
from pathlib import Path
from typing import cast

## local
from local_helpers import apply_shell_actions, log_messages
from local_helpers import project_dirs

##
## === CONFIG
##

SCRIPT_NAME = Path(__file__).name
RULES_DIR = project_dirs.SOURCES.rules
TARGET_DIR = project_dirs.TARGETS.rules

LOG_MESSAGE = log_messages.make_logger_fn(SCRIPT_NAME)

##
## === CORE LOGIC
##


def link_rules(
    *,
    dry_run: bool,
) -> None:
    """Link `~/.rules` to the rules folder in the base clone of ProjectNotes."""
    if not RULES_DIR.is_dir():
        raise FileNotFoundError(
            f"The rules live in ProjectNotes, and `{RULES_DIR}` does not exist; clone or pull that repo first.",
        )
    apply_shell_actions.create_symlink(
        source_path=RULES_DIR,
        target_path=TARGET_DIR,
        logger_fn=LOG_MESSAGE,
        dry_run=dry_run,
    )


##
## === PROGRAM MAIN
##


def remove_symlinks(
    *,
    dry_run: bool,
) -> None:
    log_messages.configure_logger(write_to_file=not dry_run)
    LOG_MESSAGE(
        log_messages.format_dry_run(
            message="Started removing the rules symlink",
            dry_run=dry_run,
        ),
    )
    apply_shell_actions.remove_symlink(
        target_path=TARGET_DIR,
        logger_fn=LOG_MESSAGE,
        dry_run=dry_run,
    )
    LOG_MESSAGE(
        log_messages.format_dry_run(
            message="Finished removing the rules symlink",
            dry_run=dry_run,
        ),
    )


def run(
    *,
    dry_run: bool,
) -> None:
    log_messages.configure_logger(write_to_file=not dry_run)
    LOG_MESSAGE(
        log_messages.format_dry_run(
            message="Started linking rules",
            dry_run=dry_run,
        ),
    )
    link_rules(dry_run=dry_run)
    LOG_MESSAGE(
        log_messages.format_dry_run(
            message="Finished linking rules",
            dry_run=dry_run,
        ),
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Link ~/.rules to the rules folder in ProjectNotes.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print actions without applying them",
    )
    args = parser.parse_args()
    dry_run = cast(bool, args.dry_run)
    run(dry_run=dry_run)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    main()

## } SCRIPT
