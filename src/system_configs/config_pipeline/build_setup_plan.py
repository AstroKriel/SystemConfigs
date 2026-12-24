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
from system_configs.config_pipeline import order_configs
from system_configs.config_pipeline import package_managers
from system_configs.config_pipeline import setup_plan
from system_configs.config_pipeline import system_profile
from system_configs.config_pipeline import system_state

##
## === DATA TYPES
##


@dataclass(frozen=True)
class _InstallChoices:
    """
    How each config will be installed.

    `package_managers_to_set_up` maps a config to the missing package manager that it needs first.
    """

    option_by_name: dict[config_inventory.ConfigName, config_manifest.InstallOption]
    package_managers_to_set_up: dict[config_inventory.ConfigName, package_managers.PackageManager]
    problems: tuple[str, ...]


##
## === BUILD
##


def build_setup_plan(
    *,
    selected_configs: config_inventory.SelectedConfigs,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> setup_plan.SetupPlan:
    """
    Work out the actions that would set this machine up, in order.

    Raises every problem together, and never returns part of a plan. The same inputs always give the
    same plan.
    """
    install_choices = _choose_install_options(
        selected_configs=selected_configs,
        state=state,
        profile=profile,
    )
    problems = list(install_choices.problems)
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
        state=state,
    )
    return setup_plan.SetupPlan(actions=actions)


##
## === INSTALL OPTIONS AND DEPENDENCIES
##


def _choose_install_options(
    *,
    selected_configs: config_inventory.SelectedConfigs,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> _InstallChoices:
    """Choose an install option for every config; one that can't be installed becomes a problem instead."""
    option_by_name: dict[config_inventory.ConfigName, config_manifest.InstallOption] = {}
    package_managers_to_set_up: dict[config_inventory.ConfigName, package_managers.PackageManager] = {}
    problems: list[str] = []
    for config in selected_configs.configs:
        install_option = choose_install_option.choose_install_option(
            install_options=config.manifest.install_options,
            state=state,
            profile=profile,
        )
        if install_option is None:
            problems.append(_describe_missing_option(config=config))
            continue
        package_manager = choose_install_option.get_package_manager(install_option=install_option)
        availability = choose_install_option.get_availability(
            package_manager=package_manager,
            state=state,
            profile=profile,
        )
        if availability is choose_install_option.Availability.MISSING:
            problems.append(
                f"`{config.config_name}` needs `{package_manager}`, which is not installed and not in the profile."
            )
            continue
        if (package_manager is not None) and (availability is choose_install_option.Availability.NEEDS_SETUP):
            package_managers_to_set_up[config.config_name] = package_manager
        option_by_name[config.config_name] = install_option
    return _InstallChoices(
        option_by_name=option_by_name,
        package_managers_to_set_up=package_managers_to_set_up,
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
    state: system_state.SystemState,
) -> tuple[setup_plan.PlannedAction, ...]:
    """
    Plan each config in turn: its plain packages, its own install, then its links.

    A package that several configs need is installed once, before the first of them. Alternatives
    that the profile did not choose are unlinked at the end.
    """
    actions: list[setup_plan.PlannedAction] = []
    planned_packages: set[str] = set()
    for config_name in ordered_names:
        manifest = selected_configs[config_name].manifest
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
        if install_option.kind is not config_manifest.InstallKind.CONFIG_ONLY:
            actions.append(
                setup_plan.PlannedAction(
                    kind=setup_plan.ActionKind.INSTALL,
                    config_name=config_name,
                ),
            )
        for link in manifest.links:
            platform_matches = choose_install_option.check_platform_matches(
                when=link.when,
                platform_tags=state.platform_tags,
            )
            if platform_matches:
                actions.append(
                    setup_plan.PlannedAction(
                        kind=setup_plan.ActionKind(link.mode.value),
                        config_name=config_name,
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


## } MODULE
