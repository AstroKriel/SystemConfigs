## { SCRIPT

##
## === DEPENDENCIES
##

## stdlib
import argparse
from pathlib import Path

## local
from system_configs import project_dirs
from system_configs.config_pipeline import detect_system_state
from system_configs.config_pipeline import discover_configs
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import select_configs
from system_configs.config_pipeline import load_system_profile
from system_configs.config_pipeline import build_setup_plan

##
## === SCRIPT CONFIG
##

## demo scope only: shell, editors, extras, and rules have no
## `_manifest.toml` backfill yet (`overview.md` branch-scope note);
## widen once they do.
DEMO_CATEGORIES = ("tools",)

##
## === PROGRAM MAIN
##


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Resolve a pipeline-native profile (`SystemProfile`, not the legacy `this-system.toml` shape) "
            "into a setup_plan and print it. Dry-run only; implementation-order action 3 (`--plan`)."
        ),
    )
    parser.add_argument(
        "profile_path",
        type=Path,
        help="Path to a pipeline-native profile TOML, e.g. config-profiles/pipeline/arch-x11.toml",
    )
    args = parser.parse_args()
    profile_path = Path(args.profile_path)
    profile = load_system_profile.load_system_profile(
        profile_path=profile_path,
    )
    inventory = discover_configs.discover_configs(
        configs_root=project_dirs.SOURCES.root / "configs",
        categories=DEMO_CATEGORIES,
    )
    selected_configs = select_configs.select_configs(
        inventory=inventory,
        profile=profile,
    )
    state = detect_system_state.detect_system_state()
    print(f"platform_tags: {state.platform_tags}")
    print(f"package_managers: {state.package_managers}")
    try:
        plan = build_setup_plan.build_setup_plan(
            selected_configs=selected_configs,
            state=state,
            profile=profile,
        )
    except config_problems.ResolutionError as error:
        print("ResolutionError:")
        for cause in error.causes:
            print(f"  - {cause}")
        raise SystemExit(1) from None
    print("setup_plan:")
    for action in plan.actions:
        target = action.config_name if action.config_name is not None else action.package
        print(f"  - {action.kind} {target}")


##
## === ENTRY POINT
##

if __name__ == "__main__":
    main()

## } SCRIPT
