## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import filecmp
import os

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

## local
from system_configs.config_pipeline import machine_paths
from system_configs.config_pipeline import setup_plan

##
## === DATA TYPES
##


class TargetState(str, Enum):
    """What is at the target of a planned link."""

    IN_PLACE = "in place"
    MISSING = "missing"
    OUTDATED = "outdated"
    OCCUPIED = "occupied"


@dataclass(frozen=True)
class ComparedLink:
    """
    A planned link with full paths, and what is at its target now.

    `OUTDATED` is a link that can be replaced without a backup, since it leads into this repo or to
    nothing. `OCCUPIED` is anything else, which has to be backed up first.
    """

    config_name: str
    source_path: Path
    target_path: Path
    is_copy: bool
    requires_sudo: bool
    target_state: TargetState


##
## === COMPARE
##


def compare_links(
    *,
    actions: tuple[setup_plan.PlannedAction, ...],
    paths: machine_paths.MachinePaths,
) -> tuple[ComparedLink, ...]:
    """Look at the target of every link and copy in `actions`; the others are passed over."""
    compared_links: list[ComparedLink] = []
    for action in actions:
        if (action.link is not None) and (action.config_name is not None):
            source_path = paths.links_root / action.link.source_path
            target_path = paths.get_target_path(target=action.link.target_path)
            is_copy = action.kind is setup_plan.ActionKind.COPY
            compared_link = ComparedLink(
                config_name=action.config_name,
                source_path=source_path,
                target_path=target_path,
                is_copy=is_copy,
                requires_sudo=action.link.requires_sudo,
                target_state=_get_target_state(
                    source_path=source_path,
                    target_path=target_path,
                    is_copy=is_copy,
                    links_root=paths.links_root,
                ),
            )
            compared_links.append(compared_link)
    return tuple(compared_links)


def _get_target_state(
    *,
    source_path: Path,
    target_path: Path,
    is_copy: bool,
    links_root: Path,
) -> TargetState:
    target_exists = os.path.lexists(target_path)
    if not target_exists:
        return TargetState.MISSING
    if is_copy:
        target_is_in_place = check_is_copy(
            source_path=source_path,
            target_path=target_path,
        )
    else:
        target_is_in_place = check_is_link(
            source_path=source_path,
            target_path=target_path,
        )
    target_is_outdated = target_path.is_symlink(
    ) and ((not target_path.exists()) or target_path.resolve().is_relative_to(links_root.resolve()))
    if target_is_in_place:
        return TargetState.IN_PLACE
    elif target_is_outdated:
        return TargetState.OUTDATED
    else:
        return TargetState.OCCUPIED


def check_is_link(
    *,
    source_path: Path,
    target_path: Path,
) -> bool:
    """`True` iff the target is a link to the source, even when the source is no longer there."""
    return target_path.is_symlink() and (target_path.resolve() == source_path.resolve())


def check_is_copy(
    *,
    source_path: Path,
    target_path: Path,
) -> bool:
    """`True` iff the target is a file of its own with the same content as the source."""
    both_are_files = target_path.is_file() and source_path.is_file()
    if target_path.is_symlink() or (not both_are_files):
        return False
    return filecmp.cmp(
        source_path,
        target_path,
        shallow=False,
    )


##
## === PROBLEMS
##


def find_link_problems(
    *,
    compared_links: tuple[ComparedLink, ...],
    paths: machine_paths.MachinePaths,
) -> tuple[str, ...]:
    """
    Return a problem for each target that can't be linked safely.

    A target inside a folder that is itself a link into this repo would change the repo, not the
    machine. A target inside something that is not a folder can't be made at all. A target that leads
    to the same file in another clone means that this machine is set up from that one.
    """
    problems: list[str] = []
    other_clone_dirs: set[Path] = set()
    for compared_link in compared_links:
        target_path = compared_link.target_path
        if target_path.parent.resolve().is_relative_to(paths.links_root.resolve()):
            problems.append(
                f"target is in a folder that links into this repo; unlink that folder first: {target_path}.",
            )
        nearest_folder = next(_parent for _parent in target_path.parents if os.path.lexists(_parent))
        if not nearest_folder.is_dir():
            problems.append(
                f"target is in something that is not a folder: {nearest_folder}; got {target_path}.",
            )
        other_clone_dir = _find_other_clone(
            compared_link=compared_link,
            links_root=paths.links_root,
        )
        if other_clone_dir is not None:
            other_clone_dirs.add(other_clone_dir)
    for other_clone_dir in sorted(other_clone_dirs):
        problems.append(
            f"this machine is linked to another clone of this repo; run this from {other_clone_dir}, "
            "or unlink its configs there first.",
        )
    return tuple(problems)


def _find_other_clone(
    *,
    compared_link: ComparedLink,
    links_root: Path,
) -> Path | None:
    """Return the folder of the other clone that a target leads into, if it leads to the same source there."""
    target_path = compared_link.target_path
    target_leads_elsewhere = target_path.is_symlink() and (compared_link.target_state is TargetState.OCCUPIED)
    if not target_leads_elsewhere:
        return None
    source_parts = compared_link.source_path.relative_to(links_root).parts
    destination_path = target_path.resolve()
    num_source_parts = len(source_parts)
    leads_to_same_source = destination_path.parts[-num_source_parts:] == source_parts
    if not leads_to_same_source:
        return None
    return destination_path.parents[num_source_parts - 1]


## } MODULE
