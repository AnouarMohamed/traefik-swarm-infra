#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${SCRIPT_DIR}"

if [[ -f "${REPO_DIR}/.env" ]]; then
    set -a
    # shellcheck disable=SC1091
    source "${REPO_DIR}/.env"
    set +a
fi

# Define a function to handle errors
handle_error() {
    echo "An error occurred in the script"

    docker context use default
}

# Trap errors and call handle_error function
trap 'handle_error' ERR

set -e

# Prompt user for Docker context choice
echo "Select Docker context:"
echo "1. Default"
echo "2. Remote"
read -p "Enter your choice (1 or 2): " choice

case $choice in
    1)
        docker context use default
        ;;
    2)
        docker context use remote
        ;;
    *)
        echo "Invalid choice. Using default Docker context."
        docker context use default
        ;;
esac

# docker stack rm traefik

# echo "Sleep 5s"
# sleep 5

docker stack deploy -c traefik.stack.yml traefik

docker context use default
