## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import os
import pwd

from dataclasses import dataclass
from pathlib import Path

## third-party
from huginn import manage_shell

##
## === CONSTANTS
##

LINK_RECORD_PATH: str = "~/.local/state/system-configs/link-record.json"

##
## === DATA TYPES
##


@dataclass(frozen=True)
class MachinePaths:
    """
    Where a run reads from and where it makes changes.

    Fields
    ---
    - `repo_dir`:
        The clone or worktree that this code runs from.

    - `links_root`:
        The clone that links point into. For a real home folder this is always the base clone, so a
        worktree can still compare the machine with what it plans.

    - `home_is_real`:
        `False` when `HOME` was set to another folder, such as a temporary one in a test.
    """

    repo_dir: Path
    links_root: Path
    home_dir: Path
    home_is_real: bool

    @property
    def changes_are_allowed(
        self,
    ) -> bool:
        """`False` only for a worktree with a real home folder, where links would break with the worktree."""
        return (not self.home_is_real) or (self.links_root == self.repo_dir)

    @property
    def link_record_path(
        self,
    ) -> Path:
        return self.get_target_path(target=LINK_RECORD_PATH)

    def get_target_path(
        self,
        *,
        target: str,
    ) -> Path:
        """Return the full path of a target, where `~` means the home folder of this run."""
        if target.startswith("~/"):
            return self.home_dir / target.removeprefix("~/")
        else:
            return Path(target)


    def get_shown_path(
        self,
        *,
        path: Path,
    ) -> str:
        """Return a path as the user would write it, with `~` for the home folder."""
        if path.is_relative_to(self.home_dir):
            return f"~/{path.relative_to(self.home_dir)}"
        else:
            return str(path)


##
## === FIND
##


def find_machine_paths(
    *,
    repo_dir: Path,
) -> MachinePaths:
    home_dir = Path.home()
    real_home_dir = Path(pwd.getpwuid(os.getuid()).pw_dir)
    home_is_real = home_dir.resolve() == real_home_dir.resolve()
    if home_is_real:
        links_root = _find_base_clone(repo_dir=repo_dir)
    else:
        links_root = repo_dir
    return MachinePaths(
        repo_dir=repo_dir,
        links_root=links_root,
        home_dir=home_dir,
        home_is_real=home_is_real,
    )


def _find_base_clone(
    *,
    repo_dir: Path,
) -> Path:
    """
    Return the clone that a worktree belongs to, or `repo_dir` itself when it is not a worktree.

    A submodule, as on the HPC machines, has a git folder of its own and so counts as a base clone.
    """
    git_dir = _query_git_dir(
        repo_dir=repo_dir,
        flag="--git-dir",
    )
    common_git_dir = _query_git_dir(
        repo_dir=repo_dir,
        flag="--git-common-dir",
    )
    if git_dir == common_git_dir:
        return repo_dir
    if common_git_dir.name != ".git":
        raise RuntimeError(f"base clone not found for the worktree {repo_dir}; its git folder is {common_git_dir}.")
    return common_git_dir.parent


def _query_git_dir(
    *,
    repo_dir: Path,
    flag: str,
) -> Path:
    git_dir_text = manage_shell.query_cmd_and_capture_output(
        cmd_parts=["git", "-C", str(repo_dir), "rev-parse", flag],
    )
    ## git gives a path relative to `repo_dir` when it can; joining leaves a full path as it is.
    return (repo_dir / git_dir_text).resolve()


## } MODULE
