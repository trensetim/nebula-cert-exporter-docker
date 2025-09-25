A [Prometheus](https://prometheus.io)-exporter for [Nebula](https://nebula.defined.net/docs/)-Certificates metadata information.

# Usage
The exporter provides prometheus-compatible metrics on an http endpoint from a nebula certificate on the local filesystem.

## Call-Convention
```
http://<exporter-address-and-port>/metrics?target=<path>
```

### Parameters
- `target`
  REQUIRED
  A relative filesystem path to the certificate that is to be introspected.
  Will get suffixed with `.crt` if not already given.
  Hint: Requires URL-encoding

### Example
```
https://example.com:9999/metrics?target=mynetwork%2Fca
```

## Configuration
All configuration can be supplied via environment variables

- `BIND_IP`
  `Default=0.0.0.0`
  Where to listen on
- `BIND_PORT`
  `Default=9114`
  Which port to listen on
- `BINARIES_LOCATION`
  `Default=.`
  Where the nebula binaries are installed. See [their GitHub releases](https://github.com/slackhq/nebula/releases).
- `CERTS_DIRECTORY`
  `Default=.`
  Where the nebula certificates are placed (eg. ...mounted to).

### Docker Image Configuration
The container image will
- already contain the binaries. No need to set `BINARIES_LOCATION`.
- run on the default port and ip. No need to set `BIND_IP=0.0.0.0 BIND_PORT=9114`.
- expect the certificates to get mounted on `CERTS_DIRECTORY=/nebula-certs`.
- run as user `1001:1001` (thus, the certificates need to be readable by that user).

## Docker Image Tags
The image tag format is `:VERSION-NEBULAVERSION-PLATFORM-ARCH` where:
- `VERSION` is the version of this binary, or `latest`
- `NEBULAVERSION` is the version of the nebula binaries, or `latest` (as of the build of that image).
- `PLATFORM` is `linux`, nothing else supported right now.
- `ARCH` is the CPU architecture. Can be omitted to target a multi-arch image.

The `:latest` equals `:latest-latest-linux` (multiarch).

# Metrics
- `nebula_cert_is_ca` Either 0 or 1 depending on if that cert represents a CA.
- `nebula_cert_not_before_timestamp` Posix-Timestamp
- `nebula_cert_not_after_timestamp` Posix-Timestamp

Hint: A Posix-Timestamp is "SECONDS since EPOCH", as a floating point number.

On all these metrics, the following labels will be added:
- `cert_name` The human-readable name of the certificate
- `fingerprint` The fingerprint of the certificate
