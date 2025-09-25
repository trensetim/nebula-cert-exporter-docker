#!/usr/bin/env bash

PROJECT_DIR="$( git rev-parse --show-toplevel )"

mkdir -p "$PROJECT_DIR/build/test/generated-certs"
NEBULA_CERT_CMD='docker run --rm -it -v "$PROJECT_DIR/build/test/generated-certs:/mnt" --entrypoint /bin/nebula-cert --workdir /mnt --user $(id -u):$(id -g) docker-registry.timtrense.com/tim/nebula-docker:latest'
eval $NEBULA_CERT_CMD ca -name "Test"
eval $NEBULA_CERT_CMD sign -name "Test" -groups "groupa,groupb" -ip "192.168.0.1/24" -subnets "192.168.0.0/24,192.168.1.0/24" -ca-crt /mnt/ca.crt -ca-key /mnt/ca.key -duration 24h
