#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

## open the overview of all commands that vim and neovim ship with; `q` closes it, as in `less`
exec "${SCRIPT_DIR}/open-editor.sh" \
    -c "silent help quickref | only" \
    -c "nnoremap <nowait> q :qa!<CR>" \
    -c "set laststatus=2 statusline=q\\ closes\\ this\\ help"

## .
