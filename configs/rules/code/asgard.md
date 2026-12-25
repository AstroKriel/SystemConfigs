# Asgard: Code Conventions

Conventions for the `Asgard` project, complementing and overriding the general `python` conventions where they overlap.

---

## Analysis Philosophy

An analysis identifies bad states, and raises them in a way that explains why it is a bad idea to continue.

A **bad state** is anything that makes a result undefined, or makes it mean something other than what was asked for. It is a finding about the simulation, about the code that read it, or about the question being asked, and the person running the analysis needs to see it. A library that repairs a bad state, or passes over it, hides the finding, and the result still looks valid.

| Principle | Detail |
|---|---|
| No coercion | a library never changes, fills in, or drops data without being told to; this applies the "No coercion" rule in [`<rules>/code/python/functions.md`](python/functions.md) to simulation data |
| No hidden assumptions | information the data does not hold is never guessed; the analysis stops, and says what to add to the data; a default that affects the physics is stated in the output |
| One source | information about a simulation is read from its data, and not also taken as an argument, so that no two values can disagree |
| No backwards compatibility | an analysis supports how things work now, and older data is brought up to date once; see [`<rules>/code/compatibility.md`](compatibility.md) |
| The caller decides | excluding or amending data is a step the caller writes, never a default inside a library |
| Measurements can be judged | a measurement comes with a way to tell how far to trust it, e.g. an estimated error beside a gradient |
| Results can be traced | an output records the code version and the settings that made it |

### Kinds of Bad State

| Kind | Examples | Why continuing misleads |
|---|---|---|
| Impossible values | zero or negative density; negative pressure; a stored value that is NaN or infinite | the simulation or the reading broke, and every quantity built on the value inherits the fault |
| Broken physical constraints | a magnetic divergence far above round-off; total mass that drifts in a closed box | each value looks reasonable on its own, but together they are not a solution of the equations |
| Missing information | an adiabatic index, a unit, or a boundary condition that the snapshot does not record | the result depends on a guess that the reader cannot see |
| Inputs that do not belong together | fields from different times, grids, or refinement levels | the numbers combine without an error, but describe no single state |
| Questions the data cannot answer | scales below the resolution; a fit or a distribution from too few samples | the answer reflects the grid, the method, or chance, instead of the physics |

### Stop or Warn

| Response | When | Example |
|---|---|---|
| Stop | the result would be undefined, or would mean something other than what was asked for | velocity where density is zero; a PDF of values that include NaN |
| Warn | the result is well defined but less trustworthy, or it is undefined in places for a physical reason | an estimate used where the solver's own value was not saved; plasma beta where the magnetic field is exactly zero, which is returned as infinite |

- Loading and calculating are separate steps. Loading returns what the simulation wrote, so a bad state can always be inspected.
- Each calculation checks the data it depends on, and only that data. A stored magnetic field neither reads nor checks density; the Alfven velocity divides by density, so it stops where density is zero. A bad state can therefore go unnoticed until a calculation needs the data; checking everything up front would mean reading data that nobody asked for.
- An infinite value is returned only where the definition gives one. Pressure divided by zero magnetic pressure is infinite; zero divided by zero has no value, so it stops.
- The warning says how many cells are affected, and when that is expected: a magnetic field of exactly zero is normal where part of the domain starts unmagnetised, and otherwise suggests a problem with the simulation or the reading.
- A statistic of a field that holds NaN or infinite values, such as an average, a spectrum, or a PDF, stops until the caller has chosen which cells to exclude.
- Each check runs on its own. Finding one problem never skips the check for another.
- Float round-off is not a bad state: a value such as `-1e-17` that is zero in exact arithmetic may be clamped, and the docstring says so.

### Errors Explain

An error about a bad state answers three questions:

| Question | Example |
|---|---|
| What is wrong? | density is zero in 12 cells, first at `(1, 2, 3)` |
| Why not continue? | velocity is momentum divided by density, so it is undefined there |
| What can be done? | check whether the simulation or the reading produced the zeros; earlier snapshots may be unaffected |

The message names the actual problem: a NaN is reported as a NaN, not as a failed test for positive values.

No single level knows all three answers, so an error gains context on its way up to the user. The low level knows what is wrong with the array; only a higher level knows the snapshot, the calculation, and the possible fixes.

- The lowest level that can see the problem raises.
- A higher level that knows more catches the error, adds what it knows, and raises again with `from error`; see "Caller context" in [`<rules>/code/python/errors.md`](python/errors.md). A level with nothing to add lets the error pass.
- The new message carries the essential facts of the one below it, since a process pool or a log may show only the last message.
- No level of a library catches an error about a bad state and carries on. These checks therefore take no `raise_error` flag, which overrides "Soft errors" in the same file: a flag says to ignore problems, without saying which ones or why.
- A command line tool prints the error and exits with a failure status. Results it has already saved are kept.

```python
try:
    <validation_module>.ensure_<criteria>(
        array=<array>,
        param_name="<quantity>",
    )
except ValueError as error:
    raise ValueError(
        f"cannot compute <result> for {<snapshot>}: {error} <why it is undefined>; <what can be done>.",
    ) from error
```

### Continuing Past a Bad State

The first response is to fix the cause: rerun the simulation, correct the reading, supply the missing information, or ask a question the data can answer. When the analysis continues instead, it does so through a deliberate step in the project's own code:

1. Choose the cells, or the snapshots, that are affected.
2. Exclude them, or amend a copy of them, and say why in the code.
3. Pass that choice to the calculation.
4. Record in the output what was excluded or amended, and how much.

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
