## { MODULE

##
## === DEPENDENCIES
##

## third-party
from huginn import manage_log
from huginn import manage_shell

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import package_managers
from system_configs.config_pipeline import setup_plan

##
## === COMMANDS
##


def get_install_actions(
    *,
    plan: setup_plan.SetupPlan,
) -> tuple[setup_plan.PlannedAction, ...]:
    return tuple(_action for _action in plan.actions if _action.kind is setup_plan.ActionKind.INSTALL)


def get_install_cmd(
    *,
    planned_install: setup_plan.PlannedInstall,
) -> list[str]:
    return [
        *package_managers.INSTALL_CMD_BY_PACKAGE_MANAGER[planned_install.package_manager],
        planned_install.package,
    ]


def get_prepare_cmds(
    *,
    install_actions: tuple[setup_plan.PlannedAction, ...],
) -> list[list[str]]:
    """Return the commands to run once before any install, such as `apt-get update`."""
    names_in_use = {
        _action.install.package_manager
        for _action in install_actions
        if _action.install is not None
    }
    return [
        list(_cmd)
        for _package_manager, _cmd in package_managers.PREPARE_CMD_BY_PACKAGE_MANAGER.items()
        if _package_manager in names_in_use
    ]


##
## === INSTALL
##


def install_packages(
    *,
    install_actions: tuple[setup_plan.PlannedAction, ...],
    selected_configs: config_inventory.SelectedConfigs,
) -> tuple[str, ...]:
    """
    Install each package in turn, and return the names of the configs and packages that failed.

    One failure does not stop the others, but a config is not installed once something it depends on
    has failed.
    """
    for cmd_parts in get_prepare_cmds(install_actions=install_actions):
        manage_shell.run_cmd_and_show_output(
            cmd_parts=cmd_parts,
            raise_error=False,
        )
    failed_names: list[str] = []
    for action in install_actions:
        blocked_configs = find_blocked_configs(
            failed_names=tuple(failed_names),
            selected_configs=selected_configs,
        )
        if (action.install is not None) and (action.subject not in blocked_configs):
            has_succeeded = manage_shell.run_cmd_and_show_output(
                cmd_parts=get_install_cmd(planned_install=action.install),
                raise_error=False,
            )
            if not has_succeeded:
                failed_names.append(action.subject)
                manage_log.log_outcome(
                    f"could not install `{action.subject}`",
                    status=manage_log.OutcomeStatus.FAILURE,
                )
    return tuple(failed_names)


def find_blocked_configs(
    *,
    failed_names: tuple[str, ...],
    selected_configs: config_inventory.SelectedConfigs,
) -> tuple[config_inventory.ConfigName, ...]:
    """Return the configs that failed to install, and those that depend on a failure, directly or not."""
    unusable_names = set(failed_names)
    names_were_added = True
    while names_were_added:
        newly_blocked_names = {
            _config.config_name
            for _config in selected_configs.configs
            if (_config.config_name not in unusable_names)
            and not unusable_names.isdisjoint(_config.manifest.dependencies)
        }
        unusable_names.update(newly_blocked_names)
        names_were_added = len(newly_blocked_names) > 0
    return tuple(_name for _name in selected_configs.config_names if _name in unusable_names)


## } MODULE
