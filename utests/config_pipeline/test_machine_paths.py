## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import os
import pwd
import subprocess
import unittest

from pathlib import Path
from types import SimpleNamespace
from unittest import mock

## local
from system_configs.config_pipeline import machine_paths
from utests.config_pipeline import make_configs

##
## === HELPERS
##


def _run_git(
    *args: str,
) -> None:
    subprocess.run(
        args=["git", "-c", "user.name=test", "-c", "user.email=test", "-c", "commit.gpgsign=false", *args],
        check=True,
        capture_output=True,
    )


def _find_paths(
    *,
    repo_dir: Path,
    home_dir: Path,
    real_home_dir: Path,
) -> machine_paths.MachinePaths:
    with (
            mock.patch.dict(os.environ, {"HOME": str(home_dir)}),
            mock.patch.object(
                pwd,
                "getpwuid",
                return_value=SimpleNamespace(pw_dir=str(real_home_dir)),
            ),
    ):
        return machine_paths.find_machine_paths(repo_dir=repo_dir)


##
## === TEST SUITE
##


class TestMachinePaths_ChangesAreAllowed(unittest.TestCase):

    def setUp(
        self,
    ) -> None:
        temporary_dir = make_configs.make_temporary_dir(test_case=self).resolve()
        self.clone_dir: Path = temporary_dir / "clone"
        self.worktree_dir: Path = temporary_dir / "worktree"
        self.home_dir: Path = temporary_dir / "home"
        self.other_home_dir: Path = temporary_dir / "other-home"
        self.home_dir.mkdir()
        self.other_home_dir.mkdir()
        _run_git("init", str(self.clone_dir))
        _run_git("-C", str(self.clone_dir), "commit", "--allow-empty", "-m", "start")
        _run_git("-C", str(self.clone_dir), "worktree", "add", str(self.worktree_dir))

    def test_base_clone_may_change_a_real_home(
        self,
    ) -> None:
        paths = _find_paths(
            repo_dir=self.clone_dir,
            home_dir=self.home_dir,
            real_home_dir=self.home_dir,
        )
        self.assertTrue(paths.home_is_real)
        self.assertTrue(paths.changes_are_allowed)

    def test_worktree_may_only_compare_a_real_home_with_the_base_clone(
        self,
    ) -> None:
        paths = _find_paths(
            repo_dir=self.worktree_dir,
            home_dir=self.home_dir,
            real_home_dir=self.home_dir,
        )
        self.assertFalse(paths.changes_are_allowed)
        self.assertEqual(paths.links_root, self.clone_dir)

    def test_worktree_may_change_a_temporary_home(
        self,
    ) -> None:
        paths = _find_paths(
            repo_dir=self.worktree_dir,
            home_dir=self.other_home_dir,
            real_home_dir=self.home_dir,
        )
        self.assertTrue(paths.changes_are_allowed)
        self.assertEqual(paths.links_root, self.worktree_dir)

    def test_submodule_counts_as_a_base_clone(
        self,
    ) -> None:
        parent_dir = self.clone_dir.parent / "parent"
        _run_git("init", str(parent_dir))
        _run_git(
            "-C",
            str(parent_dir),
            "-c",
            "protocol.file.allow=always",
            "submodule",
            "add",
            str(self.clone_dir),
            "dotfiles",
        )
        paths = _find_paths(
            repo_dir=parent_dir / "dotfiles",
            home_dir=self.home_dir,
            real_home_dir=self.home_dir,
        )
        self.assertTrue(paths.changes_are_allowed)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
