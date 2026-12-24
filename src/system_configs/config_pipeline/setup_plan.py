## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from dataclasses import dataclass

##
## === CONSTANTS
##

## `PLN-1`. `render` and `post-hook` have no schema support yet
## (`config_manifest.py` parses only `install` and `link`); `build_setup_plan`
## never emits them today, but the kind set is declared in full so a future
## schema addition does not also need a `setup_plan.py` change.
ACTION_KINDS = ("install", "generate", "link", "copy", "setup-step", "unlink")

##
## === TYPES
##


@dataclass(frozen=True)
class PlannedAction:
    """
    One ordered `setup_plan` action (`PLN-1`).

    Exactly one of `config_name` or `package` is set: a bare-package `install` step
    carries `package` (`DEP-2`); every other step, including a config `install`,
    is config-scoped and carries `config_name`.
    """

    kind: str
    config_name: str | None
    package: str | None


@dataclass(frozen=True)
class SetupPlan:
    """
    The flat, ordered, host-resolved action sequence `build_setup_plan` produces
    (`PLN`); the third and final pipeline artefact (`ov#19`, "no third
    artefact" other than this and the config inventory).

    Deterministic (`PLN-4`, `PLN-5`): identical `(selected_configs,
    system_state, profile)` inputs yield byte-identical `actions`.
    """

    actions: tuple[PlannedAction, ...]


## } MODULE
