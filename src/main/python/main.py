#!/usr/bin/env python3

import os
import signal
from threading import Event
from nebula_cli import NebulaCli
from nebula_exporter import NebulaExporter
from prometheus_client.core import REGISTRY
from prometheus_client import start_http_server

if __name__ == "__main__":
    bind_ip = os.environ.get("BIND_IP", "0.0.0.0")
    bind_port = int(os.environ.get("BIND_PORT", "9114"))
    binaries_location = os.environ.get("BINARIES_LOCATION", ".")
    certs_directory = os.environ.get("CERTS_DIRECTORY", ".")

    cli = NebulaCli(binaries_location=binaries_location)
    impl = NebulaExporter(cli=cli, certs_directory=certs_directory)
    REGISTRY.register(impl)

    shutdown_event = Event()
    signal.signal(signal.SIGINT, lambda s, f: shutdown_event.set())
    signal.signal(signal.SIGTERM, lambda s, f: shutdown_event.set())

    server, thread = start_http_server(bind_port, addr=bind_ip, registry=REGISTRY)
    print(f"Up. (Listening on {bind_ip}:{bind_port})")
    shutdown_event.wait()
    server.shutdown()
    thread.join()
