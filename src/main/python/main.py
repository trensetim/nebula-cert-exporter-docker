#!/usr/bin/env python3

import os
from http_server import Webserver
from nebula_cli import NebulaCli
from nebula_exporter import NebulaExporter, NebulaExporterHttpHandler

if __name__ == "__main__":
    bind_ip = os.environ.get("BIND_IP", "0.0.0.0")
    bind_port = int(os.environ.get("BIND_PORT", "9114"))
    binaries_location = os.environ.get("BINARIES_LOCATION", ".")
    certs_directory = os.environ.get("CERTS_DIRECTORY", ".")

    cli = NebulaCli(binaries_location=binaries_location)
    impl = NebulaExporter(cli=cli, certs_directory=certs_directory)
    http_handler = NebulaExporterHttpHandler(exporter=impl)
    server = Webserver(bind_address=(bind_ip, bind_port), on_get=http_handler.on_get)
    server.run()
