## { MODULE

from pathlib import Path
from scripts.setup._extras.config import SYSTEM_DIR, ExtraConfig

EXTRAS: dict[str, ExtraConfig] = {
    "hpc/scheduler.sh":
    ExtraConfig(
        name="Scheduler aliases",
        source_path=SYSTEM_DIR / "hpc" / "scheduler.sh",
        target_path=Path.home() / ".shell_hpc",
        required_platforms=("linux", "remote", "hpc"),
    ),
}

## } MODULE
