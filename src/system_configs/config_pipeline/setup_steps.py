## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import os
import pwd
import re
import shutil

from dataclasses import dataclass
from pathlib import Path
from typing import TypeAlias

## third-party
from huginn import manage_log
from huginn import manage_shell

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import machine_paths
from system_configs.config_pipeline import setup_plan

##
## === CONSTANTS
##

LOGIN_SHELLS_PATH: Path = Path("/etc/shells")
DESKTOP_FILES_DIR: str = "/usr/share/applications"
AUTOSTART_DIR: str = "~/.config/autostart"

KINDS_THAT_NEED_A_NEW_LOGIN: tuple[config_manifest.SetupStepKind, ...] = (
    config_manifest.SetupStepKind.JOIN_GROUP,
    config_manifest.SetupStepKind.GENERATE_LOCALE,
    config_manifest.SetupStepKind.START_AT_LOGIN,
    config_manifest.SetupStepKind.SET_LOGIN_SHELL,
)

##
## === TYPE ALIASES
##

Cmds: TypeAlias = tuple[tuple[str, ...], ...]

##
## === DATA TYPES
##


@dataclass(frozen=True)
class PendingStep:
    """A setup step that is not done yet, and the commands that would do it."""

    config_name: config_inventory.ConfigName
    setup_step: config_manifest.SetupStep
    cmds: Cmds

    @property
    def description(
        self,
    ) -> str:
        return " ".join((self.setup_step.kind.value, *self.setup_step.arguments.values()))

    @property
    def needs_new_login(
        self,
    ) -> bool:
        return self.setup_step.kind in KINDS_THAT_NEED_A_NEW_LOGIN


##
## === FIND
##


def find_pending_steps(
    *,
    plan: setup_plan.SetupPlan,
    selected_configs: config_inventory.SelectedConfigs,
    paths: machine_paths.MachinePaths,
) -> tuple[PendingStep, ...]:
    """
    Return the setup steps in the plan that are not done yet; this only looks, and changes nothing.

    Before the program of a config is installed, its steps count as not done.
    """
    pending_steps: list[PendingStep] = []
    for action in plan.actions:
        if (action.setup_step is not None) and (action.config_name is not None):
            cmds = _get_cmds(
                setup_step=action.setup_step,
                config_dir=paths.repo_dir / selected_configs[action.config_name].config_dir,
                paths=paths,
            )
            step_is_pending = len(cmds) > 0
            if step_is_pending:
                pending_step = PendingStep(
                    config_name=action.config_name,
                    setup_step=action.setup_step,
                    cmds=cmds,
                )
                pending_steps.append(pending_step)
    return tuple(pending_steps)


def _get_cmds(
    *,
    setup_step: config_manifest.SetupStep,
    config_dir: Path,
    paths: machine_paths.MachinePaths,
) -> Cmds:
    """Return the commands that are left to run for one step; none when it is done."""
    arguments = setup_step.arguments
    match setup_step.kind:
        case config_manifest.SetupStepKind.JOIN_GROUP:
            return _get_join_group_cmds(group=arguments["group"])
        case config_manifest.SetupStepKind.GENERATE_LOCALE:
            return _get_generate_locale_cmds(locale=arguments["locale"])
        case config_manifest.SetupStepKind.ENABLE_SERVICE:
            return _get_enable_service_cmds(service=arguments["service"])
        case config_manifest.SetupStepKind.START_AT_LOGIN:
            return _get_start_at_login_cmds(
                desktop_file=arguments["desktop_file"],
                autostart_dir=paths.get_target_path(target=AUTOSTART_DIR),
            )
        case config_manifest.SetupStepKind.SET_DESKTOP_SETTING:
            return _get_set_desktop_setting_cmds(
                channel=arguments["channel"],
                setting=arguments["property"],
                value=arguments["value"],
            )
        case config_manifest.SetupStepKind.SET_LOGIN_SHELL:
            return _get_set_login_shell_cmds(shell=arguments["shell"])
        case config_manifest.SetupStepKind.INSTALL_EXTENSIONS:
            return _get_install_extensions_cmds(
                command=arguments["command"],
                extensions_path=config_dir / arguments["file"],
            )
        case config_manifest.SetupStepKind.CLONE_TMUX_PLUGINS:
            return _get_clone_tmux_plugins_cmds(
                plugin_list_path=config_dir / arguments["file"],
                plugins_dir=paths.get_target_path(target=arguments["target"]),
            )


##
## === COMMANDS OF EACH KIND
##


def _get_user_name() -> str:
    return pwd.getpwuid(os.getuid()).pw_name


def _get_join_group_cmds(
    *,
    group: str,
) -> Cmds:
    user_name = _get_user_name()
    ## naming the user asks for the saved groups; without it, `id` gives those of this login.
    joined_groups = _query(cmd_parts=["id", "-nG", user_name]).split()
    if group in joined_groups:
        return ()
    else:
        return (("sudo", "usermod", "--append", "--groups", group, user_name), )


def _get_generate_locale_cmds(
    *,
    locale: str,
) -> Cmds:
    generated_locales = [
        _simplify_locale(locale=_line) for _line in _query(cmd_parts=["locale", "-a"]).splitlines()
    ]
    if _simplify_locale(locale=locale) in generated_locales:
        return ()
    else:
        uncomment_line = rf"s/^# *\({re.escape(locale)} \)/\1/"
        return (
            ("sudo", "sed", "--in-place", uncomment_line, "/etc/locale.gen"),
            ("sudo", "locale-gen"),
        )


def _simplify_locale(
    *,
    locale: str,
) -> str:
    """Return one spelling for a locale, since `en_GB.UTF-8` is listed as `en_GB.utf8`."""
    return locale.lower().replace("-", "")


def _get_enable_service_cmds(
    *,
    service: str,
) -> Cmds:
    service_state = _query(cmd_parts=["systemctl", "--user", "is-enabled", service]).strip()
    if service_state == "enabled":
        return ()
    else:
        return (("systemctl", "--user", "enable", service), )


def _get_start_at_login_cmds(
    *,
    desktop_file: str,
    autostart_dir: Path,
) -> Cmds:
    entry_exists = (autostart_dir / desktop_file).exists()
    if entry_exists:
        return ()
    else:
        return (
            ("mkdir", "-p", str(autostart_dir)),
            ("cp", f"{DESKTOP_FILES_DIR}/{desktop_file}", str(autostart_dir / desktop_file)),
        )


def _get_set_desktop_setting_cmds(
    *,
    channel: str,
    setting: str,
    value: str,
) -> Cmds:
    cmd_parts = ("xfconf-query", "--channel", channel, "--property", setting)
    current_value = _query(cmd_parts=[*cmd_parts]).strip()
    if current_value == value:
        return ()
    else:
        return ((*cmd_parts, "--create", "--type", "string", "--set", value), )


def _get_set_login_shell_cmds(
    *,
    shell: str,
) -> Cmds:
    current_shell_path = pwd.getpwuid(os.getuid()).pw_shell
    if Path(current_shell_path).name == shell:
        return ()
    else:
        return (("sudo", "chsh", "-s", _find_login_shell_path(shell=shell), _get_user_name()), )


def _find_login_shell_path(
    *,
    shell: str,
) -> str:
    """
    Return the path of a shell that may be used to log in, which are the ones in `/etc/shells`.

    Before the shell is installed, this is where its package puts it.
    """
    if LOGIN_SHELLS_PATH.exists():
        listed_paths = LOGIN_SHELLS_PATH.read_text().split()
    else:
        listed_paths = []
    usable_paths = [_path for _path in listed_paths if (Path(_path).name == shell) and Path(_path).exists()]
    found_path = shutil.which(shell)
    if (found_path is not None) and (found_path in usable_paths):
        return found_path
    elif len(usable_paths) > 0:
        return usable_paths[0]
    else:
        return f"/usr/bin/{shell}"


def _get_install_extensions_cmds(
    *,
    command: str,
    extensions_path: Path,
) -> Cmds:
    installed_extensions = _query(cmd_parts=[command, "--list-extensions"]).lower().split()
    return tuple(
        (command, "--install-extension", _extension)
        for _extension in extensions_path.read_text().split()
        if _extension.lower() not in installed_extensions
    )


def _get_clone_tmux_plugins_cmds(
    *,
    plugin_list_path: Path,
    plugins_dir: Path,
) -> Cmds:
    """Return one clone for each `set -g @plugin '<owner>/<name>'` that is missing, tpm itself included."""
    plugins = re.findall(
        r"^set -g @plugin '([^'/]+/[^'/]+)'",
        plugin_list_path.read_text(),
        flags=re.MULTILINE,
    )
    cmds: list[tuple[str, ...]] = []
    for plugin in plugins:
        plugin_dir = plugins_dir / plugin.split("/")[1]
        plugin_exists = plugin_dir.exists()
        if not plugin_exists:
            cmds.append(("git", "clone", "--single-branch", f"https://github.com/{plugin}", str(plugin_dir)))
    return tuple(cmds)


def _query(
    *,
    cmd_parts: list[str],
) -> str:
    """Return what a command prints; a failure counts as not done, as when the program is not installed yet."""
    return manage_shell.query_cmd_and_capture_outcome(cmd_parts=cmd_parts).stdout


##
## === RUN
##


def run_steps(
    *,
    pending_steps: tuple[PendingStep, ...],
) -> tuple[PendingStep, ...]:
    """Run each step, and return those that failed; a step stops at its first failed command."""
    failed_steps: list[PendingStep] = []
    for pending_step in pending_steps:
        has_succeeded = all(
            manage_shell.run_cmd_and_show_output(
                cmd_parts=_cmd,
                raise_error=False,
            ) for _cmd in pending_step.cmds
        )
        if not has_succeeded:
            failed_steps.append(pending_step)
            manage_log.log_outcome(
                f"could not finish a setup step of `{pending_step.config_name}`: {pending_step.description}",
                status=manage_log.OutcomeStatus.FAILURE,
            )
    return tuple(failed_steps)


## } MODULE
