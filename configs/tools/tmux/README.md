# tmux

This tmux configuration uses the backtick (`` ` ``) as the `PREFIX` key. Press it twice to escape the prefix and type a backtick.

---

## Quick start

### Finding a key

| Key | Action |
|---|---|
| `PREFIX` `?` | list the keys; `/` searches, `q` closes |
| `PREFIX` `H` | open the Neovim or Vim help; `q` closes |

> **Note:** the list leaves out copy mode and plugin keys; see `SystemNotes/terminal/keybindings-tmux.md`.

### Getting around

A workspace (tmux: session) holds windows, and a window holds panels (tmux: panes).

Open or return to the workspace `main`:

```bash
tmux new-session -A -s main
```

Press `PREFIX`, then:

| Key | Action |
|---|---|
| `Ctrl+n` | new window |
| `n` | next window |
| `\|` | new panel on the right |
| `-` | new panel below |
| `Left`, `Right`, `Up`, `Down` | move between panels |
| `z` | zoom the panel in or out |
| `x` | close the panel |
| `s` | list workspaces |
| `f` | search the output; `n` finds older matches, `q` leaves |
| `d` | detach; everything keeps running |

### Widening or reversing a key

`Ctrl` widens a key, and `Shift` reverses it:

| Plain key | With `Ctrl` or `Shift` |
|---|---|
| `t` renames the window | `Ctrl+t` renames the workspace |
| `w` closes the window | `Ctrl+w` closes the workspace |
| `f` searches the output | `Ctrl+f` opens the output in the editor |
| `n` goes to the next window | `Shift+n` goes to the previous window |

> **Note:** two keys differ: `Ctrl+n` opens a new window, and `Ctrl+s` opens a new workspace.

### Changing a key

1. Edit [`configs/tools/tmux/conf/02-keybindings.conf`](conf/02-keybindings.conf), or [`configs/tools/tmux/conf/03-panes.conf`](conf/03-panes.conf) for panels.
2. Describe the key with `-N`, so that `PREFIX` `?` lists it.
3. Reload with `PREFIX` `r`, which also stops whatever runs in the panel.
