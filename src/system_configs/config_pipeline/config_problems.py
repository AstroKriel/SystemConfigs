## { MODULE

##
## === DATA TYPES
##


class ConfigProblemsError(Exception):
    """
    Every problem found in one stage of a run, reported together.

    A stage never stops at its first problem; it collects all of them, then raises this once.
    """

    def __init__(
        self,
        *,
        problems: tuple[str, ...],
    ) -> None:
        self.problems: tuple[str, ...] = problems
        joined_problems = "\n".join(f"  - {_problem}" for _problem in problems)
        super().__init__(f"found {len(problems)} problem(s):\n{joined_problems}")


## } MODULE
