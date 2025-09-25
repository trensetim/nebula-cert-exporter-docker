#!/usr/bin/env python3

from datetime import datetime
import json
import subprocess

class NebulaCert:
    name: str
    fingerprint: str
    signature: str
    not_before: datetime = datetime.now()
    not_after: datetime = datetime.now()
    is_ca: bool = False
    issuer: str = None
    public_key: str = None
    curve: str = None
    ips: list[str] = []
    groups: list[str] = []
    subnets: list[str] = []

    def __init__(self, name: str, fingerprint: str, signature: str = None):
        self.name = name
        self.fingerprint = fingerprint
        self.signature = signature

class _CliResult:
    stdout: str
    stderr: str
    returncode: int

    def __init__(self, stdout: str, stderr: str, returncode: int):
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode

class _SuccessfulCliResult:
    stdout: str
    def __init__(self, stdout: str):
        self.stdout = stdout

class NebulaCli:
    """Command Line Interface wrapper for `nebula-cert`."""

    binaries_location: str

    def __init__(self, binaries_location: str = "."):
        self.binaries_location = binaries_location

    def _exec(self, args) -> _CliResult:
        command = [self.binaries_location + "/nebula-cert"] + args
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        return _CliResult(stdout=result.stdout, stderr=result.stderr, returncode=result.returncode)

    def _exec_assert_successful(self, args) -> _SuccessfulCliResult:
        """Run the nebula-cert cli command with the provided arguments and assert it was successful."""
        result = self._exec(args)
        if result.returncode != 0:
            raise IOError(f"Command '{' '.join(args)}' failed with exit code {result.returncode}: {result.stderr}")
        return _SuccessfulCliResult(stdout=result.stdout)

    def _print_nebula_cert_json(self, path: str):
        return self._exec_assert_successful(["print", "-json", "-path", path])

    def load_nebula_cert(self, path: str) -> NebulaCert:
        """Load a Nebula certificate from the specified file path."""
        result = self._print_nebula_cert_json(path)
        cert_data = json.loads(result.stdout)
        details = cert_data.get("details", {})
        fingerprint = cert_data.get("fingerprint")
        signature = cert_data.get("signature")
        if details is None:
            raise IOError("Certificate details are missing")
        if fingerprint is None:
            raise IOError("Certificate fingerprint is missing")
        if signature is None:
            raise IOError("Certificate signature is missing")
        if details.get("notBefore") is None or details.get("notAfter") is None:
            raise IOError("Certificate validity period is missing")
        if details.get("name") is None:
            raise IOError("Certificate name is missing")
        if details.get("publicKey") is None:
            raise IOError("Certificate public key is missing")

        cert = NebulaCert(
            name=details["name"],
            fingerprint=fingerprint,
            signature=signature
        )
        cert.not_before = datetime.fromisoformat(details["notBefore"].replace("Z", "+00:00"))
        cert.not_after = datetime.fromisoformat(details["notAfter"].replace("Z", "+00:00"))
        cert.is_ca = details.get("isCa", False)
        cert.issuer = details.get("issuer", None)
        cert.public_key = details["publicKey"]
        cert.curve = cert_data.get("curve", None)
        cert.ips = cert_data.get("ips", [])
        cert.groups = cert_data.get("groups", [])
        cert.subnets = cert_data.get("subnets", [])
        return cert
