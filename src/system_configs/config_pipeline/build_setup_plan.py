## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass

## local
from system_configs.config_pipeline import choose_install_option
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import detect_system_state
from system_configs.config_pipeline import order_configs
from system_configs.config_pipeline import package_managers
from system_configs.config_pipeline import setup_plan
from system_configs.config_pipeline import system_profile
from system_configs.config_pipeline import system_state

##
## === CONSTANTS
##

## nothing is installed on a machine with this tag, since its software is managed by others.
NO_INSTALLS_PLATFORM_TAG: str = "hpc"

##
## === DATA TYPES
##


@dataclass(frozen=True)
class _InstallChoices:
    """
    How each config will be installed.

    Fields
    ---
    - `option_by_name`:
        `None` for a config that needs no install, since its program is there or it has none.

    - `package_managers_to_set_up`:
        Maps a config to the missing package manager that it needs first.

    - `skipped_configs`:
        Configs whose program is missing on a machine where nothing is installed.
    """

    option_by_name: dict[config_inventory.ConfigName, config_manifest.InstallOption | None]
    package_managers_to_set_up: dict[config_inventory.ConfigName, package_managers.PackageManager]
    skipped_configs: tuple[config_inventory.ConfigName, ...]
    problems: tuple[str, ...]


##
## === BUILD
##


def build_setup_plan(
    *,
    selected_configs: config_inventory.SelectedConfigs,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
    links_only: bool = False,
) -> setup_plan.SetupPlan:
    """
    Work out the actions that would set this machine up, in order.

    With `links_only`, the plan has no installs and no setup steps, and a missing program or package
    manager is not a problem.

    Raises every problem together, and never returns part of a plan. The same inputs always give the
    same plan.
    """
    install_choices = _choose_install_options(
        selected_configs=selected_configs,
        state=state,
        profile=profile,
        links_only=links_only,
    )
    problems = [
        *_find_platform_problems(
            state=state,
            profile=profile,
        ),
        *install_choices.problems,
    ]
    dependencies_by_name = _get_dependencies(
        selected_configs=selected_configs,
        install_choices=install_choices,
    )
    try:
        ordered_names = order_configs.order_configs(dependencies_by_name=dependencies_by_name)
    except config_problems.ConfigProblemsError as error:
        problems.extend(error.problems)
        ordered_names = ()
    problems_were_found = len(problems) > 0
    if problems_were_found:
        raise config_problems.ConfigProblemsError(problems=tuple(sorted(problems)))
    actions = _plan_actions(
        ordered_names=ordered_names,
        selected_configs=selected_configs,
        install_choices=install_choices,
        profile=profile,
        links_only=links_only,
    )
    target_problems = _find_repeated_targets(actions=actions)
    targets_are_repeated = len(target_problems) > 0
    if targets_are_repeated:
        raise config_problems.ConfigProblemsError(problems=target_problems)
    return setup_plan.SetupPlan(
        actions=actions,
        skipped_configs=install_choices.skipped_configs,
    )


##
## === PROBLEMS
##


def _find_platform_problems(
    *,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> tuple[str, ...]:
    """Return a problem if the profile is for another operating system or distribution."""
    wrong_tags = [
        _tag for _tag in profile.platform_tags
        if (_tag in detect_system_state.DETECTABLE_PLATFORM_TAGS) and (_tag not in state.platform_tags)
    ]
    wrong_tags_were_found = len(wrong_tags) > 0
    if wrong_tags_were_found:
        joined_tags = ", ".join(f"`{_tag}`" for _tag in wrong_tags)
        return (f"the profile is for {joined_tags}, which this machine is not.",)
    else:
        return ()


def _find_repeated_targets(
    *,
    actions: tuple[setup_plan.PlannedAction, ...],
) -> tuple[str, ...]:
    """Return a problem for each target that more than one link would use."""
    sources_by_target: dict[str, list[str]] = {}
    for action in actions:
        if action.link is not None:
            sources_by_target.setdefault(action.link.target_path, []).append(action.link.source_path)
    problems: list[str] = []
    for target_path, source_paths in sorted(sources_by_target.items()):
        target_is_repeated = len(source_paths) > 1
        if target_is_repeated:
            joined_sources = ", ".join(source_paths)
            problems.append(f"more than one link would be made at `{target_path}`: {joined_sources}.")
    return tuple(problems)


##
## === INSTALL OPTIONS AND DEPENDENCIES
##


def _choose_install_options(
    *,
    selected_configs: config_inventory.SelectedConfigs,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
    links_only: bool,
) -> _InstallChoices:
    """
    Choose an install option for every config that needs one.

    A program that is missing and can't be installed is a problem, except on HPC machines, where
    nothing is ever installed and the config is skipped.
    """
    option_by_name: dict[config_inventory.ConfigName, config_manifest.InstallOption | None] = {}
    skipped_configs: list[config_inventory.ConfigName] = []
    package_managers_to_set_up: dict[config_inventory.ConfigName, package_managers.PackageManager] = {}
    problems: list[str] = []
    installs_are_managed_by_others = NO_INSTALLS_PLATFORM_TAG in profile.platform_tags
    for config in selected_configs.configs:
        platform_is_supported = any(
            choose_install_option.check_platform_matches(
                when=_option.when,
                platform_tags=profile.platform_tags,
            ) for _option in config.manifest.install_options
        )
        if not platform_is_supported:
            problems.append(_describe_missing_option(config=config))
            continue
        install_is_left_out = links_only and not installs_are_managed_by_others
        if install_is_left_out or (config.config_name in state.installed_configs):
            option_by_name[config.config_name] = None
            continue
        install_option = choose_install_option.choose_install_option(
            install_options=config.manifest.install_options,
            state=state,
            profile=profile,
        )
        if install_option is None:
            problems.append(_describe_missing_option(config=config))
            continue
        if install_option.kind is config_manifest.InstallKind.CONFIG_ONLY:
            option_by_name[config.config_name] = None
            continue
        if installs_are_managed_by_others:
            skipped_configs.append(config.config_name)
            continue
        package_manager = choose_install_option.get_package_manager(install_option=install_option)
        availability = choose_install_option.get_availability(
            package_manager=package_manager,
            state=state,
            profile=profile,
        )
        if availability is choose_install_option.Availability.MISSING:
            problems.append(_describe_missing_package_manager(config=config))
            continue
        if (package_manager is not None) and (availability is choose_install_option.Availability.NEEDS_SETUP):
            package_managers_to_set_up[config.config_name] = package_manager
        option_by_name[config.config_name] = install_option
    return _InstallChoices(
        option_by_name=option_by_name,
        package_managers_to_set_up=package_managers_to_set_up,
        skipped_configs=tuple(skipped_configs),
        problems=tuple(problems),
    )


def _describe_missing_package_manager(
    *,
    config: config_inventory.Config,
) -> str:
    package_manager_names: list[str] = []
    for install_option in config.manifest.install_options:
        package_manager = choose_install_option.get_package_manager(install_option=install_option)
        if package_manager is not None:
            package_manager_names.append(f"`{package_manager}`")
    joined_names = ", ".join(package_manager_names)
    return f"`{config.config_name}` is not installed, and needs a package manager that is not here: {joined_names}."


def _describe_missing_option(
    *,
    config: config_inventory.Config,
) -> str:
    """Say why a config has no install option: the platforms it is limited to, when that is known."""
    platform_tags: set[str] = set()
    for install_option in config.manifest.install_options:
        if (install_option.when is not None) and (install_option.when.platform_tag is not None):
            platform_tags.add(install_option.when.platform_tag)
    platform_tags_are_known = len(platform_tags) > 0
    if platform_tags_are_known:
        joined_tags = ", ".join(f"`{_tag}`" for _tag in sorted(platform_tags))
        return f"`{config.config_name}` is only available on {joined_tags}."
    else:
        return f"`{config.config_name}` has no install option for this machine."


def _get_dependencies(
    *,
    selected_configs: config_inventory.SelectedConfigs,
    install_choices: _InstallChoices,
) -> dict[config_inventory.ConfigName, set[config_inventory.ConfigName]]:
    """
    Return what each config has to wait for: its dependencies, and a package manager to set up.

    A dependency that can't be installed is left out, since it is already reported as a problem.
    """
    dependencies_by_name: dict[config_inventory.ConfigName, set[config_inventory.ConfigName]] = {}
    for config_name in install_choices.option_by_name:
        dependencies = {
            _dependency
            for _dependency in selected_configs[config_name].manifest.dependencies
            if _dependency in install_choices.option_by_name
        }
        package_manager = install_choices.package_managers_to_set_up.get(config_name)
        if package_manager is not None:
            dependencies.add(package_manager)
        dependencies_by_name[config_name] = dependencies
    return dependencies_by_name


##
## === ACTIONS
##


def _plan_actions(
    *,
    ordered_names: tuple[config_inventory.ConfigName, ...],
    selected_configs: config_inventory.SelectedConfigs,
    install_choices: _InstallChoices,
    profile: system_profile.SystemProfile,
    links_only: bool,
) -> tuple[setup_plan.PlannedAction, ...]:
    """
    Plan each config in turn: its plain packages, its own install, then its files, links and setup steps.

    A package that several configs need is installed once, before the first of them. Alternatives
    that the profile did not choose are unlinked at the end.
    """
    actions: list[setup_plan.PlannedAction] = []
    planned_packages: set[str] = set()
    for config_name in ordered_names:
        config = selected_configs[config_name]
        manifest = config.manifest
        if links_only or (NO_INSTALLS_PLATFORM_TAG in profile.platform_tags):
            packages: set[str] = set()
        else:
            packages = {_dependency for _dependency in manifest.dependencies if _dependency not in selected_configs}
        for package in sorted(packages - planned_packages):
            actions.append(
                setup_plan.PlannedAction(
                    kind=setup_plan.ActionKind.INSTALL,
                    package=package,
                ),
            )
        planned_packages.update(packages)
        install_option = install_choices.option_by_name[config_name]
        if install_option is not None:
            actions.append(
                setup_plan.PlannedAction(
                    kind=setup_plan.ActionKind.INSTALL,
                    config_name=config_name,
                ),
            )
        actions.extend(
            plan_files(
                config=config,
                profile=profile,
            ),
        )
        if not links_only:
            actions.extend(
                _plan_setup_steps(
                    config=config,
                    profile=profile,
                ),
            )
    for config_name in selected_configs.configs_to_unlink:
        actions.append(
            setup_plan.PlannedAction(
                kind=setup_plan.ActionKind.UNLINK,
                config_name=config_name,
            ),
        )
    return tuple(actions)


def plan_files(
    *,
    config: config_inventory.Config,
    profile: system_profile.SystemProfile,
) -> list[setup_plan.PlannedAction]:
    """Plan the generated files of a config, then its links, which may point to them."""
    actions = [
        setup_plan.PlannedAction(
            kind=setup_plan.ActionKind.GENERATE,
            config_name=config.config_name,
            generated_file=config_manifest.GeneratedFile(
                source_path=config_inventory.get_repo_path(
                    config=config,
                    path=_file.source_path,
                ),
                output_path=config_inventory.get_repo_path(
                    config=config,
                    path=_file.output_path,
                ),
            ),
        ) for _file in config.manifest.generated_files
    ]
    for link in config.manifest.links:
        platform_matches = choose_install_option.check_platform_matches(
            when=link.when,
            platform_tags=profile.platform_tags,
        )
        if platform_matches:
            action = setup_plan.PlannedAction(
                kind=setup_plan.ActionKind(link.mode.value),
                config_name=config.config_name,
                link=setup_plan.PlannedLink(
                    source_path=config_inventory.get_repo_path(
                        config=config,
                        path=link.source_path,
                    ),
                    target_path=link.target_path,
                    requires_sudo=link.requires_sudo,
                ),
            )
            actions.append(action)
    return actions


def _plan_setup_steps(
    *,
    config: config_inventory.Config,
    profile: system_profile.SystemProfile,
) -> list[setup_plan.PlannedAction]:
    """Plan the setup steps of a config; the login shell is left alone if the profile says so."""
    actions: list[setup_plan.PlannedAction] = []
    for setup_step in config.manifest.setup_steps:
        platform_matches = choose_install_option.check_platform_matches(
            when=setup_step.when,
            platform_tags=profile.platform_tags,
        )
        step_is_turned_off = (
            setup_step.kind is config_manifest.SetupStepKind.SET_LOGIN_SHELL and not profile.set_login_shell
        )
        if platform_matches and not step_is_turned_off:
            action = setup_plan.PlannedAction(
                kind=setup_plan.ActionKind.SETUP_STEP,
                config_name=config.config_name,
                setup_step=setup_step,
            )
            actions.append(action)
    return actions


## } MODULE
