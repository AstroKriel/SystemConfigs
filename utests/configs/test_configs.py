## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import shutil
import subprocess
import tempfile
import unittest

from pathlib import Path

## local
from scripts.setup import save_reference_links
from system_configs import project_dirs
from system_configs.config_pipeline import (
    build_setup_plan,
    detect_system_state,
    discover_configs,
    find_unowned_files,
    load_system_profile,
    package_managers,
    select_configs,
    serialize_configs,
    setup_plan,
    system_state,
)

##
## === HELPERS
##

CONFIGS_ROOT = project_dirs.SOURCES.root / "configs"


def _plan_setup(
    *,
    profile_name: str,
    is_new_machine: bool,
) -> setup_plan.SetupPlan:
    """Plan a tracked profile for the machine it is meant for, with every program or none installed."""
    profile = load_system_profile.load_system_profile(
        profile_path=save_reference_links.PROFILES_DIR / f"{profile_name}.toml",
    )
    selected_configs = select_configs.select_configs(
        inventory=discover_configs.discover_configs(configs_root=CONFIGS_ROOT),
        profile=profile,
    )
    platform_tags = tuple(
        _tag for _tag in profile.platform_tags if _tag in detect_system_state.DETECTABLE_PLATFORM_TAGS
    )
    if is_new_machine:
        installed_configs = ()
    else:
        installed_configs = selected_configs.config_names
    return build_setup_plan.build_setup_plan(
        selected_configs=selected_configs,
        state=system_state.SystemState(
            platform_tags=platform_tags,
            package_managers=package_managers.get_candidate_package_managers(platform_tags=platform_tags),
            installed_configs=installed_configs,
        ),
        profile=profile,
    )


def _get_links(
    *,
    plan: setup_plan.SetupPlan,
) -> dict[str, str]:
    """Return the source of each planned link, by target."""
    return {
        _action.link.target_path: _action.link.source_path
        for _action in plan.actions
        if _action.link is not None
    }


##
## === TEST SUITE
##


class TestConfigs_Manifests(unittest.TestCase):

    def test_every_file_belongs_to_a_config(
        self,
    ) -> None:
        unowned_files = find_unowned_files.find_unowned_files(
            configs_root=CONFIGS_ROOT,
            inventory=discover_configs.discover_configs(configs_root=CONFIGS_ROOT),
        )
        self.assertEqual(unowned_files, ())

    def test_inventory_survives_a_round_trip_through_json(
        self,
    ) -> None:
        ## between them, the real manifests use every field.
        inventory = discover_configs.discover_configs(configs_root=CONFIGS_ROOT)
        restored_inventory = serialize_configs.load_inventory(
            text=serialize_configs.dump_inventory(inventory=inventory),
        )
        self.assertEqual(restored_inventory, inventory)


class TestConfigs_Profiles(unittest.TestCase):

    def test_planned_links_match_the_setup_scripts(
        self,
    ) -> None:
        for profile_name in save_reference_links.PROFILE_NAMES:
            with self.subTest(profile_name=profile_name):
                plan = _plan_setup(
                    profile_name=profile_name,
                    is_new_machine=False,
                )
                self.assertEqual(
                    _get_links(plan=plan),
                    save_reference_links.load_reference_links(profile_name=profile_name),
                )

    def test_new_pc_gets_the_same_links(
        self,
    ) -> None:
        for profile_name in ("arch-x11", "macos", "ubuntu-mint"):
            with self.subTest(profile_name=profile_name):
                plan = _plan_setup(
                    profile_name=profile_name,
                    is_new_machine=True,
                )
                self.assertEqual(plan.skipped_configs, ())
                self.assertEqual(
                    _get_links(plan=plan),
                    save_reference_links.load_reference_links(profile_name=profile_name),
                )

    def test_nothing_is_installed_on_hpc(
        self,
    ) -> None:
        plan = _plan_setup(
            profile_name="hpc",
            is_new_machine=True,
        )
        action_kinds = {_action.kind for _action in plan.actions}
        self.assertNotIn(setup_plan.ActionKind.INSTALL, action_kinds)
        self.assertIn("tmux", plan.skipped_configs)


class TestConfigs_SchedulerAliases(unittest.TestCase):

    def test_aliases_follow_the_scheduler_of_the_cluster(
        self,
    ) -> None:
        for program_names, expected_aliases in (
            (("squeue", ), {"sme", "swatch"}),
            (("qstat", ), {"qme", "qwatch"}),
            (("squeue", "qstat"), {"sme", "swatch"}),
            ((), set[str]()),
        ):
            with self.subTest(program_names=program_names), tempfile.TemporaryDirectory() as temporary_name:
                programs_dir = Path(temporary_name)
                for program_name in program_names:
                    program_path = programs_dir / program_name
                    program_path.write_text("#!/bin/sh\n")
                    program_path.chmod(0o755)
                result = subprocess.run(
                    args=[
                        str(shutil.which("bash")),
                        "-c",
                        'source "$1"; compgen -a || true',
                        "bash",
                        str(CONFIGS_ROOT / "system" / "hpc" / "scheduler.sh"),
                    ],
                    env={"PATH": str(programs_dir)},
                    capture_output=True,
                    text=True,
                    check=True,
                )
                self.assertEqual(set(result.stdout.split()), expected_aliases)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
