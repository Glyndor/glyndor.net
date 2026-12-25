import contextlib
import io
import json
import re
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit
from urllib.request import Request

import check_deployed

HOME = '<link rel="stylesheet" href="/_astro/base.abc.css">'
BUILT = HOME.encode()
COMMIT = "a" * 40
OLD_COMMIT = "b" * 40
MARKER = json.dumps({"commit": COMMIT}).encode()
SCHEME = "refused: the base must be https://, or http://127.0.0.1:<port> for tests"
USER_INFO = "refused: the base must not carry user info"
PORT_ZERO = "refused: the base must not use the port 0"
COMMIT_LINE = 'refused: the commit "{}" must be 40 lower-case hex characters'


def serve(test, status, body):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(status)
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *arguments):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    return f"http://127.0.0.1:{server.server_port}/"


def serve_routes(test, routes):
    """A server that answers each path in routes with (status, location, body); any other path is a 404."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            status, location, body = routes.get(self.path.split("?", 1)[0], (404, "", b""))
            self.send_response(status)
            if location:
                self.send_header("Location", location)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *arguments):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    return f"http://127.0.0.1:{server.server_port}/"


def serve_trickle(test, body, interval):
    """A server that sends the headers, then one byte of body every interval seconds."""
    stop = threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            for byte in body:
                if stop.wait(interval):
                    return
                try:
                    self.wfile.write(bytes([byte]))
                except OSError:
                    return

        def log_message(self, *arguments):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    test.addCleanup(stop.set)
    return f"http://127.0.0.1:{server.server_port}/"


def usage(arguments):
    """The exit status and printed lines for arguments that are not a base and a folder."""
    output = io.StringIO()
    with contextlib.redirect_stderr(output):
        status = check_deployed.main(arguments)
    return status, output.getvalue().splitlines()


def serve_redirect(test, location, hits):
    """A server whose home page redirects to location; {port} is this server's port.

    Every path it receives is appended to hits.
    """

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            hits.append(self.path)
            if self.path == "/":
                self.send_response(302)
                self.send_header("Location", location.format(port=self.server.server_port))
                self.send_header("Content-Length", "0")
                self.end_headers()
            else:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(BUILT)

        def log_message(self, *arguments):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    return f"http://127.0.0.1:{server.server_port}/"


def refused(base):
    """The exit status and printed lines for a base that must be refused before any request."""
    output = io.StringIO()
    with tempfile.TemporaryDirectory() as directory:
        Path(directory, "index.html").write_bytes(BUILT)
        with mock.patch.object(check_deployed, "wait", side_effect=AssertionError("a request was made")):
            with contextlib.redirect_stdout(output):
                status = check_deployed.main([base, directory, COMMIT])
    return status, output.getvalue().splitlines()


def wait(url):
    return check_deployed.wait(url, BUILT, attempts=2, pause=0)


def wait_with_marker(test, marker, **options):
    """Whether this build passes when the home page is the built one and /build.json answers with marker."""
    url = serve_routes(test, {"/": (200, "", BUILT), "/build.json": marker})
    return check_deployed.wait(url, BUILT, COMMIT, attempts=2, pause=0, **options)


class Deployed(unittest.TestCase):
    def test_the_built_page_passes(self):
        self.assertTrue(wait(serve(self, 200, HOME)))

    def test_another_build_fails(self):
        self.assertFalse(wait(serve(self, 200, HOME.replace("abc", "old"))))

    def test_another_page_that_links_the_same_stylesheet_fails(self):
        # The stylesheet name is the same on every page of a build, so only the
        # bytes of the page itself can show that this is the built page.
        url = serve(self, 200, "<html><body><p>Other</p>" + HOME + "</body></html>")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertFalse(check_deployed.wait(url, BUILT, attempts=1, pause=0))
        line = output.getvalue().splitlines()[-1]
        self.assertRegex(line, r"served [0-9a-f]{12}, built [0-9a-f]{12}$")
        self.assertNotIn("Other", line)

    def test_a_page_that_differs_by_one_byte_fails(self):
        self.assertFalse(wait(serve(self, 200, HOME + "\n")))

    def test_an_error_status_fails(self):
        self.assertFalse(wait(serve(self, 500, HOME)))

    def test_nothing_listening_fails(self):
        self.assertFalse(wait("http://127.0.0.1:1/"))

    def test_the_built_page_with_this_build_marker_passes(self):
        self.assertTrue(wait_with_marker(self, (200, "", MARKER)))

    def test_the_built_page_with_an_old_marker_fails(self):
        self.assertFalse(wait_with_marker(self, (200, "", json.dumps({"commit": OLD_COMMIT}).encode())))

    def test_an_old_marker_prints_only_the_marker_line(self):
        url = serve_routes(self, {"/": (200, "", BUILT), "/build.json": (200, "", json.dumps({"commit": OLD_COMMIT}).encode())})
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertFalse(check_deployed.wait(url, BUILT, COMMIT, attempts=2, pause=0))
        lines = output.getvalue().splitlines()
        self.assertIn("the build marker is not this build", lines[0])
        self.assertIn(OLD_COMMIT, lines[0])
        self.assertIn(COMMIT, lines[0])
        self.assertNotIn("not this build: served", " ".join(lines))

    def test_a_missing_marker_fails(self):
        self.assertFalse(wait_with_marker(self, (404, "", b"")))

    def test_a_marker_that_is_not_json_fails(self):
        self.assertFalse(wait_with_marker(self, (200, "", b"commit " + COMMIT.encode())))

    def test_a_marker_that_is_not_an_object_with_a_commit_fails(self):
        for body in (json.dumps([COMMIT]), json.dumps({"sha": COMMIT}), json.dumps({"commit": 1}), json.dumps(COMMIT)):
            with self.subTest(body=body):
                self.assertFalse(wait_with_marker(self, (200, "", body.encode())))

    def test_a_marker_over_the_cap_fails(self):
        self.assertFalse(wait_with_marker(self, (200, "", b" " * 200 + MARKER), cap=100))

    def test_a_marker_redirect_to_another_host_fails(self):
        self.assertFalse(wait_with_marker(self, (302, "http://localhost/elsewhere", b"")))

    def test_main_passes_when_the_served_page_and_marker_are_this_build(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "index.html").write_bytes(BUILT)
            Path(directory, "build.json").write_bytes(MARKER)
            url = serve_routes(self, {"/": (200, "", BUILT), "/build.json": (200, "", MARKER)})
            self.assertEqual(check_deployed.main([url, directory, COMMIT]), 0)

    def test_main_without_a_built_home_page_fails_without_a_request(self):
        with tempfile.TemporaryDirectory() as directory:
            with mock.patch.object(check_deployed, "wait", side_effect=AssertionError("a request was made")):
                self.assertEqual(usage_of_main(["http://127.0.0.1:1", directory, COMMIT]), (1, ["dist has no built home page"]))

    def test_main_without_a_build_marker_fails_without_a_request(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "index.html").write_bytes(BUILT)
            with mock.patch.object(check_deployed, "wait", side_effect=AssertionError("a request was made")):
                self.assertEqual(usage_of_main(["http://127.0.0.1:1", directory, COMMIT]), (1, ["dist has no build marker"]))

    def test_a_commit_that_is_not_40_lower_case_hex_is_refused_on_its_own_line(self):
        for commit in ("A" * 40, "a" * 39, "g" * 40):
            with self.subTest(commit=commit):
                self.assertEqual(usage_of_main(["https://example.org", "dist", commit]), (2, [COMMIT_LINE.format(commit)]))

    def test_a_commit_with_a_newline_or_an_escape_is_shown_escaped(self):
        self.assertEqual(usage_of_main(["https://example.org", "dist", "a" * 39 + "\n"]), (2, [COMMIT_LINE.format("a" * 39 + "\\n")]))
        self.assertEqual(usage_of_main(["https://example.org", "dist", "\x1b[31m" + "a" * 40]), (2, [COMMIT_LINE.format("\\x1b[31m" + "a" * 40)]))

    def test_a_long_commit_is_shown_by_its_first_60_characters(self):
        self.assertEqual(usage_of_main(["https://example.org", "dist", "g" * 100]), (2, [COMMIT_LINE.format("g" * 60 + "...")]))

    def test_an_http_base_on_another_host_is_refused(self):
        self.assertEqual(refused("http://example.org"), (2, [SCHEME]))

    def test_a_base_with_another_scheme_is_refused(self):
        self.assertEqual(refused("ftp://127.0.0.1:1/"), (2, [SCHEME]))

    def test_a_base_without_a_host_is_refused(self):
        self.assertEqual(refused("https://"), (2, [SCHEME]))
        self.assertEqual(refused("https://["), (2, [SCHEME]))

    def test_a_base_with_user_info_is_refused_without_echoing_it(self):
        self.assertEqual(refused("https://user:secret@example.org"), (2, [USER_INFO]))

    def test_a_base_with_an_invalid_port_is_refused(self):
        self.assertEqual(refused("https://example.org:99999999"), (2, [SCHEME]))

    def test_a_base_with_the_port_zero_is_refused(self):
        self.assertEqual(refused("https://example.org:0"), (2, [PORT_ZERO]))

    def test_a_base_with_a_trailing_dot_host_is_accepted(self):
        self.assertIsNone(check_deployed.base_problem("https://example.org./"))

    def test_an_idna_host_is_accepted(self):
        self.assertIsNone(check_deployed.base_problem("https://xn--bcher-kva.example/"))

    def test_an_ipv6_base_is_accepted(self):
        self.assertIsNone(check_deployed.base_problem("https://[::1]/"))

    def test_a_newline_in_the_host_is_the_host_that_is_requested(self):
        url = "https://good.example\n.evil/"
        self.assertIsNone(check_deployed.base_problem(url))
        self.assertEqual(urlsplit(url).hostname, "good.example.evil")

    def test_a_fragment_cannot_hide_the_host(self):
        url = "https://evil#@good.example/"
        self.assertIsNone(check_deployed.base_problem(url))
        self.assertEqual(urlsplit(url).hostname, "evil")

    def test_a_cross_host_redirect_ends_after_one_attempt_and_names_the_host(self):
        hits = []
        url = serve_redirect(self, "http://localhost:{port}/landed", hits)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = check_deployed.wait(url, BUILT, attempts=2, pause=0)
        self.assertFalse(result)
        self.assertEqual(hits, ["/"])
        lines = output.getvalue().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertIn("localhost:", lines[0])
        self.assertNotIn("/landed", lines[0])

    def test_a_redirect_to_another_port_is_refused_and_names_the_host_and_port(self):
        hits = []
        url = serve_redirect(self, "http://127.0.0.1:1/landed", hits)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = check_deployed.wait(url, BUILT, attempts=2, pause=0)
        self.assertFalse(result)
        self.assertEqual(hits, ["/"])
        self.assertEqual(output.getvalue().splitlines(), ["redirect to another host refused: 127.0.0.1:1"])

    def test_a_redirect_to_the_same_host_in_another_case_is_followed(self):
        class Body:
            def close(self):
                pass

        request = Request("https://EXAMPLE.org/")
        handler = check_deployed.SameHostRedirects()
        self.assertIsNotNone(handler.redirect_request(request, Body(), 302, "Found", {}, "https://example.org/landed"))

    def test_a_redirect_within_the_host_is_followed(self):
        self.assertTrue(wait(serve_redirect(self, "/landed", [])))

    def test_a_trickling_server_is_abandoned_at_the_deadline(self):
        # The stand-in would keep the body going for 40 seconds.
        url = serve_trickle(self, b"x" * 200, interval=0.2)
        output = io.StringIO()
        started = time.monotonic()
        with contextlib.redirect_stdout(output):
            result = check_deployed.wait(url, BUILT, attempts=12, pause=0, deadline=1)
        elapsed = time.monotonic() - started
        self.assertFalse(result)
        self.assertLess(elapsed, 10)
        self.assertIn("deadline", output.getvalue().splitlines()[-1])

    def test_a_body_over_the_cap_is_refused(self):
        url = serve(self, 200, HOME + "x" * 200)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = check_deployed.wait(url, BUILT, attempts=1, pause=0, cap=100)
        self.assertFalse(result)
        self.assertEqual(output.getvalue().splitlines()[-1], "attempt 1: the answer is over 100 bytes")

    def test_zero_arguments_is_a_usage_error(self):
        self.assertEqual(usage([]), (2, [check_deployed.USAGE]))

    def test_four_arguments_is_a_usage_error(self):
        self.assertEqual(usage(["https://example.org", "dist", COMMIT, "extra"]), (2, [check_deployed.USAGE]))


def usage_of_main(arguments):
    """The exit status and printed stdout lines of main."""
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        status = check_deployed.main(arguments)
    return status, output.getvalue().splitlines()


if __name__ == "__main__":
    unittest.main()
