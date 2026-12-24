## { MODULE

##
## === DEPENDENCIES
##

## local
from system_configs.config_pipeline import package_managers
from system_configs.config_pipeline import setup_plan
from system_configs.config_pipeline import system_profile
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import system_state

##
## === RESOLVE
##


def build_setup_plan(
    *,
    selected_configs: config_inventory.SelectedConfigs,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> setup_plan.SetupPlan:
    """
    Turn a filtered config registry into an ordered, host-resolved
    `setup_plan`, or raise an aggregated `ResolutionError` (`PLN-6`): every
    hard-stop cause is collected and reported together, never a partial
    plan. Pure (`PLN-5`): no host access; `state` is always injected.
    """
    chosen, manager_deps, causes = _resolve_install_options(
        selected_configs=selected_configs,
        state=state,
        profile=profile,
    )
    config_dependencies = _build_config_dependencies(
        selected_configs=selected_configs,
        chosen=chosen,
        manager_deps=manager_deps,
    )
    order, cycle_cause = _topological_order(
        config_dependencies=config_dependencies,
    )
    if cycle_cause is not None:
        causes.append(cycle_cause)
    if causes:
        raise config_problems.ResolutionError(
            causes=tuple(sorted(causes)),
        )
    actions = _emit_actions(
        order=order,
        selected_configs=selected_configs,
        chosen=chosen,
        state=state,
    )
    return setup_plan.SetupPlan(
        actions=actions,
    )


##
## === AVENUE SELECTION, AVN
##


def _select_install_option(
    *,
    installs: tuple[config_manifest.InstallOption, ...],
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> config_manifest.InstallOption | None:
    """
    Choose the install option to use, following the `ov#5` precedence ladder
    (`AVN-1`): capability, then the manifest set (binding), then
    `prefer_package_managers`, then manifest order, then the global default
    ranking.

    Returns `None` when no install option survives platform (`AVN-4`) or
    `exclude_package_managers` (`AVN-2`) filtering; that is the `AVN-5` hard-stop
    cause. An install option whose manager is merely absent (not excluded, not
    off-platform) is still returned: `MGR-1`/`MGR-2` decide whether that is
    a bootstrap or a hard-stop, so capability must never be the sole reason
    a subscribed config loses every install_option (`AVN-6` "size one" would
    otherwise be unreachable whenever that one install option's manager is absent,
    which is exactly the case `MGR-2`'s bootstrap example depends on).
    """
    on_platform = tuple(
        install for install in installs if _platform_allows(when=install.when, platform_tags=state.platform_tags)
    )
    not_excluded = tuple(
        install
        for install in on_platform
        if install.when is None or install.when.package_manager is None or install.when.package_manager not in profile.exclude_package_managers
    )
    if not not_excluded:
        return None
    return _rank_install_options(
        installs=not_excluded,
        state=state,
        profile=profile,
    )[0]


def _rank_install_options(
    *,
    installs: tuple[config_manifest.InstallOption, ...],
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> tuple[config_manifest.InstallOption, ...]:
    """
    Order a non-empty, already platform- and exclude-filtered install option set by
    the remaining three ladder actions.

    Capability (action 1) is a soft preference, not elimination, ranked in
    three tiers (`_capability_tier`): present or manager-less, then
    absent-but-subscribed (bootstrappable by `MGR-2`), then
    absent-and-unsubscribed (a dead end at `MGR-3`). Ranking by tier, rather
    than filtering down to the best tier first, means an install_option is never
    dropped outright; the top-ranked entry after sorting is `_select_install_option`'s
    choice, per its docstring. `prefer_package_managers` (action 3) reorders within a
    tier, inert when its target is absent (`AVN-3`). Config-manifest order
    (action 4) is preserved as the stable sort's tie-break; the global default
    ranking (action 5) never actually distinguishes two entries once action 4 has
    run, since list order is already total, but is folded in for
    completeness with `ov#16`.
    """

    def sort_key(
        install: config_manifest.InstallOption,
    ) -> tuple[int, int, int, int]:
        manager = install.when.package_manager if install.when is not None else None
        tier = _capability_tier(
            manager=manager,
            state=state,
            profile=profile,
        )
        preferred = manager is not None and manager in profile.prefer_package_managers
        prefer_rank = profile.prefer_package_managers.index(manager) if preferred and manager is not None else len(profile.prefer_package_managers)
        global_rank = (
            package_managers.DEFAULT_RANKING.index(manager)
            if manager is not None and manager in package_managers.DEFAULT_RANKING
            else len(package_managers.DEFAULT_RANKING)
        )
        return (tier, 0 if preferred else 1, prefer_rank, global_rank)

    ## Python's sort is stable, so equal keys keep `installs`'s incoming
    ## order, which is manifest order (action 4's tie-break).
    return tuple(sorted(installs, key=sort_key))


def _capability_tier(
    *,
    manager: str | None,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> int:
    """
    Rank an install option's manager by usability: present, manager-less, or a base
    manager (0, `MGR-4`: `pacman`/`dnf`/`apt` are assumed present, never
    bootstrapped), absent but subscribed for bootstrap (1, `MGR-2`), absent
    and unsubscribed (2, a dead end at `MGR-3`).

    Distinguishing tiers 1 and 2 is why capability is ranked per install option
    rather than filtered to one present/absent split: with two absent-manager
    install options, only one of them subscribed, picking the unsubscribed one would
    hard-stop even though the subscribed one would have resolved.
    """
    if manager is None or manager in state.package_managers or manager in package_managers.SYSTEM_PACKAGE_MANAGERS:
        return 0
    if manager in profile.package_managers:
        return 1
    return 2


def _platform_allows(
    *,
    when: config_manifest.When | None,
    platform_tags: tuple[str, ...],
) -> bool:
    """A missing `when` or `when.platform_tag` is universal; otherwise the tag must match (`AVN-4`)."""
    if when is None or when.platform_tag is None:
        return True
    return when.platform_tag in platform_tags


def _no_avenue_cause(
    *,
    key: config_inventory.ConfigName,
    installs: tuple[config_manifest.InstallOption, ...],
) -> str:
    """
    Format the `AVN-5` hard-stop cause for a config with no surviving
    install_option.

    Platform mismatch is the only case the manifest's own examples give a
    wording for (`PLN-6`'s `zathura` example): list the platforms its
    install options would have resolved on. Any other reason (every install option's manager
    excluded) has no worked wording to match, so it falls back to a generic
    reason.
    """
    platforms = sorted(
        {install.when.platform_tag for install in installs if install.when is not None and install.when.platform_tag is not None}
    )
    if platforms:
        return f"{key}: only available on [{', '.join(platforms)}]"
    return f"{key}: no available install install option"


##
## === DEPENDENCY AND MANAGER RESOLUTION, DEP AND MGR
##


def _resolve_install_options(
    *,
    selected_configs: config_inventory.SelectedConfigs,
    state: system_state.SystemState,
    profile: system_profile.SystemProfile,
) -> tuple[
    dict[config_inventory.ConfigName, config_manifest.InstallOption],
    dict[config_inventory.ConfigName, set[config_inventory.ConfigName]],
    list[str],
]:
    """
    Choose an install option for every filtered config (`AVN`) and derive the
    implicit manager-bootstrap dependency edges (`MGR-2`).

    A config that fails install option selection (`AVN-5`) or needs an absent,
    unsubscribed manager (`MGR-3`) contributes a cause and is left out of
    the returned install option map; a dependent naming it in `dependencies` simply drops
    that edge (`_build_config_dependencies`) rather than raising a second,
    cascading cause. `config_plan.md` has no worked example for cascading
    failure, so this is the documented, conservative reading.
    """
    chosen: dict[config_inventory.ConfigName, config_manifest.InstallOption] = {}
    manager_deps: dict[config_inventory.ConfigName, set[config_inventory.ConfigName]] = {}
    causes: list[str] = []
    for key in selected_configs.keys():
        manifest = selected_configs[key]
        install_option = _select_install_option(
            installs=manifest.installs,
            state=state,
            profile=profile,
        )
        if install_option is None:
            causes.append(
                _no_avenue_cause(
                    key=key,
                    installs=manifest.installs,
                )
            )
            continue
        manager = install_option.when.package_manager if install_option.when is not None else None
        if manager is not None:
            tier = _capability_tier(
                manager=manager,
                state=state,
                profile=profile,
            )
            if tier == 2:
                causes.append(f"{key}: needs {manager}; absent and not subscribed")
                continue
            if tier == 1:
                manager_deps[key] = {manager}
        chosen[key] = install_option
    return chosen, manager_deps, causes


def _build_config_dependencies(
    *,
    selected_configs: config_inventory.SelectedConfigs,
    chosen: dict[config_inventory.ConfigName, config_manifest.InstallOption],
    manager_deps: dict[config_inventory.ConfigName, set[config_inventory.ConfigName]],
) -> dict[config_inventory.ConfigName, set[config_inventory.ConfigName]]:
    """
    Concept-only `dependencies` edges (`DEP-1`, `DEP-3`) plus the implicit manager
    edges (`MGR-2`, `MGR-5`), restricted to configs that resolved an
    install option; an edge naming a config that failed resolution is dropped, not
    treated as a cycle (see `_resolve_install_options`).
    """
    graph: dict[config_inventory.ConfigName, set[config_inventory.ConfigName]] = {}
    for key in chosen:
        manifest = selected_configs[key]
        needs = {need for need in manifest.dependencies if need in chosen}
        needs |= manager_deps.get(key, set())
        graph[key] = needs
    return graph


def _topological_order(
    *,
    config_dependencies: dict[config_inventory.ConfigName, set[config_inventory.ConfigName]],
) -> tuple[tuple[config_inventory.ConfigName, ...], str | None]:
    """
    Kahn's algorithm, deterministic via an alphabetical tie-break among
    configs with no remaining unresolved need (`DEP-1`, `PLN-4`). Whatever
    is left once nothing is ready is a dependency cycle (`DEP-4`).
    """
    remaining = {key: set(needs) for key, needs in config_dependencies.items()}
    order: list[config_inventory.ConfigName] = []
    while remaining:
        ready = sorted(key for key, needs in remaining.items() if not needs)
        if not ready:
            cycle_members = ", ".join(sorted(remaining))
            return tuple(order), f"dependency cycle among: {cycle_members}"
        for key in ready:
            del remaining[key]
        order.extend(ready)
        for needs in remaining.values():
            needs.difference_update(ready)
    return tuple(order), None


##
## === STEP EMISSION, GRP AND PLN
##


def _emit_actions(
    *,
    order: tuple[config_inventory.ConfigName, ...],
    selected_configs: config_inventory.SelectedConfigs,
    chosen: dict[config_inventory.ConfigName, config_manifest.InstallOption],
    state: system_state.SystemState,
) -> tuple[setup_plan.PlannedAction, ...]:
    """
    Emit actions in topological order (`PLN-3`); within one config, install
    then link or copy (`PLN-2`; `render`/`post-hook` have no schema support
    yet, see `setup_plan.ACTION_KINDS`). A `kind = "config-only"` install option
    emits no install action (`overview.md` "Availability"). Bare-package
    `dependencies` (`DEP-2`) install ahead of the first config that needs them,
    deduplicated globally so a package shared by two configs installs only
    once.

    alternatives teardown (`GRP-2`) is appended after every config's actions,
    not interleaved per group: `SelectedConfigs.configs_to_unlink` carries no
    group or "kept member" association to interleave against, so "after the
    kept member" is read as "after everything," which matches every given
    example (each has exactly one group) without over-claiming a precision
    the data cannot back.
    """
    actions: list[setup_plan.PlannedAction] = []
    installed_packages: set[str] = set()
    for key in order:
        manifest = selected_configs[key]
        bare_packages = sorted(need for need in manifest.dependencies if need not in selected_configs)
        for package in bare_packages:
            if package not in installed_packages:
                actions.append(
                    setup_plan.PlannedAction(
                        kind="install",
                        config_name=None,
                        package=package,
                    )
                )
                installed_packages.add(package)
        install_option = chosen[key]
        if install_option.kind != "config-only":
            actions.append(
                setup_plan.PlannedAction(
                    kind="install",
                    config_name=key,
                    package=None,
                )
            )
        for link in manifest.links:
            if _platform_allows(
                when=link.when,
                platform_tags=state.platform_tags,
            ):
                actions.append(
                    setup_plan.PlannedAction(
                        kind=link.mode,
                        config_name=key,
                        package=None,
                    )
                )
    for key in selected_configs.configs_to_unlink:
        actions.append(
            setup_plan.PlannedAction(
                kind="unlink",
                config_name=key,
                package=None,
            )
        )
    return tuple(actions)


## } MODULE
