## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass

## local
from system_configs.config_pipeline import (
    choose_install_option,
    config_inventory,
    config_manifest,
    config_problems,
    detect_system_state,
    order_configs,
    package_managers,
    setup_plan,
    system_profile,
    system_state,
)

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

    - `skipped_configs`:
        Configs whose program is missing on a machine where nothing is installed.
    """

    option_by_name: dict[config_inventory.ConfigName, config_manifest.InstallOption | None]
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
    installs_are_planned = (not links_only) and (NO_INSTALLS_PLATFORM_TAG not in profile.platform_tags)
    if installs_are_planned:
        missing_packages_by_config = _find_missing_packages(
            config_names=tuple(install_choices.option_by_name),
            selected_configs=selected_configs,
            state=state,
        )
        problems.extend(
            _find_package_manager_problems(
                missing_packages_by_config=missing_packages_by_config,
                install_choices=install_choices,
                state=state,
                profile=profile,
            ),
        )
        listed_installs = _plan_listed_packages(
            state=state,
            profile=profile,
        )
    else:
        missing_packages_by_config = {}
        listed_installs = ()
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
        missing_packages_by_config=missing_packages_by_config,
        listed_installs=listed_installs,
        state=state,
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
        return (f"the profile is for {joined_tags}, which this machine is not.", )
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

    A program that is missing and has no package for this system is a problem, except on HPC machines,
    where nothing is ever installed and the config is skipped.
    """
    option_by_name: dict[config_inventory.ConfigName, config_manifest.InstallOption | None] = {}
    skipped_configs: list[config_inventory.ConfigName] = []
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
        ## a package manager that is not here loses to one that is, so this also covers every other option.
        package_manager = choose_install_option.get_package_manager(install_option=install_option)
        known_package_managers = {
            *state.package_managers,
            *package_managers.get_candidate_package_managers(platform_tags=state.platform_tags),
        }
        if package_manager not in known_package_managers:
            problems.append(f"`{config.config_name}` is not installed, and has no package for this system.")
            continue
        option_by_name[config.config_name] = install_option
    return _InstallChoices(
        option_by_name=option_by_name,
        skipped_configs=tuple(skipped_configs),
        problems=tuple(problems),
    )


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
    Return the other configs that each config has to wait for.

    A dependency that can't be installed is left out, since it is already reported as a problem.
    """
    dependencies_by_name: dict[config_inventory.ConfigName, set[config_inventory.ConfigName]] = {}
    for config_name in install_choices.option_by_name:
        dependencies_by_name[config_name] = {
            _dependency
            for _dependency in selected_configs[config_name].manifest.dependencies
            if _dependency in install_choices.option_by_name
        }
    return dependencies_by_name


##
## === PACKAGES WITHOUT A CONFIG
##


def _find_missing_packages(
    *,
    config_names: tuple[config_inventory.ConfigName, ...],
    selected_configs: config_inventory.SelectedConfigs,
    state: system_state.SystemState,
) -> dict[config_inventory.ConfigName, tuple[str, ...]]:
    """Return the dependencies of each config that are packages, not configs, and are not installed."""
    missing_packages_by_config: dict[config_inventory.ConfigName, tuple[str, ...]] = {}
    for config_name in config_names:
        dependencies = selected_configs[config_name].manifest.dependencies
        missing_packages_by_config[config_name] = tuple(
            _dependency for _dependency in sorted(dependencies)
            if (_dependency not in selected_configs) and (_dependency not in state.installed_packages)
        )
    return missing_packages_by_config


def _plan_listed_packages(
    *,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> tuple[setup_plan.PlannedInstall, ...]:
    """Return an install for each package that the profile lists and this machine does not have."""
    if profile.packages is None:
        return ()
    return tuple(
        setup_plan.PlannedInstall(
            package_manager=_package_manager,
            package=_package,
        )
        for _package_manager, _packages in profile.packages.items()
        for _package in _packages
        if _package not in state.installed_packages
    )


def find_unlisted_packages(
    *,
    selected_configs: config_inventory.SelectedConfigs,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> dict[package_managers.PackageManager, tuple[str, ...]]:
    """Return the packages that were asked for by name, but that neither the profile nor a config names."""
    if profile.packages is None:
        return {}
    known_packages = {_package for _packages in profile.packages.values() for _package in _packages}
    for config in selected_configs.configs:
        known_packages.update(config.manifest.dependencies)
        known_packages.update(
            _option.package for _option in config.manifest.install_options if _option.package is not None
        )
    unlisted_packages: dict[package_managers.PackageManager, tuple[str, ...]] = {}
    for package_manager, chosen_packages in state.chosen_packages.items():
        names = tuple(_package for _package in chosen_packages if _package not in known_packages)
        names_were_found = len(names) > 0
        if names_were_found:
            unlisted_packages[package_manager] = names
    return unlisted_packages


def _get_main_package_manager(
    *,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> package_managers.PackageManager | None:
    """
    Return what installs a package that has no config, such as `pacman` on Arch.

    It may be missing from this machine. `None` means that this system has no known package manager.
    """
    candidates = (
        *state.package_managers,
        *package_managers.get_candidate_package_managers(platform_tags=state.platform_tags),
    )
    for package_manager in candidates:
        if package_manager not in profile.exclude_package_managers:
            return package_manager
    return None


def _find_package_manager_problems(
    *,
    missing_packages_by_config: dict[config_inventory.ConfigName, tuple[str, ...]],
    install_choices: _InstallChoices,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> tuple[str, ...]:
    """Return one problem for each package manager that is needed but not here, saying how to get it."""
    needed_by: dict[package_managers.PackageManager, list[str]] = {}
    for package_manager in profile.package_managers:
        needed_by.setdefault(package_manager, []).append("the profile")
    for config_name, install_option in install_choices.option_by_name.items():
        if install_option is not None:
            package_manager = choose_install_option.get_package_manager(install_option=install_option)
            if package_manager is not None:
                needed_by.setdefault(package_manager, []).append(f"`{config_name}`")
    for planned_install in _plan_listed_packages(
        state=state,
        profile=profile,
    ):
        needed_by.setdefault(planned_install.package_manager, []).append(f"`{planned_install.package}`")
    problems: list[str] = []
    main_package_manager = _get_main_package_manager(
        state=state,
        profile=profile,
    )
    for config_name, packages in missing_packages_by_config.items():
        for package in packages:
            if main_package_manager is None:
                problems.append(f"`{config_name}` needs `{package}`, which has no package for this system.")
            else:
                needed_by.setdefault(main_package_manager, []).append(f"`{package}`")
    for package_manager, names in needed_by.items():
        if package_manager not in state.package_managers:
            joined_names = ", ".join(sorted(set(names)))
            setup_help = package_managers.SETUP_HELP_BY_PACKAGE_MANAGER.get(
                package_manager,
                "this tool does not know that package manager",
            )
            problems.append(
                f"package manager is not installed: `{package_manager}`; {setup_help}; needed by {joined_names}.",
            )
    return tuple(problems)


##
## === ACTIONS
##


def _plan_actions(
    *,
    ordered_names: tuple[config_inventory.ConfigName, ...],
    selected_configs: config_inventory.SelectedConfigs,
    install_choices: _InstallChoices,
    missing_packages_by_config: dict[config_inventory.ConfigName, tuple[str, ...]],
    listed_installs: tuple[setup_plan.PlannedInstall, ...],
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
    links_only: bool,
) -> tuple[setup_plan.PlannedAction, ...]:
    """
    Plan each config in turn: its plain packages, its own install, then its files, links and setup steps.

    A package that several configs need is installed once, before the first of them. The packages that
    only the profile lists come after every config. Alternatives that the profile did not choose are
    unlinked at the end.
    """
    actions: list[setup_plan.PlannedAction] = []
    planned_packages: set[str] = set()
    main_package_manager = _get_main_package_manager(
        state=state,
        profile=profile,
    )
    for config_name in ordered_names:
        config = selected_configs[config_name]
        for package in missing_packages_by_config.get(config_name, ()):
            if (main_package_manager is not None) and (package not in planned_packages):
                planned_packages.add(package)
                action = setup_plan.PlannedAction(
                    kind=setup_plan.ActionKind.INSTALL,
                    install=setup_plan.PlannedInstall(
                        package_manager=main_package_manager,
                        package=package,
                    ),
                )
                actions.append(action)
        planned_install = _plan_install(install_option=install_choices.option_by_name[config_name])
        if planned_install is not None:
            action = setup_plan.PlannedAction(
                kind=setup_plan.ActionKind.INSTALL,
                config_name=config_name,
                install=planned_install,
            )
            actions.append(action)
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
    planned_names = {_action.install.package for _action in actions if _action.install is not None}
    actions.extend(
        setup_plan.PlannedAction(
            kind=setup_plan.ActionKind.INSTALL,
            install=_install,
        ) for _install in listed_installs if _install.package not in planned_names
    )
    for config_name in selected_configs.configs_to_unlink:
        actions.append(
            setup_plan.PlannedAction(
                kind=setup_plan.ActionKind.UNLINK,
                config_name=config_name,
            ),
        )
    return tuple(actions)


def _plan_install(
    *,
    install_option: config_manifest.InstallOption | None,
) -> setup_plan.PlannedInstall | None:
    if install_option is None:
        return None
    package_manager = choose_install_option.get_package_manager(install_option=install_option)
    if (package_manager is None) or (install_option.package is None):
        return None
    return setup_plan.PlannedInstall(
        package_manager=package_manager,
        package=install_option.package,
    )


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
