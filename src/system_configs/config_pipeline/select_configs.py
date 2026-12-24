## { MODULE

##
## === DEPENDENCIES
##

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_problems
from system_configs.config_pipeline import system_profile

##
## === CONSTANTS
##

## the config that `link_rules` in the profile stands for.
RULES_CONFIG_NAME: config_inventory.ConfigName = "rules"

##
## === SELECT
##


def select_configs(
    *,
    inventory: config_inventory.ConfigInventory,
    profile: system_profile.SystemProfile,
) -> config_inventory.SelectedConfigs:
    """
    Pick the configs in the profile, plus the configs they depend on.

    Raises every problem together: names that are not in the inventory, and alternatives that were
    chosen at the same time. A dependency that is not in the inventory is a plain package, so it
    is not a problem and stays on the manifest that names it.
    """
    profile_names = _get_profile_names(
        inventory=inventory,
        profile=profile,
    )
    listed_names = tuple(_name for _name in profile_names if _name in inventory)
    unknown_names = tuple(_name for _name in profile_names if _name not in inventory)
    problems = _find_clashing_alternatives(
        listed_names=listed_names,
        inventory=inventory,
    )
    unknown_names_were_found = len(unknown_names) > 0
    if unknown_names_were_found:
        joined_names = ", ".join(f"`{_name}`" for _name in unknown_names)
        problems.insert(0, f"configs in the profile were not found: {joined_names}.")
    problems_were_found = len(problems) > 0
    if problems_were_found:
        raise config_problems.ConfigProblemsError(problems=tuple(problems))
    selected_names = _add_dependencies(
        listed_names=listed_names,
        inventory=inventory,
    )
    configs_to_unlink = _get_unchosen_alternatives(
        listed_names=listed_names,
        inventory=inventory,
    )
    return config_inventory.SelectedConfigs(
        configs=tuple(inventory[_name] for _name in sorted(selected_names)),
        configs_to_unlink=configs_to_unlink,
    )


def _get_profile_names(
    *,
    inventory: config_inventory.ConfigInventory,
    profile: system_profile.SystemProfile,
) -> tuple[config_inventory.ConfigName, ...]:
    """Return the name of every config the profile lists, sorted, without repeats."""
    names_by_linked_path = {
        config_inventory.get_repo_path(
            config=_config,
            path=_link.source_path,
        ): _config.config_name
        for _config in inventory.configs
        for _link in _config.manifest.links
    }
    profile_names = {*profile.tools, *profile.editors, *profile.package_managers}
    for extra in profile.extras:
        extra_path = _get_extra_path(extra=extra)
        profile_names.add(names_by_linked_path.get(extra_path, extra))
    if profile.shell is not None:
        profile_names.add(profile.shell)
    if profile.link_rules:
        profile_names.add(RULES_CONFIG_NAME)
    return tuple(sorted(profile_names))


def _get_extra_path(
    *,
    extra: str,
) -> str:
    """Return the path that an entry of `extras` stands for, relative to the repo."""
    if extra.startswith("workarounds/"):
        return f"configs/{extra}"
    else:
        return f"configs/system/{extra}"


def _add_dependencies(
    *,
    listed_names: tuple[config_inventory.ConfigName, ...],
    inventory: config_inventory.ConfigInventory,
) -> set[config_inventory.ConfigName]:
    """Return the listed names and every config they depend on, directly or through another config."""
    selected_names: set[config_inventory.ConfigName] = set()
    pending_names = list(listed_names)
    while pending_names:
        config_name = pending_names.pop()
        if config_name not in selected_names:
            selected_names.add(config_name)
            dependencies = inventory[config_name].manifest.dependencies
            pending_names.extend(_dependency for _dependency in dependencies if _dependency in inventory)
    return selected_names


##
## === ALTERNATIVES
##


def _find_clashing_alternatives(
    *,
    listed_names: tuple[config_inventory.ConfigName, ...],
    inventory: config_inventory.ConfigInventory,
) -> list[str]:
    """Return a problem for each set of alternatives that has more than one config in the profile."""
    names_by_alternatives: dict[str, list[config_inventory.ConfigName]] = {}
    for config_name in listed_names:
        alternatives = inventory[config_name].manifest.alternatives
        if alternatives is not None:
            names_by_alternatives.setdefault(alternatives, []).append(config_name)
    problems: list[str] = []
    for alternatives, config_names in sorted(names_by_alternatives.items()):
        names_clash = len(config_names) > 1
        if names_clash:
            joined_names = ", ".join(f"`{_name}`" for _name in sorted(config_names))
            problems.append(f"only one of the `{alternatives}` alternatives can be used; got {joined_names}.")
    return problems


def _get_unchosen_alternatives(
    *,
    listed_names: tuple[config_inventory.ConfigName, ...],
    inventory: config_inventory.ConfigInventory,
) -> tuple[config_inventory.ConfigName, ...]:
    """Return the configs that are alternatives to one in the profile, sorted."""
    chosen_alternatives = {inventory[_name].manifest.alternatives for _name in listed_names}
    chosen_alternatives.discard(None)
    return tuple(
        _config.config_name
        for _config in inventory.configs
        if (_config.manifest.alternatives in chosen_alternatives) and (_config.config_name not in listed_names)
    )


## } MODULE
