"""The reviewed cases of check_deployed.py: redirects, marker, bases, bounds, output.

The helpers and the constants are those of test_check_deployed.py.
"""

import contextlib
import io
import json
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock
from urllib.request import Request

import check_deployed
from test_check_deployed import BUILT, COMMIT, COMMIT_LINE, MARKER, OLD_COMMIT, refused, serve, serve_routes, usage_of_main

OTHER = b"<p>not this build</p>"
CROSS_HOST = "redirect to another host refused: {}"
UNREADABLE = "redirect to an address that cannot be read refused"


class Body:
    def close(self):
        pass


def start(test, handler):
    server = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    return f"http://127.0.0.1:{server.server_port}/"


def serve_by_request(test, respond, hits):
    """respond(path, count) gives (status, location, body) for the count-th request to path. Every raw
    request path (query included) is appended to hits."""
    counts = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            hits.append(self.path)
            path = self.path.split("?", 1)[0]
            counts[path] = counts.get(path, 0) + 1
            status, location, body = respond(path, counts[path])
            self.send_response(status)
            if location:
                self.send_header("Location", location)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *arguments):
            pass

    return start(test, Handler)


def serve_slow_marker(test, interval=0.2):
    """The home page at once; /build.json sends headers, then one byte every interval seconds."""
    stop = threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if not self.path.startswith("/build.json"):
                self.send_response(200)
                self.send_header("Content-Length", str(len(BUILT)))
                self.end_headers()
                self.wfile.write(BUILT)
                return
            self.send_response(200)
            self.end_headers()
            for byte in b"x" * 200:
                if stop.wait(interval):
                    return
                try:
                    self.wfile.write(bytes([byte]))
                except OSError:
                    return

        def log_message(self, *arguments):
            pass

    test.addCleanup(stop.set)
    return start(test, Handler)


def printed(call):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        result = call()
    return result, output.getvalue().splitlines()


class ReviewedCases(unittest.TestCase):
    # Case 1: the deploy is still rolling out; the second attempt is this build.
    def test_a_page_still_rolling_out_passes_on_the_second_attempt(self):
        hits = []
        url = serve_by_request(self, lambda path, count: (200, "", OTHER if count == 1 else BUILT), hits)
        self.assertTrue(check_deployed.wait(url, BUILT, attempts=2, pause=0))
        self.assertEqual(hits, ["/", "/"])

    # Case 2: the first marker names an older build; the second names this one.
    def test_a_stale_marker_passes_on_the_second_attempt(self):
        def respond(path, count):
            if path == "/build.json":
                return 200, "", json.dumps({"commit": OLD_COMMIT if count == 1 else COMMIT}).encode()
            return 200, "", BUILT

        url = serve_by_request(self, respond, [])
        self.assertTrue(check_deployed.wait(url, BUILT, COMMIT, attempts=2, pause=0))

    # Cases 3 and the CASE line on the marker redirect (defect 1): one attempt, one line, as the home page.
    def test_a_marker_redirect_to_another_host_ends_after_one_attempt(self):
        hits = []

        def respond(path, count):
            if path == "/build.json":
                return 302, "http://localhost/elsewhere", b""
            return 200, "", BUILT

        url = serve_by_request(self, respond, hits)
        result, lines = printed(lambda: check_deployed.wait(url, BUILT, COMMIT, attempts=12, pause=0))
        self.assertFalse(result)
        self.assertEqual(hits, ["/", "/build.json?c=" + COMMIT])
        self.assertEqual(lines, [CROSS_HOST.format("localhost")])

    # Case 4: the marker drips one byte every 0.2 s; the deadline ends the wait with its own line.
    def test_a_marker_that_trickles_is_cut_at_the_deadline(self):
        url = serve_slow_marker(self)
        started = time.monotonic()
        result, lines = printed(lambda: check_deployed.wait(url, BUILT, COMMIT, attempts=12, pause=0, deadline=1))
        self.assertFalse(result)
        self.assertLess(time.monotonic() - started, 10)
        self.assertIn("deadline", lines[-1])

    # Case 5: a commit of 40 hex and a newline is refused with the newline escaped.
    def test_a_commit_with_a_trailing_newline_is_refused_with_the_newline_escaped(self):
        self.assertEqual(usage_of_main(["https://example.org", "dist", COMMIT + "\n"]),
                         (2, [COMMIT_LINE.format(COMMIT + "\\n")]))

    # Case 6: every answer is a 503; exactly three requests, and the last line names attempt 3 and 503.
    # The code prints urllib's own wording for a 503 ("HTTP Error 503"), not the wording of the case.
    def test_a_server_that_answers_503_every_time_gets_exactly_three_requests(self):
        hits = []
        url = serve_by_request(self, lambda path, count: (503, "", b""), hits)
        result, lines = printed(lambda: check_deployed.wait(url, BUILT, attempts=3, pause=0))
        self.assertFalse(result)
        self.assertEqual(len(hits), 3)
        self.assertTrue(lines[-1].startswith("attempt 3:"))
        self.assertIn("503", lines[-1])

    # Case 7: a body of exactly the cap is read; one byte more is over it.
    def test_a_body_of_exactly_the_cap_is_read_and_one_byte_more_is_over_it(self):
        url = serve(self, 200, "x" * 100)
        result, lines = printed(lambda: check_deployed.wait(url, BUILT, attempts=1, pause=0, cap=100))
        self.assertFalse(result)
        self.assertIn("not this build", lines[-1])
        url = serve(self, 200, "x" * 101)
        result, lines = printed(lambda: check_deployed.wait(url, BUILT, attempts=1, pause=0, cap=100))
        self.assertIn("over 100 bytes", lines[-1])

    # Defect 2: a Location that cannot be parsed is one refused line, not a traceback.
    def test_an_unreadable_location_is_one_refused_line(self):
        for location in ("http://[::1/x", "https://example.org:abc/"):
            with self.subTest(location=location):
                hits = []
                url = serve_by_request(self, lambda path, count, location=location: (302, location, b"") if path == "/" else (200, "", BUILT), hits)
                result, lines = printed(lambda: check_deployed.wait(url, BUILT, attempts=2, pause=0))
                self.assertFalse(result)
                self.assertEqual(hits, ["/"])
                self.assertEqual(lines, [UNREADABLE])

    # Defect 3: the same host with its default port or a trailing dot is the same host.
    def test_a_redirect_to_the_same_host_with_its_default_port_is_followed(self):
        handler = check_deployed.SameHostRedirects()
        self.assertIsNotNone(handler.redirect_request(Request("https://example.org/"), Body(), 302, "Found", {}, "https://example.org:443/landed"))

    def test_a_redirect_to_the_same_host_with_a_trailing_dot_is_followed(self):
        handler = check_deployed.SameHostRedirects()
        self.assertIsNotNone(handler.redirect_request(Request("https://example.org/"), Body(), 302, "Found", {}, "https://example.org./landed"))
        self.assertIsNotNone(handler.redirect_request(Request("https://example.org/"), Body(), 302, "Found", {}, "https://EXAMPLE.org.:443/landed"))

    def test_a_redirect_to_the_same_host_on_the_default_http_port_is_followed(self):
        handler = check_deployed.SameHostRedirects()
        self.assertIsNotNone(handler.redirect_request(Request("http://127.0.0.1/"), Body(), 302, "Found", {}, "http://127.0.0.1:80/landed"))

    # A different port, scheme or host stays refused.
    def test_a_redirect_to_another_port_or_scheme_stays_refused(self):
        handler = check_deployed.SameHostRedirects()
        for origin, location in (("https://example.org/", "https://example.org:8443/"),
                                 ("https://127.0.0.1:8443/", "http://127.0.0.1:8443/landed"),
                                 ("http://127.0.0.1:8000/", "http://127.0.0.1:80/")):
            with self.subTest(location=location):
                with self.assertRaises(check_deployed.CrossHost):
                    handler.redirect_request(Request(origin), Body(), 302, "Found", {}, location)

    # Cases 9 and 10 of the bases and the redirects: user information is named by its host only.
    def test_a_redirect_with_user_information_names_only_the_host(self):
        handler = check_deployed.SameHostRedirects()
        with self.assertRaises(check_deployed.CrossHost) as caught:
            handler.redirect_request(Request("https://example.org/"), Body(), 302, "Found", {}, "https://user:secret@other.example/landed")
        self.assertEqual(caught.exception.host, "other.example")
        self.assertNotIn("secret", str(caught.exception))

    # Case 11: a 404 on every request, attempts=12, gets exactly twelve requests.
    def test_a_404_on_every_request_gets_exactly_twelve_requests(self):
        hits = []
        url = serve_by_request(self, lambda path, count: (404, "", b""), hits)
        self.assertFalse(check_deployed.wait(url, BUILT, attempts=12, pause=0))
        self.assertEqual(len(hits), 12)

    # Case 12: the pause is capped by the deadline.
    def test_the_pause_is_capped_by_the_deadline(self):
        url = serve_by_request(self, lambda path, count: (404, "", b""), [])
        started = time.monotonic()
        self.assertFalse(check_deployed.wait(url, BUILT, attempts=12, pause=30, deadline=1))
        self.assertLess(time.monotonic() - started, 10)

    # Case 13: no pause follows the last attempt.
    def test_no_pause_follows_the_last_attempt(self):
        url = serve_by_request(self, lambda path, count: (404, "", b""), [])
        started = time.monotonic()
        self.assertFalse(check_deployed.wait(url, BUILT, attempts=1, pause=30))
        self.assertLess(time.monotonic() - started, 10)

    # Case 14: a body of exactly the cap is accepted, and the bound is strictly greater than the cap.
    def test_a_built_page_of_exactly_the_cap_is_accepted(self):
        url = serve(self, 200, BUILT.decode())
        self.assertTrue(check_deployed.wait(url, BUILT, attempts=1, pause=0, cap=len(BUILT)))

    # Case 15: a body of 113 bytes read in pieces of 8 is assembled whole.
    def test_a_body_read_in_small_pieces_is_assembled_whole(self):
        payload = b"y" * 113
        url = serve(self, 200, payload.decode())
        self.assertTrue(check_deployed.wait(url, payload, attempts=1, pause=0, chunk=8))

    # Case 16: an over-cap answer is one failed attempt; the next attempt can pass.
    def test_an_over_cap_answer_is_one_failed_attempt(self):
        url = serve_by_request(self, lambda path, count: (200, "", b"x" * 200 if count == 1 else BUILT), [])
        result, lines = printed(lambda: check_deployed.wait(url, BUILT, attempts=2, pause=0, cap=100))
        self.assertTrue(result)
        self.assertEqual(lines[0], "attempt 1: the answer is over 100 bytes")

    # Case 17: a marker that names a control character shows it escaped, and no raw escape reaches the log.
    def test_a_control_character_in_the_marker_is_shown_escaped(self):
        marker = json.dumps({"commit": "\x1b[31m" + "c" * 40}).encode()
        url = serve_routes(self, {"/": (200, "", BUILT), "/build.json": (200, "", marker)})
        result, lines = printed(lambda: check_deployed.wait(url, BUILT, COMMIT, attempts=1, pause=0))
        self.assertFalse(result)
        self.assertIn("\\x1b[31m", lines[0])
        self.assertNotIn("\x1b", "\n".join(lines))

    # Case 18: a refused commit of exactly 60 characters is shown whole, with no "...".
    def test_a_commit_of_exactly_sixty_characters_is_shown_whole(self):
        self.assertEqual(usage_of_main(["https://example.org", "dist", "g" * 60]), (2, [COMMIT_LINE.format("g" * 60)]))

    # Case 19: a wait that returns False makes main exit with 1, not with the refusal status 2.
    def test_main_exits_with_one_when_the_wait_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "index.html").write_bytes(BUILT)
            Path(directory, "build.json").write_bytes(MARKER)
            with mock.patch.object(check_deployed, "wait", return_value=False):
                self.assertEqual(usage_of_main(["https://example.org", directory, COMMIT])[0], 1)

    # Case 20: the marker request is recorded with the commit in its query.
    def test_the_marker_request_carries_the_commit_in_its_query(self):
        hits = []
        url = serve_by_request(self, lambda path, count: (200, "", MARKER if path == "/build.json" else BUILT), hits)
        self.assertTrue(check_deployed.wait(url, BUILT, COMMIT, attempts=1, pause=0))
        self.assertEqual(hits, ["/", "/build.json?c=" + COMMIT])

    # Cases 21 and 22: a base with no port on the test host, and another local host, are refused.
    def test_the_test_host_needs_its_port_and_other_local_hosts_are_refused(self):
        for base in ("http://127.0.0.1/", "http://localhost:8000/", "http://127.0.0.2:8000/"):
            with self.subTest(base=base):
                self.assertEqual(refused(base)[0], 2)

    # Case 23: an answer that is not an object with a commit is refused without a request (see the
    # module that names the marker shapes); the marker of an unknown shape is not this build.
    def test_a_home_page_with_a_marker_that_names_no_commit_is_not_this_build(self):
        url = serve_routes(self, {"/": (200, "", BUILT), "/build.json": (200, "", b"[]")})
        result, lines = printed(lambda: check_deployed.wait(url, BUILT, COMMIT, attempts=1, pause=0))
        self.assertFalse(result)
        self.assertIn("no commit", lines[0])


if __name__ == "__main__":
    unittest.main()
