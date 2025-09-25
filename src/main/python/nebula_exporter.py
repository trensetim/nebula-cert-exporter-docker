#!/usr/bin/env python3

import os
from typing import Generator
from abc import abstractmethod
from nebula_cli import NebulaCert, NebulaCli
from prometheus_client.core import Metric, GaugeMetricFamily, InfoMetricFamily
from prometheus_client.registry import Collector

DEFAULT_PREFIX = "nebulacertificate"

class NebulaCertFilefilter:
    @abstractmethod
    def matches(self, path: str) -> bool:
        pass

class DefaultNebulaCertFilefilter(NebulaCertFilefilter):
    def matches(self, path: str) -> bool:
        return path.endswith(".crt") or path.endswith(".pem")

class NebulaCertFileStats:
    path: str
    size: int
    mtime: float

class NebulaMetricFamilySet:
    _labels = ["path", "fingerprint"]
    file_read_error: GaugeMetricFamily
    file_size: GaugeMetricFamily
    file_mtime: GaugeMetricFamily

    name: InfoMetricFamily

    not_before: GaugeMetricFamily
    not_after: GaugeMetricFamily
    is_ca: GaugeMetricFamily
    ip: InfoMetricFamily
    subnet: InfoMetricFamily
    group: InfoMetricFamily

    def __init__(self, prefix: str = DEFAULT_PREFIX):
        self.file_read_error = GaugeMetricFamily(
            name=f"{prefix}_file_read_error",
            unit="info",
            documentation="Information metric whether an error occurred while reading the certificate file",
            labels=["path", "error"]
        )
        self.file_size = GaugeMetricFamily(
            name=f"{prefix}_file_size",
            unit="bytes",
            documentation="The size of the certificate file in bytes",
            labels=["path"]
        )
        self.file_mtime = GaugeMetricFamily(
            name=f"{prefix}_file_mtime",
            unit="seconds",
            documentation="The last modification time of the certificate file",
            labels=["path"]
        )
        self.name = InfoMetricFamily(
            name=f"{prefix}_name",
            documentation="The certified subject name",
            labels=NebulaMetricFamilySet._labels
        )
        self.not_before = GaugeMetricFamily(
            name=f"{prefix}_not_before_timestamp",
            documentation="The timestamp when the certificate becomes valid",
            unit="seconds",
            labels=NebulaMetricFamilySet._labels
        )
        self.not_after = GaugeMetricFamily(
            name=f"{prefix}_not_after_timestamp",
            documentation="The timestamp when the certificate expires",
            unit="seconds",
            labels=NebulaMetricFamilySet._labels
        )
        self.is_ca = GaugeMetricFamily(
            name=f"{prefix}_is_ca",
            documentation="Whether the certificate is a CA certificate",
            labels=NebulaMetricFamilySet._labels
        )
        self.ip = InfoMetricFamily(
            name=f"{prefix}_ip",
            documentation="The certified IP address",
            labels=NebulaMetricFamilySet._labels + ["ip"]
        )
        self.subnet = InfoMetricFamily(
            name=f"{prefix}_subnet",
            documentation="One of the certified subnets",
            labels=NebulaMetricFamilySet._labels + ["subnet"]
        )
        self.group = InfoMetricFamily(
            name=f"{prefix}_group",
            documentation="One of the groups the certificate belongs to",
            labels=NebulaMetricFamilySet._labels + ["group"]
        )

    def _get_samples_labels(self, path: str, cert: NebulaCert) -> list[str]:
        return [path, cert.fingerprint]

    def _get_stats_labels(self, path: str) -> list[str]:
        return [path, ""]

    def add_stats(self, filepath: str, stats: NebulaCertFileStats):
        labels = self._get_stats_labels(filepath)
        self.file_size.add_metric(value=stats.size, labels=labels)
        self.file_mtime.add_metric(value=stats.mtime, labels=labels)

    def add_samples(self, filepath: str, cert: NebulaCert):
        labels = self._get_samples_labels(filepath, cert)
        self.not_before.add_metric(value=cert.not_before.timestamp(), labels=labels)
        self.not_after.add_metric(value=cert.not_after.timestamp(), labels=labels)
        self.is_ca.add_metric(value=1 if cert.is_ca else 0, labels=labels)
        for ip in cert.ips:
            self.ip.add_metric(value={"ip": ip},labels=labels)
        for subnet in cert.subnets:
            self.subnet.add_metric(value={"subnet": subnet}, labels=labels)
        for group in cert.groups:
            self.group.add_metric(value={"group": group}, labels=labels)
        self.name.add_metric(value={"name": cert.name}, labels=labels)
        self.file_read_error.add_metric(value=0, labels=([filepath, ""]))

    def add_error(self, filepath: str, error: Exception):
        error_text: str = "unknown"
        if error.args is not None and len(error.args) > 0:
            error_text = str(error.args[0])
        elif error is not None:
            error_text = str(error)
        labels = [filepath, error_text]
        self.file_read_error.add_metric(value=1, labels=labels)

    def all(self) -> Generator[Metric, None, None]:
        yield self.file_read_error
        yield self.file_size
        yield self.file_mtime
        yield self.name
        yield self.not_before
        yield self.not_after
        yield self.is_ca
        yield self.ip
        yield self.subnet
        yield self.group

class NebulaExporter(Collector):
    certs_directory: str = "."
    certs_filefilter: NebulaCertFilefilter = DefaultNebulaCertFilefilter()
    prefix: str
    cli: NebulaCli

    def __init__(self, cli: NebulaCli, certs_directory: str = ".", prefix: str = DEFAULT_PREFIX):
        self.cli = cli
        self.certs_directory = certs_directory
        self.prefix = prefix

    def _process_cert(self, full_path: str, metrics: NebulaMetricFamilySet):
        relative_path = os.path.relpath(full_path, self.certs_directory)
        stats = NebulaCertFileStats()
        try:
            stat = os.stat(full_path)
            stats.size = stat.st_size
            stats.mtime = stat.st_mtime
        except Exception as e:
            metrics.add_error(relative_path, e)
            return
        metrics.add_stats(relative_path, stats)

        cert: NebulaCert
        try:
            cert = self.cli.load_nebula_cert(full_path)
        except Exception as e:
            metrics.add_error(relative_path, e)
            return
        metrics.add_samples(relative_path, cert)

    def _walk_certs(self, metrics: NebulaMetricFamilySet):
        for directory, _, files in os.walk(self.certs_directory):
            for f in files:
                path = os.path.join(directory, f)
                if not self.certs_filefilter.matches(path):
                    continue
                self._process_cert(path, metrics)

    def collect(self) -> Generator[Metric, None, None]:
        metrics = NebulaMetricFamilySet(self.prefix)
        self._walk_certs(metrics)
        yield from metrics.all()
