# tmux

The shortcuts of this tmux config: how to find any of them again, and which ones to start with. Every shortcut starts with the prefix, which is the backtick key: press `` ` ``, let go, then press the next key. `PREFIX` shows in the bottom right corner while tmux waits for that key. To type a backtick, press `` ` `` twice.

---

## Quick start

### Finding a key

| Key | What it shows |
|---|---|
| `` ` `` then `?` | the keys that follow `` ` ``, with what each does; `/` searches the list, and `q` closes it |
| `` ` `` then `H` | the quick reference of Neovim, or of Vim where Neovim is missing; `q` closes it |

> **Note:** the list leaves out the keys inside copy mode, where tmux scrolls and searches, and those that the plugins add. They are in `SystemNotes/terminal/keybindings-tmux.md`.

### Getting around

A workspace holds windows, and a window holds panels. tmux calls a workspace a session, and a panel a pane, so its key list uses those words.

Open the workspace `main`, or return to it if it is already running:

```bash
tmux new-session -A -s main
```

Start with these keys, each pressed after `` ` ``:

| Key | Action |
|---|---|
| `Ctrl+n` | open a new window |
| `n` | go to the next window |
| `\|` | add a panel to the right |
| `-` | add a panel below |
| `Left`, `Right`, `Up`, `Down` | move between panels |
| `z` | make a panel fill the window, and again to undo it |
| `x` | close the panel |
| `s` | pick from all workspaces |
| `f` | search what the panel has printed; `n` goes to older matches, and `q` leaves |
| `d` | leave tmux, with everything still running |

### Widening or reversing a key

A plain key acts on what is in front of you, `Ctrl` widens it, and `Shift` reverses it:

| Plain key | With `Ctrl` or `Shift` |
|---|---|
| `t` renames the window | `Ctrl+t` renames the workspace |
| `w` closes the window | `Ctrl+w` closes the workspace |
| `f` searches the output of the panel | `Ctrl+f` opens all of it in the editor |
| `n` goes to the next window | `Shift+n` goes to the previous window |

> **Note:** `Ctrl+n` and `Ctrl+s` do not follow this pattern. `Ctrl+n` opens a new window, and `Ctrl+s` opens a new workspace.

### Changing a key

Edit [`configs/tools/tmux/conf/02-keybindings.conf`](conf/02-keybindings.conf), or [`configs/tools/tmux/conf/03-panes.conf`](conf/03-panes.conf) for the keys of panels. Describe each key with `-N`, since `` ` `` then `?` lists only keys that have a description. Then press `` ` `` then `r` to reload the config.

> **Note:** reloading also sends `Ctrl+c` to the panel, which stops whatever runs in it.
