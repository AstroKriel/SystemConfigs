# Asgard: Code Conventions

Conventions for the `Asgard` project, complementing and overriding the general `python` conventions where they overlap.

---

## Analysis Philosophy

Simulation data is evidence. A value that looks wrong is a finding about the simulation, or about the code that read it, and the person running the analysis needs to see it. A library that repairs the value hides the finding, and the result still looks valid.

| Principle | Detail |
|---|---|
| No coercion | a library never changes, fills in, or drops data without being told to; this applies the "No coercion" rule in [`<rules>/code/python/functions.md`](python/functions.md) to simulation data |
| Report, do not repair | suspicious data ends the calculation, or is reported with a warning; it is never replaced with a value that looks valid, such as `0` |
| The caller decides | leaving out or amending cells is a step the caller writes, never a default inside a library |
| Measurements can be judged | a measurement comes with a way to tell how far to trust it, e.g. an estimated error beside a gradient |
| Results can be traced | an output records the code version and the settings that made it |

### When Data Looks Wrong

Loading and calculating are separate steps. Loading returns what the simulation wrote, so bad data can always be inspected. Each calculation checks the data it depends on, and only that data.

A quantity that does not use density, such as a stored magnetic field, neither reads nor checks density, and gives no warning about it. A quantity that divides by density, such as the Alfven velocity, or the velocity where a code stores momentum, is undefined where density is zero, so it raises. Bad data can therefore go unnoticed until a calculation needs it; checking every quantity up front would mean reading data that nobody asked for.

| Case | Example | What the library does |
|---|---|---|
| Unphysical data | density that is zero or negative; a stored value that is NaN or infinite | raises in the calculation that needs the data |
| Undefined result from physical data | plasma beta where the magnetic field is zero | leaves the result as NaN or infinity, and warns with the number of cells |
| Statistic over non-finite values | a PDF or an rms of a field that holds NaN | raises, unless the caller has chosen which cells to leave out |
| Float round-off | a discriminant of `-1e-17` that is zero in exact arithmetic | may clamp it; the docstring says so |

Each check runs on its own. Finding one problem never skips the check for another, since the second problem would then go unreported.

### Errors Tell the Story

An error starts at the lowest level that can see the problem, and gains context on its way up to the user. The low level knows what is wrong with the array; only a higher level knows which snapshot it came from, what was being calculated, and what could fix it.

- The lowest level raises, and says which quantity is wrong, in how many cells, and where the first one is.
- A higher level that knows more catches the error, adds what it knows, and raises again with `from error`; see "Caller context" in [`<rules>/code/python/errors.md`](python/errors.md). A level with nothing to add lets the error pass.
- The new message carries the essential facts of the one below it, since a process pool or a log may show only the last message.
- No level of a library catches an error about the data and carries on. Checks on data therefore take no `raise_error` flag, which overrides "Soft errors" in the same file: a flag says to ignore problems, without saying which ones or why.
- A command line tool prints the error and exits with a failure status. Results it has already saved are kept.

```python
try:
    <validation_module>.ensure_<criteria>(
        array=<array>,
        param_name="<quantity>",
    )
except ValueError as error:
    raise ValueError(
        f"cannot compute <result> for {<snapshot>}: {error} <how to fix it>.",
    ) from error
```

### Continuing Past Bad Data

Unphysical data, such as zero density, means that something broke: either the simulation, which is then fixed and rerun, or the code that read it, which is then fixed. When the analysis continues instead, it does so through a deliberate step in the project's own code:

1. Choose the cells, or the snapshots, that are affected.
2. Leave them out, or amend them, and say why in the code.
3. Pass that choice to the calculation.
4. Record in the output how many cells were left out or amended.

---

## Data Representation

Return data with the dtype it has on disk; do not promote a quantity when reading it from file (e.g. `float32` to `float64`). Promote at the part of the stack where work is done with or on the quantity, that way the conversion is visible and easier to track.

---

## Imports

Asgard adds `## personal (remote)` and `## personal (local)` to the standard import order, based on how the dependency is declared:

| Group | Purpose |
|---|---|
| `## stdlib` | Python standard library |
| `## third-party` | external packages |
| `## personal (remote)` | personal libraries referenced as a pinned git commit |
| `## local` | imports from within the current project |
| `## personal (local)` | personal libraries referenced as an editable install |

### Referencing Personal Libraries

During active development, reference personal libraries as editable installs; see [`<rules>/code/python/setup-module.md`](python/setup-module.md) for the full pattern.

Once a project matures and the dependency stabilises, pin personal libraries to a git commit:

```toml
[tool.uv.sources]
<package-name> = { git = "https://github.com/<username>/<package-name>", rev = "<commit-hash>" }
```

---

## Layering

A concept used across layers lives in the lowest layer that needs it; e.g. a type used by both validation and analysis code lives with validation. A type and the checks that use it share one module, so imports run one way.

---

## Terminal Feedback

- User-facing terminal feedback uses `jormi.ww_io.manage_log`: actions, progress messages, warnings, summaries, skipped work, created/saved files, validation-script pass/fail status, and other operational messages intended for a person reading the terminal.
- Pure compute helpers, low-level transformations, and routine internal state do not use `manage_log`; they return values or raise exceptions. Raised exceptions are not replaced with logging unless the function is responsible for handling the error and continuing.
- Direct terminal output is limited to: the logger implementation itself, generated shell-script content, and raw child-process output streamed by a subprocess helper. `print()` is not used for user-facing feedback; functions accept a `verbose` flag when a message is optional.

---

## Scaffolding a New Interface Layer

When a project needs data from a simulation code not yet covered by a `ww-*-sims` package, create a new one under `Asgard/sindri/submodules/`.

```text
ww-<code>-sims/
├── pyproject.toml
├── src/
│   └── ww_<code>_sims/
│       ├── __init__.py
│       └── <module>.py   # internal organisation grows as the interface matures
└── utests/
```

The package bridges the simulation code's file format to jormi field objects. What belongs here:

- loading from disk: read raw data from the simulation's file format; return jormi field objects
- metadata: grid, units, and simulation parameters from snapshot files
- format-specific derived fields: quantities that require knowledge of the simulation code's conventions or variable layout; general reusable physics computations belong in `jormi` instead

Reference the new package as an editable install during development. See [Referencing Personal Libraries](#referencing-personal-libraries) for the `pyproject.toml` pattern.
