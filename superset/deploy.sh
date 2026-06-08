#!/bin/bash

# Define a function to handle errors
handle_error() {
    echo "An error occurred in the script"

    docker context use default
}

# Trap errors and call handle_error function
trap 'handle_error' ERR

set -e

docker context use remote

. .env

docker build  --build-arg SUPERSET_SECRET_KEY=${SUPERSET_SECRET_KEY} \
              --build-arg USERNAME=${USERNAME} \
              --build-arg FIRST_NAME=${FIRST_NAME} \
              --build-arg LAST_NAME=${LAST_NAME} \
              --build-arg EMAIL=${EMAIL} \
              --build-arg PASSWORD=${PASSWORD} \
              -t ito/superset:latest -f ./dockerfile .

docker stack rm superset-stack

echo "Sleep 5s"
sleep 5

docker stack deploy --prune --resolve-image always -c superset-stack.yml superset-stack

docker context use default