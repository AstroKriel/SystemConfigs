## { SCRIPT

##
## === DEPENDENCIES
##

## stdlib
import argparse

from pathlib import Path

## local
from system_configs import project_dirs
from system_configs.config_pipeline import build_setup_plan
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import detect_system_state
from system_configs.config_pipeline import discover_configs
from system_configs.config_pipeline import load_system_profile
from system_configs.config_pipeline import select_configs

##
## === SCRIPT CONFIG
##

## the only category where every config has a `_manifest.toml` so far.
CATEGORIES: tuple[str, ...] = ("tools",)

##
## === HELPERS
##


def show_setup_plan(
    *,
    profile_path: Path,
) -> None:
    profile = load_system_profile.load_system_profile(profile_path=profile_path)
    inventory = discover_configs.discover_configs(
        configs_root=project_dirs.SOURCES.root / "configs",
        categories=CATEGORIES,
    )
    selected_configs = select_configs.select_configs(
        inventory=inventory,
        profile=profile,
    )
    state = detect_system_state.detect_system_state()
    print(f"platform tags: {state.platform_tags}")
    print(f"package managers: {state.package_managers}")
    plan = build_setup_plan.build_setup_plan(
        selected_configs=selected_configs,
        state=state,
        profile=profile,
    )
    print("setup plan:")
    for action in plan.actions:
        print(f"  - {action.kind.value} {action.subject}")


##
## === PROGRAM MAIN
##


def main() -> None:
    parser = argparse.ArgumentParser(description="Show the setup plan for a profile; nothing is changed.")
    parser.add_argument(
        "profile_path",
        type=Path,
        help="path to a profile, such as config-profiles/pipeline/arch-x11.toml",
    )
    args = parser.parse_args()
    try:
        show_setup_plan(profile_path=args.profile_path)
    except config_problems.ConfigProblemsError as error:
        raise SystemExit(str(error)) from error


##
## === ENTRY POINT
##

if __name__ == "__main__":
    main()

## } SCRIPT
