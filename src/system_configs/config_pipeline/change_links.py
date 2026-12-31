## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import datetime
import os

from pathlib import Path

## third-party
from huginn import manage_cli
from huginn import manage_log
from huginn import manage_shell

## local
from system_configs.config_pipeline import compare_links
from system_configs.config_pipeline import link_record

##
## === MAKE
##


def make_link(
    *,
    compared_link: compare_links.ComparedLink,
    record_path: Path,
) -> None:
    """
    Make one link or copy, after moving away what is at its target.

    The link is recorded before anything is moved, so a run that stops halfway can still be undone.
    A link that is already in place is only recorded, as for one made by the older setup scripts.
    """
    record = link_record.load_link_record(record_path=record_path)
    target_path = compared_link.target_path
    target_state = compared_link.target_state
    recorded_link = record.find_link(target_path=str(target_path))
    if recorded_link is None:
        backup_path = None
    else:
        backup_path = _get_existing_backup(recorded_link=recorded_link)
    new_backup_path = _get_backup_path(target_path=target_path)
    if (target_state is compare_links.TargetState.OCCUPIED) and (backup_path is None):
        backup_path = str(new_backup_path)
    _save_changed_record(
        old_record=record,
        new_record=record.add_link(
            link=link_record.RecordedLink(
                config_name=compared_link.config_name,
                source_path=str(compared_link.source_path),
                target_path=str(target_path),
                is_copy=compared_link.is_copy,
                requires_sudo=compared_link.requires_sudo,
                backup_path=backup_path,
            ),
        ),
        record_path=record_path,
    )
    if target_state is compare_links.TargetState.IN_PLACE:
        return
    if target_state is compare_links.TargetState.OCCUPIED:
        _run_file_cmd(
            cmd_parts=["mv", str(target_path), str(new_backup_path)],
            requires_sudo=compared_link.requires_sudo,
        )
    elif target_state is compare_links.TargetState.OUTDATED:
        _run_file_cmd(
            cmd_parts=["rm", str(target_path)],
            requires_sudo=compared_link.requires_sudo,
        )
    folder_exists = target_path.parent.is_dir()
    if not folder_exists:
        _run_file_cmd(
            cmd_parts=["mkdir", "-p", str(target_path.parent)],
            requires_sudo=compared_link.requires_sudo,
        )
    if compared_link.is_copy:
        link_cmd_parts = ["cp"]
    else:
        link_cmd_parts = ["ln", "-s"]
    _run_file_cmd(
        cmd_parts=[
            *link_cmd_parts,
            str(compared_link.source_path),
            str(target_path),
        ],
        requires_sudo=compared_link.requires_sudo,
    )


def _get_backup_path(
    *,
    target_path: Path,
) -> Path:
    """
    Return a path beside the target that nothing uses yet.

    The added ending stops a program that loads every `*.conf` in a folder from loading the backup.
    """
    time_stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_path = target_path.with_name(f"{target_path.name}.backup-{time_stamp}")
    num_tries = 1
    while os.path.lexists(backup_path):
        num_tries += 1
        backup_path = target_path.with_name(f"{target_path.name}.backup-{time_stamp}-{num_tries}")
    return backup_path


##
## === REMOVE
##


def remove_link(
    *,
    recorded_link: link_record.RecordedLink,
    record_path: Path,
) -> bool:
    """
    Remove one link or copy and put back its backup; `True` iff there was anything to do.

    Whatever is at the target is only removed if it is still the link or copy that this repo made.
    """
    source_path = Path(recorded_link.source_path)
    target_path = Path(recorded_link.target_path)
    target_exists = os.path.lexists(target_path)
    if recorded_link.is_copy:
        target_is_ours = compare_links.check_is_copy(
            source_path=source_path,
            target_path=target_path,
        )
    else:
        target_is_ours = compare_links.check_is_link(
            source_path=source_path,
            target_path=target_path,
        )
    target_is_free = target_is_ours or (not target_exists)
    backup_exists = _get_existing_backup(recorded_link=recorded_link) is not None
    if target_is_ours:
        _run_file_cmd(
            cmd_parts=["rm", str(target_path)],
            requires_sudo=recorded_link.requires_sudo,
        )
    if backup_exists and target_is_free:
        _run_file_cmd(
            cmd_parts=[
                "mv",
                str(recorded_link.backup_path),
                str(target_path),
            ],
            requires_sudo=recorded_link.requires_sudo,
        )
    elif not target_is_free:
        _report_changed_target(
            recorded_link=recorded_link,
            backup_exists=backup_exists,
        )
    elif recorded_link.backup_path is not None:
        manage_log.log_note(f"the backup is gone, so it was not put back: {recorded_link.backup_path}")
    record = link_record.load_link_record(record_path=record_path)
    _save_changed_record(
        old_record=record,
        new_record=record.remove_link(target_path=recorded_link.target_path),
        record_path=record_path,
    )
    return target_is_ours or (backup_exists and target_is_free)


def _report_changed_target(
    *,
    recorded_link: link_record.RecordedLink,
    backup_exists: bool,
) -> None:
    if backup_exists:
        items = {"backup, also left alone": recorded_link.backup_path}
    else:
        items = None
    manage_log.log_note(
        f"left alone, since it is not the link this repo made: {recorded_link.target_path}",
        items=items,
    )


##
## === HELPERS
##


def _get_existing_backup(
    *,
    recorded_link: link_record.RecordedLink,
) -> str | None:
    """Return the path of the backup, or `None` when there is none or it was deleted since."""
    backup_path = recorded_link.backup_path
    if backup_path is None:
        return None
    backup_exists = os.path.lexists(backup_path)
    if not backup_exists:
        return None
    return backup_path


def _run_file_cmd(
    *,
    cmd_parts: list[str],
    requires_sudo: bool,
) -> None:
    if requires_sudo:
        cmd_parts = ["sudo", *cmd_parts]
    manage_shell.run_cmd_and_show_output(cmd_parts=cmd_parts)


def _save_changed_record(
    *,
    old_record: link_record.LinkRecord,
    new_record: link_record.LinkRecord,
    record_path: Path,
) -> None:
    """Save the record if it changed; huginn can't see this write, so a dry run is checked for here."""
    is_dry_run = manage_cli.get_built_in_params().dry_run
    record_has_changed = set(new_record.links) != set(old_record.links)
    if record_has_changed and not is_dry_run:
        link_record.save_link_record(
            link_record=new_record,
            record_path=record_path,
        )


## } MODULE
