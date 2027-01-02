# DotFiles

DotFiles configures a development environment from a local system profile. The repo tracks reusable shell, editor, tool, and platform extras. The active machine chooses which pieces apply through `this-system.toml`.

Main entry points:

```bash
uv run setup_routine.py
uv run -m scripts.setup.<layer> <args>
```

All setup commands support `--dry-run` where the layer exposes it.

---

## Bootstrap

Install the base tools needed to clone the repo and run setup commands.

| Platform | Command |
|---|---|
| macOS | `xcode-select --install` |
| Arch Linux | `sudo pacman -S git base-devel` |
| Debian or Ubuntu | `sudo apt update && sudo apt install -y git build-essential` |

Install `uv`, then open a new terminal so `uv` is available on `PATH`.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv --version
```

---

## Git Access

Generate an SSH key for Git hosting:

```bash
ssh-keygen -t ed25519 -a 100 -f ~/.ssh/id_ed25519_github -C "GitHub access from <device-name> created on <YYYY-MM-DD>"
```

Create or edit `~/.ssh/config`:

```sshconfig
Host github.com
  User git
  IdentityFile ~/.ssh/id_ed25519_github
  IdentitiesOnly yes
```

Add the public key to the Git hosting account, then verify access:

```bash
cat ~/.ssh/id_ed25519_github.pub
ssh -T git@github.com
```

> **Note:** GitHub prints an authentication success message and then exits without opening a shell. That is expected.

---

## Clone the Repo

Clone the repo wherever source repositories normally live:

```bash
git clone git@github.com:AstroKriel/DotFiles.git
cd DotFiles
```

---

## Select a Profile

`this-system.toml` selects the active system profile and is ignored by git. Usually it is a symlink to a tracked profile under `config-profiles/`.

```bash
ln -s config-profiles/<profile-name>.toml this-system.toml
```

Copying a tracked profile to `this-system.toml` also works:

```bash
cp config-profiles/<profile-name>.toml this-system.toml
```

Validate the selected profile before applying changes:

```bash
uv run setup_routine.py --check-profile
```

Profiles subscribe to config groups:

```toml
shell = "zsh"
platforms = ["linux", "x11"]
editors = ["zed"]
tools = ["ghostty"]
extras = ["arch-x11/touchpad-workspace-gestures.conf"]
```

| Profile key | Purpose |
|---|---|
| `shell` | Login shell managed by `scripts.setup.shell` |
| `platforms` | Capability tags used to gate platform-specific extras |
| `editors` | Editor configs to apply |
| `tools` | Tool configs to apply |
| `extras` | Optional files or scripts under `configs/extras/` |
| `set_login_shell` | Whether setup should call `chsh` for the selected shell |
| `packages` | Packages to have on this machine that no config needs, by package manager |

---

## Install Applications

`apply` installs what is missing for the selected profile: the program of each config, the packages it depends on, and the packages that the profile lists itself. It lists the exact commands and asks before it runs them, then links the configs.

```bash
uv run system-configs apply
```

See what it would do without changing anything:

```bash
uv run system-configs check
```

To keep a package, register it, then run `apply`:

| What needs the package | Where to register it |
|---|---|
| a config | `dependencies` in its `_manifest.toml` |
| nothing in this repo, such as a browser | `[packages]` in the profile, under its package manager |

A package that is installed by hand and never registered is not on the next machine. On Arch, `check` lists these for a profile that has `[packages]`. Look through them before reinstalling a machine.

> **Note:** Nothing is installed on HPC machines. A missing package manager is reported, with how to install it.

---

## Run Setup

Apply the full selected profile:

```bash
uv run setup_routine.py
```

Open a new terminal after shell changes are applied.

Remove managed symlinks for the selected profile:

```bash
uv run setup_routine.py --remove-symlinks
```

---

## Layer Commands

Use the main script to apply every subscribed layer in the active profile:

```bash
uv run setup_routine.py
```

Use layer modules directly when changing only one part of the setup. Direct layer runs use Python module execution, so include `-m`.

| Layer | Command | Purpose |
|---|---|---|
| Shell | `uv run -m scripts.setup.shell` | Applies the selected shell config |
| Tools | `uv run -m scripts.setup.tools --which <tool>` | Applies one subscribed `<tool>` |
| Editors | `uv run -m scripts.setup.editors --which <editor>` | Applies one subscribed `<editor>` |
| Extras | `uv run -m scripts.setup.extras --which <extras-relative-path>` | Applies one subscribed extra |

Run all subscribed entries for a single layer:

```bash
uv run -m scripts.setup.tools --all
uv run -m scripts.setup.editors --all
uv run -m scripts.setup.extras --all
```

Check which subscribed tools are installed before applying tool configs:

```bash
uv run -m scripts.setup.tools --check-only --all
```

---

## Using the Configs

To get going again with a tool, read the README next to its config:

- tmux: [`configs/tools/tmux/README.md`](configs/tools/tmux/README.md)

---

## Editing Generated Config

Some editor configs are generated from smaller tracked modules.

| Editor | Config | Canonical files | Generated file |
|---|---|---|---|
| Zed | Settings | `configs/editors/zed/settings/*.jsonc` | `configs/editors/zed/settings.json` |
| Zed | Keymap | `configs/editors/zed/keymap/*.jsonc` | `configs/editors/zed/keymap.json` |
| VS Code | Settings | `configs/editors/vscode/settings/*.jsonc` | `configs/editors/vscode/settings.json` |
| VS Code | Keybindings | `configs/editors/vscode/keybindings/*.jsonc` | `configs/editors/vscode/keybindings.json` |

Regenerate after editing module files:

```bash
uv run -m scripts.setup.editors --which zed
uv run -m scripts.setup.editors --which vscode
```

> **Note:** Treat generated JSON files as output. Edit the module files instead.

---

## Verify Setup

Confirm the base commands are available:

```bash
git --version
uv --version
ssh -T git@github.com
```

Confirm shell helpers are linked:

```bash
type reload_bash
type reload_zsh
```

> **Note:** Only one of `reload_bash` or `reload_zsh` will exist, depending on the selected shell.

---

## Design Decisions

| Decision | Reason |
|---|---|
| Use `this-system.toml` instead of command-line profile flags | The active profile is a long-term machine choice, not a one-off run option |
| Each config names its packages for each package manager | Package names and installers differ across systems |
| Use profile subscriptions | The repo can contain more configs than any one system needs |
| Use platform tags for extras | Platform-specific files are skipped when the active profile does not satisfy their requirements |
| Generate large editor JSON files from modules | Smaller files are easier to review and edit |
