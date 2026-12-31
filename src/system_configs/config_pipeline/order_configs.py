## { MODULE

##
## === DEPENDENCIES
##

## local
from system_configs.config_pipeline import config_inventory
from system_configs.config_pipeline import config_problems

##
## === ORDER
##


def order_configs(
    *,
    dependencies_by_name: dict[config_inventory.ConfigName, set[config_inventory.ConfigName]],
) -> tuple[config_inventory.ConfigName, ...]:
    """
    Order configs so that each one comes after everything it depends on.

    Configs that are ready at the same time are ordered by name, so the result is always the same.
    Raises if configs depend on each other in a loop.
    """
    remaining = {_name: set(_dependencies) for _name, _dependencies in dependencies_by_name.items()}
    ordered_names: list[config_inventory.ConfigName] = []
    while remaining:
        ready_names = sorted(_name for _name, _dependencies in remaining.items() if len(_dependencies) == 0)
        nothing_is_ready = len(ready_names) == 0
        if nothing_is_ready:
            joined_names = ", ".join(f"`{_name}`" for _name in sorted(remaining))
            raise config_problems.ConfigProblemsError(
                problems=(f"configs depend on each other in a loop: {joined_names}.", ),
            )
        for config_name in ready_names:
            del remaining[config_name]
        for unmet_dependencies in remaining.values():
            unmet_dependencies.difference_update(ready_names)
        ordered_names.extend(ready_names)
    return tuple(ordered_names)


## } MODULE
