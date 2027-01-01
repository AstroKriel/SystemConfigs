## { SCRIPT

##
## === DEPENDENCIES
##

## stdlib
import dataclasses
import shlex

from dataclasses import dataclass
from pathlib import Path

## third-party
from huginn import (
    cmd_args,
    manage_cli,
    manage_log,
    manage_shell,
)

## local
from system_configs import project_dirs
from system_configs.config_pipeline import (
    build_setup_plan,
    change_links,
    compare_links,
    config_inventory,
    config_problems,
    detect_system_state,
    discover_configs,
    generated_files,
    install_packages,
    link_record,
    load_system_profile,
    machine_paths,
    package_managers,
    select_configs,
    setup_plan,
    setup_steps,
    system_profile,
)

##
## === CONSTANTS
##

TOOL_NAME: str = "system-configs"
PROFILE_FILENAME: str = "this-system.toml"

##
## === DATA TYPES
##


@dataclass(frozen=True)
class _Differences:
    """
    How the files on this machine differ from a plan.

    Fields
    ---
    - `compared_files`:
        Every generated file, including those already up to date.

    - `compared_links`:
        Every planned link, including those already in place.

    - `links_to_remove`:
        Links of a planned config that its manifest no longer has, and links of the alternatives
        that the profile did not choose.

    - `targets_passed_over`:
        Targets outside the home folder, when the home folder is not the real one.
    """

    compared_files: tuple[generated_files.ComparedFile, ...]
    compared_links: tuple[compare_links.ComparedLink, ...]
    links_to_remove: tuple[link_record.RecordedLink, ...]
    targets_passed_over: tuple[str, ...]

    @property
    def outdated_files(
        self,
    ) -> tuple[generated_files.ComparedFile, ...]:
        return self._get_files(file_state=generated_files.FileState.OUTDATED)

    @property
    def files_changed_outside(
        self,
    ) -> tuple[generated_files.ComparedFile, ...]:
        return self._get_files(file_state=generated_files.FileState.CHANGED_OUTSIDE)

    def _get_files(
        self,
        *,
        file_state: generated_files.FileState,
    ) -> tuple[generated_files.ComparedFile, ...]:
        return tuple(_file for _file in self.compared_files if _file.file_state is file_state)

    @property
    def links_to_make(
        self,
    ) -> tuple[compare_links.ComparedLink, ...]:
        return tuple(
            _link for _link in self.compared_links
            if _link.target_state is not compare_links.TargetState.IN_PLACE
        )

    @property
    def num_differences(
        self,
    ) -> int:
        return len(self.outdated_files) + len(self.links_to_make) + len(self.links_to_remove)


##
## === LOAD
##


def _load_inventory() -> config_inventory.ConfigInventory:
    return discover_configs.discover_configs(configs_root=project_dirs.SOURCES.root / "configs")


def _find_profile_path(
    *,
    paths: machine_paths.MachinePaths,
) -> Path | None:
    """Return the profile of this machine; a worktree without one of its own uses that of the base clone."""
    for profile_dir in (paths.repo_dir, paths.links_root):
        profile_path = profile_dir / PROFILE_FILENAME
        profile_exists = profile_path.exists()
        if profile_exists:
            return profile_path
    return None


def _load_profile(
    *,
    paths: machine_paths.MachinePaths,
) -> system_profile.SystemProfile:
    profile_path = _find_profile_path(paths=paths)
    if profile_path is None:
        raise FileNotFoundError(
            f"`{PROFILE_FILENAME}` not found; choose a profile with "
            f"`ln -s config-profiles/<profile-name>.toml {PROFILE_FILENAME}` in {paths.links_root}.",
        )
    return load_system_profile.load_system_profile(profile_path=profile_path)


##
## === COMPARE THE MACHINE WITH A PLAN
##


def _find_differences(
    *,
    plan: setup_plan.SetupPlan,
    planned_names: tuple[config_inventory.ConfigName, ...],
    inventory: config_inventory.ConfigInventory,
    paths: machine_paths.MachinePaths,
) -> _Differences:
    """
    Compare every file the plan covers, and raise every problem together; nothing is changed.

    `planned_names` are the configs that the plan covers in full, so any other link of theirs is no
    longer wanted.
    """
    problems: list[str] = []
    compared_files: list[generated_files.ComparedFile] = []
    written_texts = generated_files.load_written_texts(record_path=paths.generated_files_record_path)
    for action in plan.actions:
        if (action.generated_file is not None) and (action.config_name is not None):
            output_path = paths.links_root / action.generated_file.output_path
            try:
                compared_file = generated_files.compare_file(
                    config_name=action.config_name,
                    source_dir=paths.repo_dir / action.generated_file.source_path,
                    output_path=output_path,
                    written_text=written_texts.get(str(output_path)),
                )
            except ValueError as error:
                problems.append(str(error))
            else:
                compared_files.append(compared_file)
    all_compared_links = compare_links.compare_links(
        actions=plan.actions,
        paths=paths,
    )
    ## a link that needs `sudo` is outside any home folder, so a run with a temporary one must not make it.
    compared_links = tuple(
        _link for _link in all_compared_links if paths.home_is_real or (not _link.requires_sudo)
    )
    targets_passed_over = tuple(
        str(_link.target_path)
        for _link in all_compared_links
        if (not paths.home_is_real) and _link.requires_sudo
    )
    problems.extend(
        compare_links.find_link_problems(
            compared_links=compared_links,
            paths=paths,
        ),
    )
    problems_were_found = len(problems) > 0
    if problems_were_found:
        raise config_problems.ConfigProblemsError(problems=tuple(problems))
    return _Differences(
        compared_files=tuple(compared_files),
        compared_links=compared_links,
        links_to_remove=_find_links_to_remove(
            plan=plan,
            planned_names=planned_names,
            compared_links=compared_links,
            inventory=inventory,
            paths=paths,
        ),
        targets_passed_over=targets_passed_over,
    )


def _find_links_to_remove(
    *,
    plan: setup_plan.SetupPlan,
    planned_names: tuple[config_inventory.ConfigName, ...],
    compared_links: tuple[compare_links.ComparedLink, ...],
    inventory: config_inventory.ConfigInventory,
    paths: machine_paths.MachinePaths,
) -> tuple[link_record.RecordedLink, ...]:
    record = link_record.load_link_record(record_path=paths.link_record_path)
    planned_targets = {str(_link.target_path) for _link in compared_links}
    candidate_links = [_link for _link in record.links if _link.config_name in planned_names]
    for action in plan.actions:
        if (action.kind is setup_plan.ActionKind.UNLINK) and (action.config_name is not None):
            candidate_links.extend(
                _get_links_made(
                    config_name=action.config_name,
                    inventory=inventory,
                    record=record,
                    paths=paths,
                ),
            )
    return tuple(_link for _link in candidate_links if _link.target_path not in planned_targets)


def _get_planned_names(
    *,
    plan: setup_plan.SetupPlan,
    selected_configs: config_inventory.SelectedConfigs,
) -> tuple[config_inventory.ConfigName, ...]:
    return tuple(_name for _name in selected_configs.config_names if _name not in plan.skipped_configs)


def _get_links_made(
    *,
    config_name: config_inventory.ConfigName,
    inventory: config_inventory.ConfigInventory,
    record: link_record.LinkRecord,
    paths: machine_paths.MachinePaths,
) -> tuple[link_record.RecordedLink, ...]:
    """
    Return the links of a config that are on this machine.

    The older setup scripts kept no record, so a link that is not recorded counts when it leads to
    the source in the manifest.
    """
    links_made = list(record.get_config_links(config_name=config_name))
    if config_name in inventory:
        config = inventory[config_name]
        for link in config.manifest.links:
            source_path = paths.links_root / config_inventory.get_repo_path(
                config=config,
                path=link.source_path,
            )
            target_path = paths.get_target_path(target=link.target_path)
            target_is_recorded = record.find_link(target_path=str(target_path)) is not None
            target_is_linked = compare_links.check_is_link(
                source_path=source_path,
                target_path=target_path,
            )
            if target_is_linked and not target_is_recorded:
                link_made = link_record.RecordedLink(
                    config_name=config_name,
                    source_path=str(source_path),
                    target_path=str(target_path),
                    requires_sudo=link.requires_sudo,
                )
                links_made.append(link_made)
    return tuple(links_made)


##
## === SHOW
##


def _show_differences(
    *,
    differences: _Differences,
) -> None:
    for outdated_file in differences.outdated_files:
        manage_log.log_note(
            f"`{outdated_file.config_name}`: generated file is out of date: {outdated_file.output_path}",
        )
    for compared_link in differences.links_to_make:
        state_text = _describe_state(compared_link=compared_link)
        manage_log.log_note(f"`{compared_link.config_name}`: {state_text}: {compared_link.target_path}")
    for recorded_link in differences.links_to_remove:
        manage_log.log_note(
            f"`{recorded_link.config_name}`: link is no longer wanted: {recorded_link.target_path}",
        )


def _show_files_changed_outside(
    *,
    differences: _Differences,
) -> None:
    for changed_file in differences.files_changed_outside:
        manage_log.log_note(
            f"`{changed_file.config_name}`: left alone, since another program changed it: {changed_file.output_path}",
            items={
                str(_number): _text
                for _number, _text in enumerate(changed_file.differences, start=1)
            },
        )
        manage_log.log_note(
            f"to keep these, add them to {changed_file.source_dir}; to drop them, delete the generated file; "
            "then run `apply`",
        )


def _describe_state(
    *,
    compared_link: compare_links.ComparedLink,
) -> str:
    match compared_link.target_state:
        case compare_links.TargetState.IN_PLACE:
            return "link is in place"
        case compare_links.TargetState.MISSING:
            return "link is missing"
        case compare_links.TargetState.OUTDATED:
            return "link leads to the wrong place"
        case compare_links.TargetState.OCCUPIED:
            return "something else is there, and would be backed up"


def _show_what_is_left_out(
    *,
    plan: setup_plan.SetupPlan,
    differences: _Differences,
    selected_configs: config_inventory.SelectedConfigs,
    paths: machine_paths.MachinePaths,
) -> None:
    """Say what the run will not touch, and why."""
    _show_files_changed_outside(differences=differences)
    for config_name in plan.skipped_configs:
        manage_log.log_note(f"`{config_name}`: skipped, since its program is not installed")
    for target in differences.targets_passed_over:
        manage_log.log_note(f"passed over, since the home folder is not the real one: {target}")
    record = link_record.load_link_record(record_path=paths.link_record_path)
    names_in_plan = {*selected_configs.config_names, *selected_configs.configs_to_unlink}
    names_not_in_profile = sorted({_link.config_name for _link in record.links} - names_in_plan)
    for config_name in names_not_in_profile:
        manage_log.log_note(
            f"`{config_name}`: linked, but not in the profile; `{TOOL_NAME} unlink {config_name}` removes its links",
        )


def _show_unlisted_packages(
    *,
    unlisted_packages: dict[package_managers.PackageManager, tuple[str, ...]],
) -> None:
    """Name what a fresh machine would not get back; only `check` says it, since leaving a package out is fine."""
    num_packages = sum(len(_packages) for _packages in unlisted_packages.values())
    packages_were_found = num_packages > 0
    if not packages_were_found:
        return
    manage_log.log_note(
        f"{num_packages} packages are installed but not registered, so a fresh machine will not have them; "
        "add the ones to keep under `[packages]` in the profile",
        items={
            _package_manager: ", ".join(_packages)
            for _package_manager, _packages in unlisted_packages.items()
        },
    )


def _show_installs(
    *,
    install_actions: tuple[setup_plan.PlannedAction, ...],
) -> None:
    """List what is missing, with the exact commands that would install it."""
    installs_are_planned = len(install_actions) > 0
    if not installs_are_planned:
        return
    cmds_by_name: dict[str, str] = {}
    for cmd_parts in install_packages.get_prepare_cmds(install_actions=install_actions):
        cmds_by_name["first"] = shlex.join(cmd_parts)
    for action in install_actions:
        if action.install is not None:
            cmd_parts = install_packages.get_install_cmd(planned_install=action.install)
            cmds_by_name[action.subject] = shlex.join(cmd_parts)
    manage_log.log_note(
        f"{len(install_actions)} packages are missing; these commands install them",
        items=cmds_by_name,
    )


def _show_pending_steps(
    *,
    pending_steps: tuple[setup_steps.PendingStep, ...],
) -> None:
    """List each setup step that is not done, with the exact commands that would do it."""
    for pending_step in pending_steps:
        cmds_by_number = {
            str(_cmd_index + 1): shlex.join(_cmd)
            for _cmd_index, _cmd in enumerate(pending_step.cmds)
        }
        manage_log.log_note(
            f"`{pending_step.config_name}`: setup step is not done: {pending_step.description}",
            items=cmds_by_number,
        )


##
## === CHANGE
##


def _ensure_changes_are_allowed(
    *,
    paths: machine_paths.MachinePaths,
) -> None:
    """Stop a worktree from changing a real home folder; a dry run changes nothing, so it may go on."""
    is_dry_run = manage_cli.get_built_in_params().dry_run
    if (not paths.changes_are_allowed) and (not is_dry_run):
        raise RuntimeError(
            f"this is a worktree, and links into it would break when it is removed; run this from {paths.links_root}, "
            "or try it here with `--dry-run` or with `HOME` set to a temporary folder.",
        )


def _write_generated_file(
    *,
    output_path: Path,
    text: str,
    record_path: Path,
) -> None:
    output_path.write_text(text, encoding="utf-8")
    generated_files.save_written_text(
        output_path=output_path,
        text=text,
        record_path=record_path,
    )


def _record_files_up_to_date(
    *,
    differences: _Differences,
    paths: machine_paths.MachinePaths,
) -> None:
    """Record the files that already match, such as those of the older setup scripts, so a later run knows them."""
    for compared_file in differences.compared_files:
        if compared_file.file_state is generated_files.FileState.UP_TO_DATE:
            generated_files.save_written_text(
                output_path=compared_file.output_path,
                text=compared_file.output_path.read_text(encoding="utf-8"),
                record_path=paths.generated_files_record_path,
            )


def _apply_differences(
    *,
    differences: _Differences,
    paths: machine_paths.MachinePaths,
) -> None:
    for outdated_file in differences.outdated_files:
        manage_shell.run_fn(
            fn=_write_generated_file,
            purpose=f"merge the source files of `{outdated_file.config_name}` into one",
            fn_kwargs={
                "output_path": outdated_file.output_path,
                "text": outdated_file.new_text,
                "record_path": paths.generated_files_record_path,
            },
            items={"file": outdated_file.output_path},
        )
    is_dry_run = manage_cli.get_built_in_params().dry_run
    if not is_dry_run:
        _record_files_up_to_date(
            differences=differences,
            paths=paths,
        )
    for recorded_link in differences.links_to_remove:
        change_links.remove_link(
            recorded_link=recorded_link,
            record_path=paths.link_record_path,
        )
    for compared_link in differences.compared_links:
        change_links.make_link(
            compared_link=compared_link,
            record_path=paths.link_record_path,
        )


def _ask_to_change_machine(
    *,
    install_actions: tuple[setup_plan.PlannedAction, ...],
    pending_steps: tuple[setup_steps.PendingStep, ...],
) -> bool:
    """Show the installs and setup steps, and return whether the user agrees; `True` when there are none."""
    descriptions: list[str] = []
    num_installs = len(install_actions)
    num_pending_steps = len(pending_steps)
    if num_installs > 0:
        descriptions.append(f"install {num_installs} packages")
    if num_pending_steps > 0:
        descriptions.append(f"run {num_pending_steps} setup steps")
    nothing_to_ask = len(descriptions) == 0
    if nothing_to_ask:
        return True
    _show_installs(install_actions=install_actions)
    _show_pending_steps(pending_steps=pending_steps)
    is_dry_run = manage_cli.get_built_in_params().dry_run
    if is_dry_run:
        return True
    return manage_log.ask(
        f"{' and '.join(descriptions)}, and link the configs?",
        input_value_type=cmd_args.InputValueTypes.YES_OR_NO,
    )


def _leave_out_configs(
    *,
    plan: setup_plan.SetupPlan,
    config_names: tuple[config_inventory.ConfigName, ...],
) -> setup_plan.SetupPlan:
    """Return the plan without any action on `config_names`, which count as skipped instead."""
    return dataclasses.replace(
        plan,
        actions=tuple(_action for _action in plan.actions if _action.config_name not in config_names),
        skipped_configs=(*plan.skipped_configs, *config_names),
    )


def _run_pending_steps(
    *,
    plan: setup_plan.SetupPlan,
    selected_configs: config_inventory.SelectedConfigs,
    paths: machine_paths.MachinePaths,
) -> tuple[tuple[setup_steps.PendingStep, ...], tuple[setup_steps.PendingStep, ...]]:
    """
    Run the setup steps that are not done, and return those that were run and those that failed.

    This looks again at what is not done, since the paths of a program are only known once it is
    installed. A step also fails when its commands ran but it still is not done.
    """
    pending_steps = setup_steps.find_pending_steps(
        plan=plan,
        selected_configs=selected_configs,
        paths=paths,
    )
    failed_steps = setup_steps.run_steps(pending_steps=pending_steps)
    steps_were_run = (len(pending_steps) > 0) and (not manage_cli.get_built_in_params().dry_run)
    if steps_were_run:
        failed_steps = setup_steps.find_pending_steps(
            plan=plan,
            selected_configs=selected_configs,
            paths=paths,
        )
        steps_need_new_login = any(
            _step.needs_new_login for _step in pending_steps if _step not in failed_steps
        )
        if steps_need_new_login:
            manage_log.log_note("log out and back in for every setup step to take effect")
    return pending_steps, failed_steps


def _log_applied(
    *,
    differences: _Differences,
    paths: machine_paths.MachinePaths,
    num_installs: int = 0,
    num_steps: int = 0,
) -> None:
    num_changes = differences.num_differences + num_installs + num_steps
    if num_changes == 0:
        manage_log.log_outcome(
            "everything was already in place",
            status=manage_log.OutcomeStatus.SKIPPED,
            items={"links": len(differences.compared_links)},
        )
    else:
        manage_log.log_outcome(
            "linked the configs",
            status=manage_log.OutcomeStatus.SUCCESS,
            items={
                "links made": len(differences.links_to_make),
                "links already in place": len(differences.compared_links) - len(differences.links_to_make),
                "links removed": len(differences.links_to_remove),
                "files generated": len(differences.outdated_files),
                "packages installed": num_installs,
                "setup steps done": num_steps,
                "link record": paths.link_record_path,
            },
        )


##
## === CMDS
##


def list_configs() -> None:
    manage_log.log_task("listing every config")
    paths = machine_paths.find_machine_paths(repo_dir=project_dirs.SOURCES.root)
    inventory = _load_inventory()
    record = link_record.load_link_record(record_path=paths.link_record_path)
    profile_path = _find_profile_path(paths=paths)
    if profile_path is None:
        manage_log.log_note(f"no `{PROFILE_FILENAME}`, so no config is chosen for this machine yet")
        selected_names: tuple[str, ...] = ()
    else:
        selected_configs = select_configs.select_configs(
            inventory=inventory,
            profile=_load_profile(paths=paths),
        )
        selected_names = selected_configs.config_names
    use_by_name: dict[str, str] = {}
    for config in inventory.configs:
        config_is_linked = any(_link.config_name == config.config_name for _link in record.links)
        if config.config_name in selected_names:
            use_by_name[config.config_name] = "used on this machine"
        elif config_is_linked:
            use_by_name[config.config_name] = "linked, but not in the profile"
        else:
            use_by_name[config.config_name] = "not used"
    manage_log.log_outcome(
        f"found {len(inventory)} configs, {len(selected_names)} of them used on this machine",
        status=manage_log.OutcomeStatus.SUCCESS,
        items=use_by_name,
    )


def check() -> None:
    manage_log.log_task("checking the manifests, the profile and this machine")
    paths = machine_paths.find_machine_paths(repo_dir=project_dirs.SOURCES.root)
    inventory = _load_inventory()
    profile = _load_profile(paths=paths)
    selected_configs = select_configs.select_configs(
        inventory=inventory,
        profile=profile,
    )
    state = detect_system_state.detect_system_state(
        configs=selected_configs.configs,
        profile=profile,
    )
    plan = build_setup_plan.build_setup_plan(
        selected_configs=selected_configs,
        state=state,
        profile=profile,
    )
    differences = _find_differences(
        plan=plan,
        planned_names=_get_planned_names(
            plan=plan,
            selected_configs=selected_configs,
        ),
        inventory=inventory,
        paths=paths,
    )
    install_actions = install_packages.get_install_actions(plan=plan)
    _show_installs(install_actions=install_actions)
    pending_steps = setup_steps.find_pending_steps(
        plan=plan,
        selected_configs=selected_configs,
        paths=paths,
    )
    _show_pending_steps(pending_steps=pending_steps)
    _show_differences(differences=differences)
    _show_what_is_left_out(
        plan=plan,
        differences=differences,
        selected_configs=selected_configs,
        paths=paths,
    )
    _show_unlisted_packages(
        unlisted_packages=build_setup_plan.find_unlisted_packages(
            selected_configs=selected_configs,
            state=state,
            profile=profile,
        ),
    )
    manage_log.log_outcome(
        "checked this machine; nothing was changed",
        status=manage_log.OutcomeStatus.SUCCESS,
        items={
            "configs": len(selected_configs),
            "links in place": len(differences.compared_links) - len(differences.links_to_make),
            "links to make": len(differences.links_to_make),
            "links to remove": len(differences.links_to_remove),
            "files to generate": len(differences.outdated_files),
            "files changed by another program": len(differences.files_changed_outside),
            "packages to install": len(install_actions),
            "setup steps to run": len(pending_steps),
        },
    )


def apply(
    *,
    links_only: bool,
) -> None:
    manage_log.log_task("bringing this machine in line with its profile")
    paths = machine_paths.find_machine_paths(repo_dir=project_dirs.SOURCES.root)
    _ensure_changes_are_allowed(paths=paths)
    inventory = _load_inventory()
    profile = _load_profile(paths=paths)
    if not paths.home_is_real:
        manage_log.log_note(
            "the home folder is not the real one, so nothing outside it is installed or set up",
        )
    selected_configs = select_configs.select_configs(
        inventory=inventory,
        profile=profile,
    )
    plan = build_setup_plan.build_setup_plan(
        selected_configs=selected_configs,
        state=detect_system_state.detect_system_state(
            configs=selected_configs.configs,
            profile=profile,
        ),
        profile=profile,
        links_only=links_only or (not paths.home_is_real),
    )
    ## this finds every problem with the links, so that nothing is installed if there is one.
    _find_differences(
        plan=plan,
        planned_names=_get_planned_names(
            plan=plan,
            selected_configs=selected_configs,
        ),
        inventory=inventory,
        paths=paths,
    )
    install_actions = install_packages.get_install_actions(plan=plan)
    is_confirmed = _ask_to_change_machine(
        install_actions=install_actions,
        pending_steps=setup_steps.find_pending_steps(
            plan=plan,
            selected_configs=selected_configs,
            paths=paths,
        ),
    )
    if not is_confirmed:
        manage_log.log_outcome(
            "nothing was changed; use `--links-only` to only link the configs",
            status=manage_log.OutcomeStatus.SKIPPED,
        )
        return
    failed_names = install_packages.install_packages(
        install_actions=install_actions,
        selected_configs=selected_configs,
    )
    blocked_configs = install_packages.find_blocked_configs(
        failed_names=failed_names,
        selected_configs=selected_configs,
    )
    num_installs = len(
        [_action for _action in install_actions if _action.subject not in (*failed_names, *blocked_configs)],
    )
    plan = _leave_out_configs(
        plan=plan,
        config_names=blocked_configs,
    )
    ## an install may have put files where the links go, so this looks again.
    differences = _find_differences(
        plan=plan,
        planned_names=_get_planned_names(
            plan=plan,
            selected_configs=selected_configs,
        ),
        inventory=inventory,
        paths=paths,
    )
    _apply_differences(
        differences=differences,
        paths=paths,
    )
    _show_what_is_left_out(
        plan=plan,
        differences=differences,
        selected_configs=selected_configs,
        paths=paths,
    )
    steps_run, failed_steps = _run_pending_steps(
        plan=plan,
        selected_configs=selected_configs,
        paths=paths,
    )
    _log_applied(
        differences=differences,
        paths=paths,
        num_installs=num_installs,
        num_steps=len(steps_run) - len(failed_steps),
    )
    _ensure_nothing_failed(
        failed_names=failed_names,
        failed_steps=failed_steps,
    )


def _ensure_nothing_failed(
    *,
    failed_names: tuple[str, ...],
    failed_steps: tuple[setup_steps.PendingStep, ...],
) -> None:
    """End the run with one error that names every install and setup step that failed."""
    failures: list[str] = []
    installs_failed = len(failed_names) > 0
    if installs_failed:
        joined_names = ", ".join(f"`{_name}`" for _name in failed_names)
        failures.append(f"these could not be installed, so what needs them was not linked: {joined_names}")
    steps_failed = len(failed_steps) > 0
    if steps_failed:
        joined_steps = ", ".join(f"`{_step.description}` of `{_step.config_name}`" for _step in failed_steps)
        failures.append(f"these setup steps are still not done: {joined_steps}")
    something_failed = installs_failed or steps_failed
    if something_failed:
        raise RuntimeError(f"{'; '.join(failures)}.")


def link(
    *,
    config_name: str,
) -> None:
    manage_log.log_task(f"linking `{config_name}`")
    paths = machine_paths.find_machine_paths(repo_dir=project_dirs.SOURCES.root)
    _ensure_changes_are_allowed(paths=paths)
    inventory = _load_inventory()
    if config_name not in inventory:
        raise ValueError(f"config not found: `{config_name}`; `{TOOL_NAME} list-configs` shows every config.")
    plan = setup_plan.SetupPlan(
        actions=tuple(
            build_setup_plan.plan_files(
                config=inventory[config_name],
                profile=_load_profile(paths=paths),
            ),
        ),
    )
    differences = _find_differences(
        plan=plan,
        planned_names=(config_name, ),
        inventory=inventory,
        paths=paths,
    )
    _show_files_changed_outside(differences=differences)
    config_has_links = (len(differences.compared_links) + len(differences.links_to_remove)) > 0
    if not config_has_links:
        manage_log.log_outcome(
            "this config has nothing to link on this machine",
            status=manage_log.OutcomeStatus.SKIPPED,
        )
        return
    _apply_differences(
        differences=differences,
        paths=paths,
    )
    _log_applied(
        differences=differences,
        paths=paths,
    )


def unlink(
    *,
    config_name: str,
) -> None:
    manage_log.log_task(f"unlinking `{config_name}`")
    paths = machine_paths.find_machine_paths(repo_dir=project_dirs.SOURCES.root)
    _ensure_changes_are_allowed(paths=paths)
    inventory = _load_inventory()
    record = link_record.load_link_record(record_path=paths.link_record_path)
    links_made = _get_links_made(
        config_name=config_name,
        inventory=inventory,
        record=record,
        paths=paths,
    )
    links_were_made = len(links_made) > 0
    if (config_name not in inventory) and (not links_were_made):
        raise ValueError(f"config not found: `{config_name}`; `{TOOL_NAME} list-configs` shows every config.")
    if not links_were_made:
        manage_log.log_outcome("this config is not linked", status=manage_log.OutcomeStatus.SKIPPED)
        return
    links_removed = [
        change_links.remove_link(
            recorded_link=_link,
            record_path=paths.link_record_path,
        ) for _link in links_made
    ]
    manage_log.log_outcome(
        f"unlinked `{config_name}`",
        status=manage_log.OutcomeStatus.SUCCESS,
        items={"links removed": sum(links_removed)},
    )


##
## === SHARED ARGUMENTS
##

_CONFIG_NAME_ARG = cmd_args.PositionalArgument(
    param_name="config_name",
    description=f"the name of a config, as `{TOOL_NAME} list-configs` shows it",
    input_value_type=cmd_args.InputValueTypes.TEXT,
)

##
## === COMMAND TABLE
##

## --- LOOK

_LIST_CONFIGS_CMD = manage_cli.Command(
    name="list-configs",
    description="show every config, and which ones this machine uses",
    fn=list_configs,
)

_CHECK_CMD = manage_cli.Command(
    name="check",
    description="check every manifest and the profile, and show how this machine differs",
    fn=check,
)

## --- CHANGE

_APPLY_CMD = manage_cli.Command(
    name="apply",
    description="install and set up what is missing, after asking, and link every config in the profile",
    fn=apply,
    args=[
        cmd_args.FlagArgument(
            long_arg_name="links-only",
            description="link every config, without installs or setup steps",
        ),
    ],
)

_LINK_CMD = manage_cli.Command(
    name="link",
    description="link one config, to try it out",
    fn=link,
    args=[_CONFIG_NAME_ARG],
)

_UNLINK_CMD = manage_cli.Command(
    name="unlink",
    description="remove the links of one config, and put back what was there before",
    fn=unlink,
    args=[_CONFIG_NAME_ARG],
)

## --- GROUPS

_LOOK_GROUP = manage_cli.CommandGroup(
    title="Look",
    cmds=[
        _LIST_CONFIGS_CMD,
        _CHECK_CMD,
    ],
)

_CHANGE_GROUP = manage_cli.CommandGroup(
    title="Change",
    cmds=[
        _APPLY_CMD,
        _LINK_CMD,
        _UNLINK_CMD,
    ],
)

COMMAND_LINE_TOOL = manage_cli.CommandLineTool(
    name=TOOL_NAME,
    description="sets up this machine from the configs in this repo",
    cmd_groups=[
        _LOOK_GROUP,
        _CHANGE_GROUP,
    ],
)

##
## === PROGRAM MAIN
##


def main() -> None:
    log_file_path = manage_log.get_home_log_file_path(tool_name=TOOL_NAME)
    manage_log.set_log_file_path(log_file_path=log_file_path)
    try:
        manage_cli.run_cli(command_line_tool=COMMAND_LINE_TOOL)
    except config_problems.ConfigProblemsError as error:
        manage_log.exit_with_error(f"nothing was changed; {error}")
    except (FileNotFoundError, RuntimeError, ValueError) as error:
        manage_log.exit_with_error(str(error))


##
## === ENTRY POINT
##

if __name__ == "__main__":
    main()

## } SCRIPT
