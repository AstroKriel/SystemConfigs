#!/bin/sh

## open neovim, or vim on machines without it, with the given arguments
for editor in nvim vim vi; do
    command -v "$editor" >/dev/null 2>&1 && exec "$editor" "$@"
done
echo "open-editor.sh: no nvim, vim or vi found" >&2
exit 1

## .
