# tmux

How to get going again with this tmux config.

Every shortcut starts with the prefix, the backtick key: press `` ` ``, let go, then press the next key. `PREFIX` shows in the bottom right corner while tmux waits for that key. To type a backtick itself, press it twice.

---

## Finding a Key

| Key | What it shows |
|---|---|
| `` ` `` then `?` | the keys that follow `` ` ``, with what each does; `/` searches the list, and `q` closes it |
| `` ` `` then `H` | the quick reference of Neovim, or of Vim where Neovim is missing; `q` closes it |

> **Note:** the list leaves out the keys inside copy mode, where tmux scrolls and searches, and those that the plugins add. They are in `SystemNotes/terminal/keybindings-tmux.md`.

---

## Getting Around

A workspace holds windows, and a window holds panels. tmux itself calls a workspace a session, and a panel a pane, so those are the words in its key list.

Open the workspace `main`, or return to it if it is already running:

```bash
tmux new-session -A -s main
```

These are enough to start with, each pressed after `` ` ``:

| Key | Action |
|---|---|
| `Ctrl+n` | open a new window |
| `n` | go to the next window |
| `\|` | add a panel to the right |
| `-` | add a panel below |
| arrow keys | move between panels |
| `z` | make a panel fill the window, and again to undo it |
| `x` | close the panel |
| `s` | pick from all workspaces |
| `f` | search what the panel has printed; `n` goes to older matches, and `q` leaves |
| `d` | leave tmux, with everything still running |

---

## The Pattern

A plain key acts on what is in front of you, `Ctrl` widens it, and `Shift` reverses it:

| Plain key | With a modifier |
|---|---|
| `t` renames the window | `Ctrl+t` renames the workspace |
| `w` closes the window | `Ctrl+w` closes the workspace |
| `f` searches the output of the panel | `Ctrl+f` opens all of it in the editor |
| `n` goes to the next window | `N` goes to the previous one |

Not every key has such a pair: `Ctrl+n` and `Ctrl+s` open a new window and a new workspace.

---

## Changing a Key

The keys are in [`configs/tools/tmux/conf/02-keybindings.conf`](conf/02-keybindings.conf), and those for panels in [`configs/tools/tmux/conf/03-panes.conf`](conf/03-panes.conf). Give each one a description with `-N`, which is the text that `` ` `` then `?` shows. Then press `` ` `` then `r` to reload the config.

> **Note:** reloading also sends `Ctrl+c` to the panel, so press it where nothing is running.
