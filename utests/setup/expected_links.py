## { MODULE

##
## === DEPENDENCIES
##

## local
from scripts.setup import save_reference_links

##
## === EXPECTED LINKS
##

## the older scripts write this file into the home folder, and version 2 links it like the others.
RULES_INDEX_TARGET = "~/.rules/README.md"
RULES_INDEX_SOURCE = "configs/rules/README.md"


def load_expected_links(
    *,
    profile_name: str,
) -> dict[str, str]:
    """Return the links of the older scripts, plus the index of the rules where the rules are linked."""
    expected_links = save_reference_links.load_reference_links(profile_name=profile_name)
    rules_are_linked = any(_target.startswith("~/.rules/") for _target in expected_links)
    if rules_are_linked:
        expected_links[RULES_INDEX_TARGET] = RULES_INDEX_SOURCE
    return expected_links


## } MODULE
