# Sourced by bin/ scripts. Loads local/config.env.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG="${EMBY_WORKSPACE_CONFIG:-$ROOT/local/config.env}"
[[ -f $CONFIG ]] || { echo "No config at $CONFIG — run the setup skill or copy config.example.env" >&2; exit 1; }
# shellcheck disable=SC1090
source "$CONFIG"
q() { local o; printf -v o '%q ' "$@"; printf '%s' "${o% }"; }   # quote args for the remote shell (it re-parses them)
