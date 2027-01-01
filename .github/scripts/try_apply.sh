#!/usr/bin/env bash
set -euo pipefail

## runs the real commands on a machine that can be thrown away, never on one in use.
## usage: try_apply.sh <profile-name>

PROFILE_NAME="${1:?usage: try_apply.sh <profile-name>}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/../.."

if [[ "${CI:-}" != "true" ]]; then
    echo "error: this installs packages and replaces configs; it only runs in GitHub Actions"
    exit 1
fi

run_tool() {
    uv run system-configs "$@" 2>&1
}

check_output_has() {
    if ! grep --quiet --fixed-strings -- "$1" <<< "${output}"; then
        echo "error: expected \`$1\` in the output above"
        exit 1
    fi
}

## the packages that a profile lists are too many to install here, so one small package stands in for them.
sed '/^\[packages\]/,$d' "config-profiles/${PROFILE_NAME}.toml" > this-system.toml
if [[ "${PROFILE_NAME}" == "arch-x11" ]]; then
    printf '[packages]\npacman = ["tree"]\n' >> this-system.toml
fi
echo "mine" > "${HOME}/.zshrc"

echo "== a dry run changes nothing"
run_tool --dry-run apply
[[ "$(cat "${HOME}/.zshrc")" == "mine" ]]

echo "== apply installs and links"
## one yes for the question of `apply`, then empty lines, which give paru its default answers.
## `yes` ends with an error once nothing reads it any more.
(echo "y"; yes "" || true) | run_tool apply

echo "== a second apply changes nothing"
output="$(run_tool apply < /dev/null)"
echo "${output}"
check_output_has "everything was already in place"

echo "== check finds nothing left to do"
output="$(run_tool check)"
echo "${output}"
check_output_has "links to make = 0"
check_output_has "packages to install = 0"
check_output_has "setup steps to run = 0"
if [[ "${PROFILE_NAME}" == "arch-x11" ]]; then
    tree --version
    check_output_has "installed but not registered"
fi

echo "== the programs start with their configs"
zsh -i -c 'echo "zsh started"' < /dev/null
tmux -V
## tpm sets this once tmux.conf has started it.
tmux -L try new-session -d "sleep 60"
sleep 5
tmux -L try show-environment -g TMUX_PLUGIN_MANAGER_PATH
tmux -L try kill-server

echo "== unlink puts everything back"
record_path="${HOME}/.local/state/system-configs/link-record.json"
config_names="$(sed -n 's/.*"config_name": "\(.*\)".*/\1/p' "${record_path}" | sort -u)"
for config_name in ${config_names}; do
    run_tool unlink "${config_name}"
done
[[ "$(cat "${HOME}/.zshrc")" == "mine" ]]
output="$(run_tool check)"
check_output_has "links in place = 0"
echo "all done"
