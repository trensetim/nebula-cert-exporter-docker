#!/usr/bin/env python3

import re
from http_server import HttpRequest, HttpResponse, HTTPStatus, HttpParseException
from nebula_cli import NebulaCli

class Metric:
    name: str
    description: str = ""
    metric_type: str = "gauge"    # e.g., gauge, counter
    labels: dict[str, str]
    value: float
    def __init__(self, name: str, description: str, metric_type: str, labels: dict[str, str], value: float):
        self.name = name
        self.description = description
        self.metric_type = metric_type
        self.labels = labels
        self.value = value

class NebulaExporter:
    certs_directory: str = "."
    cli: NebulaCli

    def __init__(self, cli: NebulaCli, certs_directory: str = "."):
        self.cli = cli
        self.certs_directory = certs_directory

    def on_metrics(self, cert_path: str) -> list[Metric]:
        # Implement your metrics generation logic here
        cert = self.cli.load_nebula_cert(self.certs_directory + "/" + cert_path)
        metrics = [
            Metric(
                name="nebula_cert_not_before_timestamp",
                metric_type="gauge",
                description="The timestamp when the certificate becomes valid",
                labels={"cert": cert.name, "fingerprint": cert.fingerprint},
                value=cert.not_before.timestamp()
            ),
            Metric(
                name="nebula_cert_not_after_timestamp",
                metric_type="gauge",
                description="The timestamp when the certificate expires",
                labels={"cert": cert.name, "fingerprint": cert.fingerprint},
                value=cert.not_after.timestamp()
            ),
            Metric(
                name="nebula_cert_is_ca",
                metric_type="gauge",
                description="Whether the certificate is a CA certificate",
                labels={"cert": cert.name, "fingerprint": cert.fingerprint},
                value=1.0 if cert.is_ca else 0.0
            )
        ]
        return metrics

class NebulaExporterHttpHandler:
    exporter: NebulaExporter

    def __init__(self, exporter: NebulaExporter):
        self.exporter = exporter

    def _parse_target(self, request: HttpRequest) -> str:
        target = request.query_params.get("target", "ca.crt").strip()
        if not target.endswith(".crt"):
            target += ".crt"

        # Validation to prevent directory traversal and invalid characters
        if not target:
            raise HttpParseException(HTTPStatus.NOT_ACCEPTABLE)
        if not re.match(r'^[a-zA-Z0-9\-_/\. ]+$', target):
            raise HttpParseException(HTTPStatus.NOT_ACCEPTABLE)
        if ".." in target:
            raise HttpParseException(HTTPStatus.NOT_ACCEPTABLE)
        if re.search(r'\./', target) is not None or re.search(r'//', target) is not None:
            raise HttpParseException(HTTPStatus.NOT_ACCEPTABLE)
        if re.search(r'\s+', target) is not None:
            raise HttpParseException(HTTPStatus.NOT_ACCEPTABLE)
        if target.startswith("/") or target.endswith("/") or target.startswith(".") or target.endswith("."):
            raise HttpParseException(HTTPStatus.NOT_ACCEPTABLE)
        if len(target) > (2**(16-1))-1:
            raise HttpParseException(HTTPStatus.NOT_ACCEPTABLE)

        return target

    def _render(self, metrics: list[Metric]) -> str:
        lines = []
        for metric in metrics:
            if metric.description:
                lines.append(f"# HELP {metric.name} {metric.description}")
            if metric.metric_type:
                lines.append(f"# TYPE {metric.name} {metric.metric_type}")
            label_str = ",".join(f'{k}="{v}"' for k, v in metric.labels.items())
            if label_str:
                lines.append(f'{metric.name}{{{label_str}}} {metric.value}')
        return "\n".join(lines).encode('utf-8')

    def on_get(self, request: HttpRequest) -> HttpResponse:
        if request.path != "/metrics":
            return HttpResponse(
                status=HTTPStatus.NOT_FOUND,
                headers={"Content-Type": "text/plain"},
                body=b"Not Found"
            )

        target = "ca.crt"
        try:
            target = self._parse_target(request)
        except HttpParseException as e:
            return HttpResponse(
                status=e.suggested_status,
                headers={"Content-Type": "text/plain"},
                body=b"Query parameter 'target' is invalid"
            )

        metrics = self.exporter.on_metrics(target)
        response_body = self._render(metrics)
        return HttpResponse(
            status=HTTPStatus.OK,
            headers={"Content-Type": "text/plain"},
            body=response_body
        )
