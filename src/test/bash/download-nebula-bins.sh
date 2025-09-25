#!/usr/bin/env bash

PROJECT_DIR="$( git rev-parse --show-toplevel )"

mkdir -p "$PROJECT_DIR/build/bin"
wget -O "$PROJECT_DIR/build/bin/nebula-linux-amd64.tar.gz" https://github.com/slackhq/nebula/releases/download/v1.9.4/nebula-linux-amd64.tar.gz
tar -xzf "$PROJECT_DIR/build/bin/nebula-linux-amd64.tar.gz" -C "$PROJECT_DIR/build/bin"
rm "$PROJECT_DIR/build/bin/nebula-linux-amd64.tar.gz"
