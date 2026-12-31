## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import subprocess

from pathlib import Path
from typing import Callable, cast

## local
from system_configs import log_messages

##
## === PUBLIC ACTIONS
##


def run_command(
    *,
    args: list[str],
    logger_fn: Callable[[str], None],
    description: str,
    dry_run: bool = False,
    capture_output: bool = True,
) -> bool:
    """Run a shell command with logging; return `True` on success, `False` on failure."""
    if dry_run:
        logger_fn(f"[dry-run] Would run: {description}")
        return True
    logger_fn(f"Running: {description}")
    try:
        subprocess.run(
            args=args,
            check=True,
            capture_output=capture_output,
            text=capture_output,
        )
        logger_fn(f"Done: {description}")
        return True
    except subprocess.CalledProcessError as error:
        stderr_value = cast(object, error.stderr)
        stderr = stderr_value if isinstance(stderr_value, str) else ""
        error_output = stderr.strip() if (capture_output and stderr) else "(no output captured)"
        logger_fn(f"Failed: {description}\n{error_output}")
        return False


def ensure_dir_exists(
    *,
    directory: Path,
    logger_fn: Callable[[str], None],
    dry_run: bool = False,
    requires_sudo: bool = False,
) -> None:
    """Ensure that the directory exists; create it if it does not."""
    if directory.exists():
        return
    if requires_sudo:
        args = ["sudo", "mkdir", "-p", str(directory)]
        run_command(
            args=args,
            logger_fn=logger_fn,
            description=" ".join(args),
            dry_run=dry_run,
            capture_output=False,
        )
    elif dry_run:
        logger_fn(f"[dry-run] Would create directory: {directory}")
    else:
        directory.mkdir(
            parents=True,
            exist_ok=True,
        )
        logger_fn(f"Created directory: {directory}")


def backup_file(
    *,
    target_path: Path,
    logger_fn: Callable[[str], None],
    dry_run: bool = False,
    requires_sudo: bool = False,
) -> Path | None:
    """
    Backup a file or symlink at the given path.

    If the target is a symlink, remove it. If it is a real file or directory, rename it with a timestamp.
    Return the backup path if a rename was performed, otherwise return None.
    """
    if not target_path.exists() and not target_path.is_symlink():
        return None
    if target_path.is_symlink():
        try:
            resolved = target_path.resolve()
            logger_fn(
                log_messages.format_dry_run(
                    message=f"{target_path} (symlink) -> {resolved}",
                    dry_run=dry_run,
                ),
            )
        except Exception as error:
            logger_fn(f"Warning: failed to resolve symlink {target_path}: {error}")
        if requires_sudo:
            args = ["sudo", "rm", str(target_path)]
            run_command(
                args=args,
                logger_fn=logger_fn,
                description=" ".join(args),
                dry_run=dry_run,
                capture_output=False,
            )
        elif dry_run:
            logger_fn(f"[dry-run] Would remove symlink: {target_path}")
        else:
            target_path.unlink()
            logger_fn(f"Removed symlink: {target_path}")
        return None
    backup_path = _rename_with_timestamp(
        target_path=target_path,
        logger_fn=logger_fn,
        dry_run=dry_run,
        requires_sudo=requires_sudo,
    )
    if backup_path:
        logger_fn(
            log_messages.format_dry_run(
                message=f"{target_path} -> {backup_path}",
                dry_run=dry_run,
            ),
        )
    return backup_path


def create_symlink(
    *,
    source_path: Path,
    target_path: Path,
    logger_fn: Callable[[str], None],
    dry_run: bool = False,
    requires_sudo: bool = False,
) -> None:
    """Create a symlink from `target_path` to `source_path`; back up existing files first."""
    if not source_path.exists():
        logger_fn(f"Skipping. {source_path} does not exist.")
        return
    if _path_is_missing(target_path):
        _make_symlink(
            source_path=source_path,
            target_path=target_path,
            logger_fn=logger_fn,
            dry_run=dry_run,
            requires_sudo=requires_sudo,
        )
        return
    if _already_linked_correctly(
            target_path=target_path,
            source_path=source_path,
    ):
        logger_fn(
            log_messages.format_dry_run(
                message=f"Already correctly linked: {target_path}",
                dry_run=dry_run,
            ),
        )
        return
    if _symlink_is_broken(target_path):
        logger_fn(
            log_messages.format_dry_run(
                message=f"Replacing broken symlink: {target_path}",
                dry_run=dry_run,
            ),
        )
        backup_file(
            target_path=target_path,
            logger_fn=logger_fn,
            dry_run=dry_run,
            requires_sudo=requires_sudo,
        )
        _make_symlink(
            source_path=source_path,
            target_path=target_path,
            logger_fn=logger_fn,
            dry_run=dry_run,
            requires_sudo=requires_sudo,
        )
        return
    if not _types_match(
            source_path=source_path,
            target_path=target_path,
    ):
        logger_fn(
            f"Skipping due to a type mismatch. {target_path} is {_get_path_type(target_path)}, "
            f"but source is {_get_path_type(source_path)}.",
        )
        return
    backup_file(
        target_path=target_path,
        logger_fn=logger_fn,
        dry_run=dry_run,
        requires_sudo=requires_sudo,
    )
    _make_symlink(
        source_path=source_path,
        target_path=target_path,
        logger_fn=logger_fn,
        dry_run=dry_run,
        requires_sudo=requires_sudo,
    )


def remove_symlink(
    *,
    target_path: Path,
    logger_fn: Callable[[str], None],
    dry_run: bool = False,
    requires_sudo: bool = False,
) -> None:
    """Remove a symlink at the given path; do nothing if the path is not a symlink."""
    if not target_path.is_symlink():
        return
    if requires_sudo:
        args = ["sudo", "rm", str(target_path)]
        run_command(
            args=args,
            logger_fn=logger_fn,
            description=" ".join(args),
            dry_run=dry_run,
            capture_output=False,
        )
    elif dry_run:
        logger_fn(f"[dry-run] Would remove symlink: {target_path}")
    else:
        target_path.unlink()
        logger_fn(f"Removed symlink: {target_path}")


##
## === INTERNAL HELPERS
##


def _rename_with_timestamp(
    *,
    target_path: Path,
    logger_fn: Callable[[str], None],
    dry_run: bool = False,
    requires_sudo: bool = False,
) -> Path | None:
    """Rename a file or directory in place by appending a timestamp; return the new path or None."""
    if not target_path.exists() and not target_path.is_symlink():
        return None
    timestamp = log_messages.get_timestamp().replace(" ", ".")
    backup_path = target_path.with_stem(f"{target_path.stem}.{timestamp}")
    if requires_sudo:
        args = ["sudo", "mv", str(target_path), str(backup_path)]
        run_command(
            args=args,
            logger_fn=logger_fn,
            description=" ".join(args),
            dry_run=dry_run,
            capture_output=False,
        )
    elif dry_run:
        logger_fn(f"[dry-run] Would rename {target_path} -> {backup_path}")
    else:
        logger_fn(f"Renaming {target_path} -> {backup_path}")
        target_path.rename(backup_path)
    return backup_path


def _path_is_missing(
    path: Path,
) -> bool:
    """Return `True` iff the path does not exist and is not a symlink."""
    return not path.exists() and not path.is_symlink()


def _symlink_is_broken(
    path: Path,
) -> bool:
    """Return `True` iff the path is a symlink but its target does not exist."""
    return path.is_symlink() and not path.exists()


def _get_path_type(
    path: Path,
) -> str:
    """Return a description of the path type: file, dir, symlink, broken symlink, or unknown."""
    if path.is_dir():
        return "dir"
    elif path.is_file():
        return "file"
    elif path.is_symlink():
        return "broken symlink" if not path.exists() else "symlink"
    return "unknown"


def _make_symlink(
    *,
    source_path: Path,
    target_path: Path,
    logger_fn: Callable[[str], None],
    dry_run: bool,
    requires_sudo: bool = False,
) -> None:
    """Create a symlink from `target_path` to `source_path`."""
    if requires_sudo:
        args = ["sudo", "ln", "-sf", str(source_path), str(target_path)]
        run_command(
            args=args,
            logger_fn=logger_fn,
            description=" ".join(args),
            dry_run=dry_run,
            capture_output=False,
        )
    elif dry_run:
        logger_fn(f"[dry-run] Would symlink: {source_path} -> {target_path}")
    else:
        target_path.symlink_to(source_path)
        logger_fn(f"Symlinked: {source_path} -> {target_path}")


def _already_linked_correctly(
    *,
    target_path: Path,
    source_path: Path,
) -> bool:
    """Return `True` iff the target is a symlink that resolves to the given source path."""
    try:
        return target_path.is_symlink() and (target_path.resolve() == source_path.resolve())
    except Exception:
        return False


def _types_match(
    *,
    source_path: Path,
    target_path: Path,
) -> bool:
    """Return `True` iff both paths point to the same type (file or dir)."""
    if source_path.is_file() and target_path.is_file():
        return True
    if source_path.is_dir() and target_path.is_dir():
        return True
    return False


## } MODULE
