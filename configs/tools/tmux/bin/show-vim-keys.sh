#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

##
## === HELP TEXT
##

print_way_out() {
    local prefix
    prefix="$(tmux show-options -gv prefix 2>/dev/null || echo "prefix")"
    cat <<EOF
q closes this help. Vim is still open underneath, as you left it.

GET OUT OF VIM OR NEOVIM

  Esc              stop typing, or cancel what is half typed
  u                undo the last change
  :w   Enter       save
  :q   Enter       quit
  :wq  Enter       save and quit
  :q!  Enter       quit and throw away the changes

COME BACK LATER

  Close this help, then press ${prefix} and d to leave tmux. Vim keeps
  running, with its unsaved changes; \`tmux attach\` brings it back.
EOF
}

## print the normal mode keys of a neovim started with the given options, sorted for `comm`
list_nvim_keys() {
    ## `--cmd` runs before the configuration, so this also stops a neovim that hangs while it loads one
    local stop_after_3s="lua vim.defer_fn(function() os.exit(1) end, 3000)"
    ## neovim writes `nvim.log` in the current folder when it has no state folder yet
    NVIM_LOG_FILE=/dev/null nvim --headless "$@" --cmd "${stop_after_3s}" -c "luafile ${SCRIPT_DIR}/print-nvim-keys.lua" 2>/dev/null </dev/null | LC_ALL=C sort
}

## the keys come from neovim itself, so this list follows the configuration; `--clean` gives the stock keys to leave out
print_configured_keys() {
    local configured_keys
    configured_keys="$(LC_ALL=C comm -13 <(list_nvim_keys --clean) <(list_nvim_keys -i NONE))"
    echo
    echo "KEYS FROM MY NEOVIM CONFIGURATION (press Esc first)"
    echo
    echo "${configured_keys:-  none found; start nvim to see whether its configuration has an error}"
}

##
## === OUTPUT
##

## a `LESS` with `-F` would close the popup at once when the text is short
{
    print_way_out
    if command -v nvim >/dev/null 2>&1; then
        print_configured_keys
    fi
} | LESS="-R" less

## .
