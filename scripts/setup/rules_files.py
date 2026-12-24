## { SCRIPT

##
## === DEPENDENCIES
##

## stdlib
import argparse
from pathlib import Path
from typing import cast

## local
from system_configs import apply_shell_actions, log_messages
from system_configs import project_dirs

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


def prune_dangling_symlinks(
    *,
    dry_run: bool,
) -> None:
    """Remove symlinks in TARGET_DIR that point to files no longer in RULES_DIR."""
    for target_path in sorted(TARGET_DIR.rglob("*.md")):
        if target_path.is_symlink() and not target_path.exists():
            apply_shell_actions.remove_symlink(
                target_path=target_path,
                logger_fn=LOG_MESSAGE,
                dry_run=dry_run,
            )


def link_all_rules(
    *,
    dry_run: bool,
) -> None:
    """Symlink all rule files from the dotfiles into ~/.rules/, preserving substructure."""
    for source_path in sorted(RULES_DIR.rglob("*.md")):
        relative_path = source_path.relative_to(RULES_DIR)
        target_path = TARGET_DIR / relative_path
        apply_shell_actions.ensure_dir_exists(
            directory=target_path.parent,
            logger_fn=LOG_MESSAGE,
            dry_run=dry_run,
        )
        apply_shell_actions.create_symlink(
            source_path=source_path,
            target_path=target_path,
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
            message="Started removing rule symlinks",
            dry_run=dry_run,
        ),
    )
    for target_path in sorted(TARGET_DIR.rglob("*.md")):
        apply_shell_actions.remove_symlink(
            target_path=target_path,
            logger_fn=LOG_MESSAGE,
            dry_run=dry_run,
        )
    LOG_MESSAGE(
        log_messages.format_dry_run(
            message="Finished removing rule symlinks",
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
    prune_dangling_symlinks(dry_run=dry_run)
    link_all_rules(dry_run=dry_run)
    LOG_MESSAGE(
        log_messages.format_dry_run(
            message="Finished linking rules",
            dry_run=dry_run,
        ),
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Symlink all rule files into ~/.rules/, preserving substructure.",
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
