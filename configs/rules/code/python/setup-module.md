# Python: Module Setup

How to set up a Python library package, covering build backend, Python version, source layout, and editable installation.

---

## Structure

```text
<package>/
├── pyproject.toml
├── README.md
├── src/
│   └── <package>/  # the installable package
│       ├── __init__.py
│       └── py.typed  # tells type checkers the package is typed
├── demos/  # examples that show what the package does
├── gallery/  # the figures in the README
├── utests/  # unit tests
└── vtests/  # validation tests
```

`demos/` and `gallery/` work as in [`setup-project.md`](setup-project.md).

---

## Build Backend

Use hatchling:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build]
sources = ["src"]
```

Do **not** add a `MANIFEST.in`; hatchling does not read it.

---

## Python Version

Do not commit a `.python-version`. Declare the supported range in `requires-python`, and test each version in it in CI:

```bash
uv init --lib --no-pin-python <package-name>
```

> **Note:** a pin forces everyone working on the library onto one version; projects that use it pin their own.

---

## Editable Installation

When another project consumes this package as a local dependency, declare it in `[tool.uv.sources]` in the consumer's `pyproject.toml`. Do **not** add `[tool.hatch.metadata] allow-direct-references = true`; that is only needed for direct URL references written inline in the `dependencies` list:

```toml
dependencies = ["<package-name>"]

[tool.uv.sources]
<package-name> = { path = "<relative-path>", editable = true }
```
