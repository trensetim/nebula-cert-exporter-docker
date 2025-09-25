#!/usr/bin/env python3
"""
Attributions:
- inspired by https://gist.github.com/mdonkers/63e115cc0c79b4f6b8b3a6b797e485c7
"""
from enum import Enum
from urllib.parse import urlparse, parse_qs
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Callable, TypeAlias
import logging

class HttpResponse:
    status: HTTPStatus
    headers: dict[str, str]
    body: bytearray

    def __init__(self, status: HTTPStatus, headers: dict[str, str] = None, body: bytearray = None):
        self.status = status
        self.headers = headers if headers is not None else {}
        self.body = body

class HttpMethod(Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"
    CONNECT = "CONNECT"

class HttpRequest:
    method: HttpMethod
    path: str
    fragment: str
    query_params: dict[str, str]
    headers: dict[str, str]
    body: bytearray

    def __init__(self, method: HttpMethod, path: str, fragment: str, query_params: dict[str, str], headers: dict[str, str], body: bytearray):
        self.method = method
        self.path = path
        self.fragment = fragment
        self.query_params = query_params
        self.headers = headers
        self.body = body

HttpRequestHandler: TypeAlias = Callable[[HttpRequest], HttpResponse]

class HttpParseException(Exception):
    suggested_status: HTTPStatus
    def __init__(self, suggested_status: HTTPStatus):
        self.suggested_status = suggested_status

class _RequestHandler(BaseHTTPRequestHandler):
    max_payload_size = 10 * 1024 * 1024 # 10MB
    on_get: HttpRequestHandler = None

    def __init__(self, *args, on_get: HttpRequestHandler = None, **kwargs):
        self.on_get = on_get
        super().__init__(*args, **kwargs)

    def _read_request_body(self, method: HttpMethod) -> bytearray:
        if method not in (HttpMethod.POST, HttpMethod.PUT, HttpMethod.PATCH):
            return None

        content_length = int(self.headers.get('Content-Length', -1))
        if content_length < 0:
            raise HttpParseException(411) # Length Required
        if content_length > self.max_payload_size:
            raise HttpParseException(413) # Payload Too Large
        return self.rfile.read(content_length)

    def parse_request_path(self) -> tuple[str, str, dict[str, str]]:
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        fragment = parsed_url.fragment
        query_params = {k: v[0] for k, v in parse_qs(parsed_url.query).items()}
        return path, fragment, query_params

    def _handle_request(self, method: HttpMethod):
        if method not in HttpMethod:
            self.send_response(400) # Bad Request
            self.end_headers()
            return

        try:
            body = self._read_request_body(method)
        except HttpParseException as error:
            self.send_response(error.suggested_status.value, error.suggested_status.phrase)
            self.end_headers()
            self.flush_headers()
            self.finish()
            return

        path_real, path_fragment, path_query = self.parse_request_path()

        request = HttpRequest(
            method=method,
            path=path_real,
            fragment=path_fragment,
            query_params=path_query,
            headers=dict(self.headers),
            body=body
        )

        response = None
        if method == HttpMethod.GET and self.on_get:
            response = self.on_get(request)

        if response is None:
            self.send_response(501) # Not Implemented
            self.end_headers()
            return

        self.send_response(response.status.value, response.status.phrase)
        for k, v in response.headers.items():
            self.send_header(k, v)
        self.end_headers()
        if response.body is not None:
            self.wfile.write(response.body)

    def do_GET(self):
        self._handle_request(HttpMethod.GET)

class Webserver:
    _server = None

    def __init__(self, bind_address, on_get: Callable[[str, str], str]):
        self._server = HTTPServer(bind_address, lambda *args, **kwargs: _RequestHandler(*args, on_get=on_get, **kwargs), False)

    def run(self):
        logging.info("Starting server on %s:%d", *self._server.server_address)
        try:
            self._server.server_bind()
            self._server.server_activate()
            self._server.serve_forever()
        except KeyboardInterrupt:
            logging.debug("Keyboard interrupt received, stopping webserver")
        except RuntimeError as e:
            logging.error("Webserver error: %s", e)
        finally:
            logging.info("Stopping server...")
            self._server.server_close()
            logging.info("Server stopped")
