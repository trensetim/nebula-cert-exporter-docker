#!/usr/bin/env python3

import os
import signal
import json
from threading import Event
from nebula_cli import NebulaCli
from nebula_exporter import NebulaExporter, DEFAULT_PREFIX
from prometheus_client.core import REGISTRY
from prometheus_client import start_http_server, GC_COLLECTOR, PLATFORM_COLLECTOR, PROCESS_COLLECTOR

if __name__ == "__main__":
    print("Starting nebula certificate exporter...")

    bind_ip = os.environ.get("BIND_IP", "0.0.0.0")
    bind_port = int(os.environ.get("BIND_PORT", "9114"))
    binaries_location = os.environ.get("BINARIES_LOCATION", ".")
    certs_directory = os.environ.get("CERTS_DIRECTORY", ".")
    include_system_metrics = os.environ.get("INCLUDE_SYSTEM_METRICS", "false").lower() == "true"
    prefix = os.environ.get("PREFIX", DEFAULT_PREFIX)

    print("Configuration is: " +json.dumps({
        'bind_ip': bind_ip,
        'bind_port': bind_port,
        'binaries_location': binaries_location,
        'certs_directory': certs_directory,
        'include_system_metrics': include_system_metrics,
        'prefix': prefix
    }))

    cli = NebulaCli(binaries_location=binaries_location)
    impl = NebulaExporter(cli=cli, certs_directory=certs_directory, prefix=prefix)
    REGISTRY.register(impl)

    if not include_system_metrics:
        REGISTRY.unregister(GC_COLLECTOR)
        REGISTRY.unregister(PLATFORM_COLLECTOR)
        REGISTRY.unregister(PROCESS_COLLECTOR)

    shutdown_event = Event()
    signal.signal(signal.SIGINT, lambda s, f: shutdown_event.set())
    signal.signal(signal.SIGTERM, lambda s, f: shutdown_event.set())

    server, thread = start_http_server(bind_port, addr=bind_ip, registry=REGISTRY)
    print("Up.")
    shutdown_event.wait()
    print("Shutting down...")
    server.shutdown()
    thread.join()
    print("Goodbye!")
