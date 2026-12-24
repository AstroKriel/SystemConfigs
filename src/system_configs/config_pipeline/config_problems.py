## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from pathlib import Path

##
## === BASE
##


class ConfigPipelineError(Exception):
    """Base for every typed error raised by the config pipeline."""


class AggregatedConfigError(ConfigPipelineError):
    """
    Several pipeline errors collected and reported together.

    The pipeline never stops at the first failure; it gathers every error it
    can find before raising this (plan-first accountability, `ov#4`).
    """

    def __init__(
        self,
        *,
        errors: tuple[ConfigPipelineError, ...],
    ) -> None:
        self.errors: tuple[ConfigPipelineError, ...] = errors
        joined = "\n".join(f"  - {error}" for error in errors)
        super().__init__(f"config pipeline found {len(errors)} error(s):\n{joined}")


##
## === CONFIG SPEC ERRORS
##


class ConfigManifestError(ConfigPipelineError):
    """Base for problems with a single `_manifest.toml`."""


class ConfigManifestMissingError(ConfigManifestError):
    """A config directory has no `_manifest.toml` (`SPEC-1`)."""

    def __init__(
        self,
        *,
        config_dir: Path,
    ) -> None:
        self.config_dir: Path = config_dir
        super().__init__(f"`_manifest.toml` not found; searched in {config_dir}.")


class ConfigManifestSchemaError(ConfigManifestError):
    """A `_manifest.toml` parsed but violates the schema (`SPEC-2` to `SPEC-5`)."""

    def __init__(
        self,
        *,
        manifest_path: Path,
        reason: str,
    ) -> None:
        self.manifest_path: Path = manifest_path
        self.reason: str = reason
        super().__init__(f"manifest error: {manifest_path}: {reason}.")


##
## === PROFILE ERRORS
##


class SystemProfileError(ConfigPipelineError):
    """A pipeline-native profile TOML failed to parse."""

    def __init__(
        self,
        *,
        profile_path: Path,
        reason: str,
    ) -> None:
        self.profile_path: Path = profile_path
        self.reason: str = reason
        super().__init__(f"system profile error: {profile_path}: {reason}.")


##
## === REGISTRY AND RESOLUTION ERRORS
##


class ConfigNameError(ConfigPipelineError):
    """Two configs collide on one `config_name` (`FUL-2`)."""

    def __init__(
        self,
        *,
        config_name: str,
        paths: tuple[Path, ...],
    ) -> None:
        self.config_name: str = config_name
        self.paths: tuple[Path, ...] = paths
        searched = ", ".join(str(path) for path in paths)
        super().__init__(f"duplicate config key: `{config_name}`; found in {searched}.")


class SubscriptionError(ConfigPipelineError):
    """A profile subscribes to keys absent from the registry (`FIL-2`)."""

    def __init__(
        self,
        *,
        unknown_keys: tuple[str, ...],
    ) -> None:
        self.unknown_keys: tuple[str, ...] = unknown_keys
        joined = ", ".join(f"`{key}`" for key in unknown_keys)
        super().__init__(f"unknown subscription(s): {joined}.")


class AlternativesError(ConfigPipelineError):
    """More than one subscribed config shares a choice `alternatives` (`FIL-4`)."""

    def __init__(
        self,
        *,
        group: str,
        members: tuple[str, ...],
    ) -> None:
        self.alternatives: str = group
        self.members: tuple[str, ...] = members
        joined = ", ".join(f"`{member}`" for member in members)
        super().__init__(f"alternatives `{group}` has more than one subscribed member; got {joined}.")


class ResolutionError(ConfigPipelineError):
    """One or more subscribed configs cannot resolve to a `setup_plan`."""

    def __init__(
        self,
        *,
        causes: tuple[str, ...],
    ) -> None:
        self.causes: tuple[str, ...] = causes
        joined = "\n".join(f"  - {cause}" for cause in causes)
        super().__init__(f"resolution failed with {len(causes)} cause(s):\n{joined}")


## } MODULE
