## { SCRIPT

##
## === DEPENDENCIES
##

## stdlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

from pathlib import Path

## local
from system_configs import project_dirs

##
## === CONFIG
##

PROFILES_DIR = project_dirs.SOURCES.root / "config-profiles"
REFERENCE_DIR = project_dirs.SOURCES.root / "utests" / "setup" / "reference_links"
PROFILE_NAMES: tuple[str, ...] = ("arch-x11", "macos", "remote-pbs", "remote-slurm", "ubuntu-mint")

## what the setup scripts read; copied, so that a run never writes to this clone.
PROJECT_ITEMS: tuple[str, ...] = ("configs", "scripts", "src", "setup_routine.py")

## the setup scripts skip a config when its program is missing, so each one gets a stand-in.
PROGRAM_NAMES: tuple[str, ...] = ("bash", "zsh", "git", "tmux", "ghostty", "yazi", "nvim", "zed", "zeditor")
COMMAND_LOG_NAME = "commands.log"

## messages from the setup scripts that mean a link was left out.
SKIP_MESSAGES: tuple[str, ...] = ("Skipping", "was not found in", "Failed:")

## `sys.platform` is set after the stdlib is loaded, so only the setup scripts see the other platform.
RUN_SETUP_CODE = """
import argparse, dataclasses, json, pathlib, runpy, shutil, subprocess, sys
sys.platform = sys.argv.pop(1)
sys.path.insert(0, ".")
runpy.run_path("setup_routine.py", run_name="__main__")
"""

##
## === RUN THE SETUP SCRIPTS
##


def collect_links(
    *,
    profile_name: str,
    project_dir: Path = project_dirs.SOURCES.root,
) -> dict[str, str]:
    """
    Run the setup scripts for one profile and return the source of each link, by target.

    The run uses a copy of the project, a temporary home folder and stand-ins for every program,
    `sudo` included. Nothing outside the temporary folder is changed, and any machine gives the same result.
    """
    with tempfile.TemporaryDirectory() as temporary_name:
        temporary_dir = Path(temporary_name).resolve()
        project_copy_dir = temporary_dir / "project"
        home_dir = temporary_dir / "home"
        programs_dir = temporary_dir / "programs"
        for new_dir in (project_copy_dir, home_dir, programs_dir):
            new_dir.mkdir()
        _copy_project(
            project_dir=project_dir,
            project_copy_dir=project_copy_dir,
            profile_name=profile_name,
        )
        _make_programs(programs_dir=programs_dir)
        _run_setup(
            project_copy_dir=project_copy_dir,
            home_dir=home_dir,
            programs_dir=programs_dir,
            profile_name=profile_name,
        )
        links = _find_links(home_dir=home_dir) | _read_sudo_links(log_path=programs_dir / COMMAND_LOG_NAME)
        return {
            _shorten_target(
                target_path=target_path,
                home_dir=home_dir,
            ):
            str(source_path.relative_to(project_copy_dir))
            for target_path, source_path in sorted(links.items())
        }


def _copy_project(
    *,
    project_dir: Path,
    project_copy_dir: Path,
    profile_name: str,
) -> None:
    for item_name in PROJECT_ITEMS:
        item_path = project_dir / item_name
        if item_path.is_dir():
            shutil.copytree(
                src=item_path,
                dst=project_copy_dir / item_name,
                symlinks=True,
            )
        else:
            shutil.copy(
                src=item_path,
                dst=project_copy_dir / item_name,
            )
    shutil.copy(
        src=project_dir / PROFILES_DIR.name / f"{profile_name}.toml",
        dst=project_copy_dir / "this-system.toml",
    )


def _make_programs(
    *,
    programs_dir: Path,
) -> None:
    """Create programs that do nothing; `sudo` and `chsh` only write down how they were called."""
    log_path = programs_dir / COMMAND_LOG_NAME
    log_path.touch()
    for program_name in PROGRAM_NAMES:
        _write_program(
            program_path=programs_dir / program_name,
            command="exit 0",
        )
    for program_name in ("sudo", "chsh"):
        _write_program(
            program_path=programs_dir / program_name,
            command=f"echo \"{program_name} $*\" >> '{log_path}'",
        )


def _write_program(
    *,
    program_path: Path,
    command: str,
) -> None:
    program_path.write_text(f"#!/bin/sh\n{command}\n")
    program_path.chmod(0o755)


def _run_setup(
    *,
    project_copy_dir: Path,
    home_dir: Path,
    programs_dir: Path,
    profile_name: str,
) -> None:
    """Run the setup scripts; raise if they fail or leave a link out."""
    platform = "darwin" if (profile_name == "macos") else "linux"
    result = subprocess.run(
        args=[sys.executable, "-c", RUN_SETUP_CODE, platform],
        cwd=project_copy_dir,
        env={
            "HOME": str(home_dir),
            "PATH": str(programs_dir),
            "PYTHONPATH": str(project_copy_dir / "src"),
        },
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"setup failed for `{profile_name}`:\n{result.stdout}{result.stderr}")
    skipped_lines = [
        _line for _line in result.stdout.splitlines() if any(_message in _line for _message in SKIP_MESSAGES)
    ]
    if skipped_lines:
        raise RuntimeError(f"setup left links out for `{profile_name}`:\n" + "\n".join(skipped_lines))


##
## === READ THE LINKS
##


def _find_links(
    *,
    home_dir: Path,
) -> dict[Path, Path]:
    """Return the source of every link under `home_dir`, without entering linked folders."""
    links: dict[Path, Path] = {}
    for folder_name, subfolder_names, file_names in os.walk(home_dir):
        for item_name in subfolder_names + file_names:
            item_path = Path(folder_name) / item_name
            if item_path.is_symlink():
                links[item_path] = item_path.readlink()
    return links


def _read_sudo_links(
    *,
    log_path: Path,
) -> dict[Path, Path]:
    """Return the source of every link that `sudo` was asked to make."""
    links: dict[Path, Path] = {}
    for line in log_path.read_text().splitlines():
        if line.startswith("sudo ln "):
            source_name, target_name = line.split()[-2:]
            links[Path(target_name)] = Path(source_name)
    return links


def _shorten_target(
    *,
    target_path: Path,
    home_dir: Path,
) -> str:
    if target_path.is_relative_to(home_dir):
        return f"~/{target_path.relative_to(home_dir)}"
    else:
        return str(target_path)


##
## === SAVE AND LOAD
##


def load_reference_links(
    *,
    profile_name: str,
) -> dict[str, str]:
    """Return the saved source of each link, by target."""
    return json.loads(_get_reference_path(profile_name=profile_name).read_text())


def save_reference_links(
    *,
    profile_name: str,
) -> None:
    """Collect the links of one profile and save them."""
    links = collect_links(profile_name=profile_name)
    REFERENCE_DIR.mkdir(exist_ok=True)
    _get_reference_path(profile_name=profile_name).write_text(json.dumps(links, indent=2) + "\n")
    print(f"{profile_name}: saved {len(links)} links")


def _get_reference_path(
    *,
    profile_name: str,
) -> Path:
    return REFERENCE_DIR / f"{profile_name}.json"


##
## === PROGRAM MAIN
##


def main() -> None:
    for profile_name in PROFILE_NAMES:
        save_reference_links(profile_name=profile_name)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    main()

## } SCRIPT
