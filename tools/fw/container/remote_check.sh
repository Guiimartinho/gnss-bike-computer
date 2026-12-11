#!/usr/bin/env bash
# Runs tools/fw/container/check.sh on the lab's Linux server, inside the
# gnssbike-tests-claude container, from the repository root in Git Bash.
#
# The server and the key come from .claude/local/servidor-linux.env, outside
# git: GNSSBIKE_SSH="<user>@<host>" and GNSSBIKE_SSH_KEY="<private key path>".
# Only the image gnssbike-tests:claude and the container gnssbike-tests-claude
# are this project's: the script never touches anything else on the server.
#
#   bash tools/fw/container/remote_check.sh                  # every step
#   STEPS="asan coverage" COV_FILTER=backlight bash tools/fw/container/remote_check.sh
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
ENV_FILE=$ROOT/.claude/local/servidor-linux.env
if [ ! -f "$ENV_FILE" ]; then
    echo "missing $ENV_FILE (GNSSBIKE_SSH and GNSSBIKE_SSH_KEY)" >&2
    exit 2
fi
# shellcheck source=/dev/null
. "$ENV_FILE"
NCS=${NCS:-/c/ncs/v3.3.0}
IMAGE=gnssbike-tests:claude
NAME=gnssbike-tests-claude
SSH=(ssh -i "$GNSSBIKE_SSH_KEY" -o IdentitiesOnly=yes -o BatchMode=yes
     -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 "$GNSSBIKE_SSH")

remote() { "${SSH[@]}" "$@" < /dev/null; }

if ! remote "docker image inspect $IMAGE > /dev/null 2>&1"; then
    echo "building $IMAGE on the server"
    "${SSH[@]}" "docker build -q -t $IMAGE -" < "$ROOT/tools/fw/container/Dockerfile" > /dev/null
fi
case $(remote "docker inspect -f '{{.State.Running}}' $NAME 2> /dev/null || echo missing") in
    true) ;;
    false) remote "docker start $NAME > /dev/null" ;;
    *) remote "docker run -d --name $NAME --label owner=claude --label project=gnssbike $IMAGE sleep infinity > /dev/null" ;;
esac

# The Zephyr headers and the SMF the host tests compile against, once
if ! remote "docker exec $NAME test -f /work/zephyr/lib/smf/smf.c"; then
    tar -C "$NCS/zephyr" -cf - include lib/smf \
        | "${SSH[@]}" "docker exec -i $NAME sh -c 'mkdir -p /work/zephyr && tar -xf - -C /work/zephyr'"
fi

# The code as it is now, tracked and new files, without the ignored ones
cd "$ROOT"
git ls-files -z --cached --others --exclude-standard zephyr_app tools/fw tools/TDD/DB \
    | tar --null --ignore-failed-read -T - -cf - 2> /dev/null \
    | "${SSH[@]}" "docker exec -i $NAME sh -c 'rm -rf /work/src && mkdir -p /work/src && tar -xf - -C /work/src'"

remote "docker exec -e STEPS='${STEPS:-}' -e COV_FILTER='${COV_FILTER:-}' -e CPPCHECK_FILTER='${CPPCHECK_FILTER:-}' $NAME bash /work/src/tools/fw/container/check.sh"
