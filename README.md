A [Prometheus](https://prometheus.io)-exporter for [Nebula](https://nebula.defined.net/docs/)-Certificates metadata information.

# Usage
The exporter provides prometheus-compatible metrics on an http endpoint from a nebula certificate on the local filesystem.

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
- `INCLUDE_SYSTEM_METRICS`
  `Default=false`
  Whether to include the python GC, Platform and Process metrics that the prometheus SDK ships by default.
  Needs to be set to `true` (matching that case) to enable them.
- `PREFIX`
  `Default=nebulacertificate`
  The prefix for all generated nebula-specific metrics (if the system metrics are enabled, they do not carry that prefix).
  Cannot be omitted.

## Mounting the certificates
The `CERTS_DIRECTORY` is walked recursively to find all certificate files in there.
Currently there is only one `NebulaCertFilefilter` implemented, which includes all files in there, which match `*.(pem|crt)`.

### Docker Image Configuration
The container image will
- already contain the binaries. No need to set `BINARIES_LOCATION`.
- run on the default port and ip. No need to set `BIND_IP=0.0.0.0 BIND_PORT=9114`.
- expect the certificates to get mounted on `CERTS_DIRECTORY=/nebula-certs`.
- run as user `1001:1001` (thus, the certificates need to be readable by that user).

## Adjusting the user on downstream images

```dockerfile
# Dockerfile
ARG USER=1002:1002
USER 0:0
RUN chown -R ${USER} ${INSTALL_DIR}
RUN chown -R ${USER} ${CERTS_DIRECTORY}
USER ${USER}
```

## Docker Image Tags
The image tag format is `:VERSION-PLATFORM-ARCH` where:
- `VERSION` is the version of this binary, or `latest`
- `PLATFORM` is `linux`, nothing else supported right now.
- `ARCH` is the CPU architecture. Can be omitted to target a multi-arch image.

The `:latest` equals `:latest-linux` (multiarch).

# Metrics

All metrics are prefixed according to the [configuration](#configuration).

- `not_before_timestamp_seconds` posix timestamp of the certificate validity
- `not_after_timestamp_seconds` posix timestamp of the certificate validity
- `is_ca` either 0 or 1 depending on if that cert represents a CA
- `name_info` always 1; carries a "name" label with the human-readable name
- `ip_info` always 1; carries an "ip" label with the CIDR-notation of the address (and subnet) that the certificate is signed for
- `subnet_info` always 1; carries a "subnet" label with its CIDR notation; gets repeated for all subnet the certificate expresses
- `group_info` always 1; carries a "group" label; gets repeated for all subnet the certificate expresses
- `file_read_error_info` either 0 or 1 if there was an I/O error when reading the certificate, or decoding failed. has an "error" label for the message
- `file_size_bytes` the certificate file size, if the file is `stat`-able
- `file_mtime_seconds` the posix last modification time of the certificate file, if the file is `stat`-able

Hint: A Posix-Timestamp is "SECONDS since EPOCH", as a floating point number.

On all these metrics, the following labels will be added:
- `path` The relative filename starting from the `CERTS_DIRECTORY`

On all non-`file_`-metrics, there are the following labels additionally:
- `fingerprint` The fingerprint of the certificate

# Grafana Dashboard

You can import a ready-made dashboard from [src/main/grafana/example.dashboard.json](./src/main/grafana/example.dashboard.json).

![Example Grafana Dashboard](./src/docs/example.grafanadashboard.screenshot.png)

# Alertrules

You can get some inspiration for your alertrules in [src/main/prometheus/alertrules.yaml](./src/main/prometheus/alertrules.yaml).
These obviously should be adjusted to your use case and only target the standard parameters. For example, if you rotate your certificates daily with generated lifetimes of 7d, you will probably find the "14d remaining validity" default threshold too long.
