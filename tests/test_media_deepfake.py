from unittest.mock import patch

import pytest

from backend.app.media_deepfake import (
    MediaDeepfakeError,
    fetch_public_image,
    validate_public_image_host_resolution,
)


def _dns_result(address: str):
    return [(0, 0, 0, "", (address, 443))]


def test_public_image_host_rejects_private_dns_answers():
    with patch("backend.app.media_deepfake.socket.getaddrinfo", return_value=_dns_result("10.0.0.8")):
        with pytest.raises(MediaDeepfakeError, match="image_url_not_public"):
            validate_public_image_host_resolution("images.example", 443)


def test_public_image_host_rejects_mixed_public_and_private_dns_answers():
    answers = _dns_result("93.184.216.34") + _dns_result("192.168.1.2")
    with patch("backend.app.media_deepfake.socket.getaddrinfo", return_value=answers):
        with pytest.raises(MediaDeepfakeError, match="image_url_not_public"):
            validate_public_image_host_resolution("images.example", 443)


def test_public_image_host_accepts_only_public_dns_answers():
    with patch("backend.app.media_deepfake.socket.getaddrinfo", return_value=_dns_result("93.184.216.34")):
        validate_public_image_host_resolution("images.example", 443)


def test_public_image_host_rejects_dns_failure():
    with patch("backend.app.media_deepfake.socket.getaddrinfo", return_value=[]):
        with pytest.raises(MediaDeepfakeError, match="image_url_dns_failed"):
            validate_public_image_host_resolution("images.example", 443)


def test_public_image_fetch_pins_the_validated_ip_and_keeps_tls_hostname():
    class FakeSocket:
        def close(self):
            pass

    class FakeTLSContext:
        server_hostname = None

        def wrap_socket(self, raw_socket, *, server_hostname):
            self.server_hostname = server_hostname
            return raw_socket

    class FakeResponse:
        status = 200
        delivered = False

        def getheader(self, name):
            return {"Content-Length": "5", "Content-Type": "image/jpeg; charset=binary"}.get(name)

        def read(self, amount):
            if self.delivered:
                return b""
            self.delivered = True
            return b"image"[:amount]

    context = FakeTLSContext()
    raw_socket = FakeSocket()
    destinations = []
    dns_answers = _dns_result("93.184.216.34")

    def request(connection, method, path, *, headers):
        assert method == "GET"
        assert path == "/photo.jpg?size=small"
        assert headers["User-Agent"].startswith("EKTHETO-")
        assert connection.host == "images.example"
        connection.connect()

    with (
        patch("backend.app.media_deepfake.socket.getaddrinfo", return_value=dns_answers) as dns,
        patch("backend.app.media_deepfake.socket.create_connection", side_effect=lambda address, _timeout: destinations.append(address) or raw_socket),
        patch("backend.app.media_deepfake.system_ssl_context", return_value=context),
        patch("backend.app.media_deepfake._PinnedHTTPSConnection.request", autospec=True, side_effect=request),
        patch("backend.app.media_deepfake._PinnedHTTPSConnection.getresponse", autospec=True, return_value=FakeResponse()),
    ):
        data, content_type = fetch_public_image("https://images.example/photo.jpg?size=small", 10)

    assert data == b"image"
    assert content_type == "image/jpeg"
    assert destinations == [("93.184.216.34", 443)]
    assert context.server_hostname == "images.example"
    dns.assert_called_once()


def test_public_image_fetch_enforces_streamed_byte_limit():
    class FakeSocket:
        def close(self):
            pass

    class FakeTLSContext:
        def wrap_socket(self, raw_socket, *, server_hostname):
            return raw_socket

    class FakeResponse:
        status = 200

        def getheader(self, name):
            return {"Content-Type": "image/jpeg"}.get(name)

        def read(self, amount):
            return b"123456"[:amount]

    def request(connection, *_args, **_kwargs):
        connection.connect()

    with (
        patch("backend.app.media_deepfake.socket.getaddrinfo", return_value=_dns_result("93.184.216.34")),
        patch("backend.app.media_deepfake.socket.create_connection", return_value=FakeSocket()),
        patch("backend.app.media_deepfake.system_ssl_context", return_value=FakeTLSContext()),
        patch("backend.app.media_deepfake._PinnedHTTPSConnection.request", autospec=True, side_effect=request),
        patch("backend.app.media_deepfake._PinnedHTTPSConnection.getresponse", autospec=True, return_value=FakeResponse()),
    ):
        with pytest.raises(MediaDeepfakeError, match="image_too_large"):
            fetch_public_image("https://images.example/photo.jpg", 5)


def test_public_image_fetch_rejects_redirects_without_following_them():
    class FakeSocket:
        def close(self):
            pass

    class FakeTLSContext:
        def wrap_socket(self, raw_socket, *, server_hostname):
            return raw_socket

    class RedirectResponse:
        status = 302

        def getheader(self, name):
            return "http://127.0.0.1/private" if name == "Location" else None

    def request(connection, *_args, **_kwargs):
        connection.connect()

    with (
        patch("backend.app.media_deepfake.socket.getaddrinfo", return_value=_dns_result("93.184.216.34")),
        patch("backend.app.media_deepfake.socket.create_connection", return_value=FakeSocket()),
        patch("backend.app.media_deepfake.system_ssl_context", return_value=FakeTLSContext()),
        patch("backend.app.media_deepfake._PinnedHTTPSConnection.request", autospec=True, side_effect=request),
        patch("backend.app.media_deepfake._PinnedHTTPSConnection.getresponse", autospec=True, return_value=RedirectResponse()),
    ):
        with pytest.raises(MediaDeepfakeError, match="image_url_fetch_failed"):
            fetch_public_image("https://images.example/photo.jpg", 10)
