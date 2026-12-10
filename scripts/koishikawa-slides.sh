#!/usr/bin/env bash
set -euo pipefail

control_socket="$HOME/.ssh/koishikawa-slides.sock"
url='http://127.0.0.1:3030/'

usage() {
    cat <<'EOF'
Usage: koishikawa-slides [open|start|status|stop]
  open    Start the SSH tunnel and open Firefox (default).
  start   Start the SSH tunnel without opening a browser.
  status  Check whether this script's tunnel is running.
  stop    Stop this script's tunnel.
EOF
}

tunnel_running() {
    ssh -S "$control_socket" -O check koishikawa >/dev/null 2>&1
}

start_tunnel() {
    if ! tunnel_running; then
        # The host uses IPv6, but the local listener must also allow IPv4.
        ssh -M -S "$control_socket" -fNT \
            -o AddressFamily=any \
            -o ControlPersist=no \
            -o ExitOnForwardFailure=yes \
            -o ConnectTimeout=10 \
            -o ServerAliveInterval=30 \
            -o ServerAliveCountMax=3 \
            -L 127.0.0.1:3030:127.0.0.1:3030 \
            koishikawa
    fi

    printf 'Tunnel running: %s\n' "$url"
}

if (( $# > 1 )); then
    usage >&2
    exit 2
fi

case "${1:-open}" in
    open)
        start_tunnel
        if ! curl --fail --silent --show-error --max-time 10 --output /dev/null "$url"; then
            printf 'SSH is connected. Check that the server is running on koishikawa:3030.\n' >&2
            exit 1
        fi
        firefox --new-window "$url"
        ;;
    start)
        start_tunnel
        ;;
    status)
        if tunnel_running; then
            printf 'Tunnel running: %s\n' "$url"
        else
            printf 'Tunnel stopped.\n'
            exit 1
        fi
        ;;
    stop)
        if tunnel_running; then
            ssh -S "$control_socket" -O exit koishikawa
        fi
        printf 'Tunnel stopped.\n'
        ;;
    -h|--help)
        usage
        ;;
    *)
        usage >&2
        exit 2
        ;;
esac
