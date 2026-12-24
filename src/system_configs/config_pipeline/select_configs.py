## { MODULE

##
## === DEPENDENCIES
##

## local
from system_configs.config_pipeline import system_profile
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_problems

##
## === FILTER
##


def select_configs(
    *,
    inventory: config_inventory.ConfigInventory,
    profile: system_profile.SystemProfile,
) -> config_inventory.SelectedConfigs:
    """
    Restrict the registry to the profile's subscriptions plus their config
    `dependencies`-closure (`FIL`).

    Pure and host-free (`FIL-7`): consults no host state and raises only the
    host-free faults `SubscriptionError` (`FIL-2`) and `AlternativesError`
    (`FIL-4`), gathered and reported together (`ov#4`). Bare-package `dependencies`
    are recorded on their config, never pulled in as members (`FIL-3`). Each
    subscribed alternatives member's unsubscribed sibling is recorded on
    `SelectedConfigs.configs_to_unlink`, for `build_setup_plan` to emit as
    derived teardown (`FIL-4`, `ov#15`).
    """
    subscriptions = profile.subscriptions
    collected_errors: list[config_problems.ConfigPipelineError] = []
    unknown_keys = tuple(key for key in subscriptions if key not in inventory)
    if unknown_keys:
        collected_errors.append(
            config_problems.SubscriptionError(
                unknown_keys=unknown_keys,
            )
        )
    known_keys = tuple(key for key in subscriptions if key in inventory)
    collected_errors.extend(
        _find_alternatives_errors(
            subscribed=known_keys,
            inventory=inventory,
        )
    )
    if collected_errors:
        raise config_problems.AggregatedConfigError(
            errors=tuple(collected_errors),
        )
    member_keys = _compute_needs_closure(
        subscribed=subscriptions,
        inventory=inventory,
    )
    entries = tuple(
        sorted(
            ((key, inventory[key]) for key in member_keys),
            key=lambda item: item[0],
        )
    )
    configs_to_unlink = _find_configs_to_unlink(
        subscribed=known_keys,
        inventory=inventory,
    )
    return config_inventory.SelectedConfigs(
        entries=entries,
        configs_to_unlink=configs_to_unlink,
    )


##
## === CLOSURE AND CHOICE GROUPS
##


def _compute_needs_closure(
    *,
    subscribed: tuple[config_inventory.ConfigName, ...],
    inventory: config_inventory.ConfigInventory,
) -> set[config_inventory.ConfigName]:
    """
    Grow the subscribed set by following `dependencies` edges that are themselves
    configs, recursively (`FIL-3`).

    A `dependencies` target absent from the registry is a bare package: it stays
    recorded on the config's `ConfigManifest` and is not added as a member.
    """
    members: set[config_inventory.ConfigName] = set()
    pending = list(subscribed)
    while pending:
        key = pending.pop()
        if key in members:
            continue
        members.add(key)
        for need in inventory[key].dependencies:
            if need in inventory and need not in members:
                pending.append(need)
    return members


def _find_configs_to_unlink(
    *,
    subscribed: tuple[config_inventory.ConfigName, ...],
    inventory: config_inventory.ConfigInventory,
) -> tuple[config_inventory.ConfigName, ...]:
    """
    Find each subscribed alternatives member's unsubscribed sibling(s) in the
    same `alternatives`, for `build_setup_plan` to emit as derived teardown (`FIL-4`).

    Runs after `_find_alternatives_errors` passes, so at most one subscribed
    key per group is assumed; every other config sharing that group is a
    teardown target.
    """
    subscribed_group_by_key = {
        key: inventory[key].alternatives for key in subscribed if inventory[key].alternatives is not None
    }
    subscribed_groups = set(subscribed_group_by_key.values())
    if not subscribed_groups:
        return ()
    configs_to_unlink = {
        key
        for key, manifest in inventory.as_map().items()
        if manifest.alternatives in subscribed_groups and key not in subscribed_group_by_key
    }
    return tuple(sorted(configs_to_unlink))


def _find_alternatives_errors(
    *,
    subscribed: tuple[config_inventory.ConfigName, ...],
    inventory: config_inventory.ConfigInventory,
) -> tuple[config_problems.AlternativesError, ...]:
    """Report each choice `alternatives` with more than one subscribed member (`FIL-4`)."""
    members_by_group: dict[str, list[config_inventory.ConfigName]] = {}
    for key in subscribed:
        group = inventory[key].alternatives
        if group is not None:
            members_by_group.setdefault(group, []).append(key)
    return tuple(
        config_problems.AlternativesError(
            group=group,
            members=tuple(sorted(members)),
        )
        for group, members in sorted(members_by_group.items())
        if len(members) > 1
    )


## } MODULE
