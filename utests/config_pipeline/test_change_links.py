## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import os
import unittest

from pathlib import Path
from unittest import mock

## local
from system_configs.config_pipeline import change_links
from system_configs.config_pipeline import compare_links
from system_configs.config_pipeline import link_record
from system_configs.config_pipeline import machine_paths
from system_configs.config_pipeline import setup_plan
from utests.config_pipeline import make_configs

##
## === TEST SUITE
##


class _ChangeLinksTestCase(unittest.TestCase):
    """One source in a repo, one target in a home folder, and a `sudo` that only writes down how it was called."""

    def setUp(
        self,
    ) -> None:
        temporary_dir = make_configs.make_temporary_dir(test_case=self).resolve()
        self.repo_dir: Path = temporary_dir / "repo"
        self.home_dir: Path = temporary_dir / "home"
        self.sudo_log_path: Path = temporary_dir / "sudo.log"
        programs_dir = temporary_dir / "programs"
        for new_dir in (self.repo_dir, self.home_dir, programs_dir):
            new_dir.mkdir()
        self.source_path: Path = self.repo_dir / "app.conf"
        self.target_path: Path = self.home_dir / "app.conf"
        self.record_path: Path = self.home_dir / "record.json"
        self.source_path.write_text("ours\n")
        sudo_path = programs_dir / "sudo"
        sudo_path.write_text(f"#!/bin/sh\necho \"$*\" >> '{self.sudo_log_path}'\n")
        sudo_path.chmod(0o755)
        path_patch = mock.patch.dict(os.environ, {"PATH": f"{programs_dir}:{os.environ['PATH']}"})
        path_patch.start()
        self.addCleanup(path_patch.stop)

    def _make_link(
        self,
        *,
        kind: setup_plan.ActionKind = setup_plan.ActionKind.LINK,
        requires_sudo: bool = False,
    ) -> None:
        action = setup_plan.PlannedAction(
            kind=kind,
            config_name="app",
            link=setup_plan.PlannedLink(
                source_path="app.conf",
                target_path="~/app.conf",
                requires_sudo=requires_sudo,
            ),
        )
        compared_links = compare_links.compare_links(
            actions=(action, ),
            paths=machine_paths.MachinePaths(
                repo_dir=self.repo_dir,
                links_root=self.repo_dir,
                home_dir=self.home_dir,
                home_is_real=True,
            ),
        )
        change_links.make_link(
            compared_link=compared_links[0],
            record_path=self.record_path,
        )

    def _get_recorded_link(
        self,
    ) -> link_record.RecordedLink:
        record = link_record.load_link_record(record_path=self.record_path)
        self.assertEqual(len(record.links), 1)
        return record.links[0]

    def _remove_link(
        self,
    ) -> None:
        change_links.remove_link(
            recorded_link=self._get_recorded_link(),
            record_path=self.record_path,
        )


class TestChangeLinks_Backups(_ChangeLinksTestCase):

    def test_first_backup_is_the_one_that_comes_back(
        self,
    ) -> None:
        self.target_path.write_text("first\n")
        self._make_link()
        self.target_path.unlink()
        self.target_path.write_text("second\n")
        self._make_link()
        self._remove_link()
        self.assertEqual(self.target_path.read_text(), "first\n")

    def test_link_that_leads_nowhere_is_replaced_without_a_backup(
        self,
    ) -> None:
        self.target_path.symlink_to(self.home_dir / "gone")
        self._make_link()
        self.assertEqual(self.target_path.readlink(), self.source_path)
        self.assertIsNone(self._get_recorded_link().backup_path)

    def test_run_that_stopped_after_the_backup_can_be_undone(
        self,
    ) -> None:
        self.target_path.write_text("mine\n")
        self._make_link()
        self.target_path.unlink()
        self._remove_link()
        self.assertEqual(self.target_path.read_text(), "mine\n")

    def test_deleted_backup_does_not_stop_the_unlink(
        self,
    ) -> None:
        self.target_path.write_text("mine\n")
        self._make_link()
        Path(str(self._get_recorded_link().backup_path)).unlink()
        self._remove_link()
        self.assertFalse(os.path.lexists(self.target_path))


class TestChangeLinks_Kinds(_ChangeLinksTestCase):

    def test_copy_is_a_file_of_its_own_and_can_be_undone(
        self,
    ) -> None:
        self.target_path.write_text("mine\n")
        self._make_link(kind=setup_plan.ActionKind.COPY)
        self.assertFalse(self.target_path.is_symlink())
        self.assertEqual(self.target_path.read_text(), "ours\n")
        self._remove_link()
        self.assertEqual(self.target_path.read_text(), "mine\n")

    def test_link_outside_the_home_folder_goes_through_sudo(
        self,
    ) -> None:
        self.target_path.write_text("mine\n")
        self._make_link(requires_sudo=True)
        self.assertEqual(self.target_path.read_text(), "mine\n")
        self.assertEqual(
            self.sudo_log_path.read_text().splitlines(),
            [
                f"mv {self.target_path} {self._get_recorded_link().backup_path}",
                f"ln -s {self.source_path} {self.target_path}",
            ],
        )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
