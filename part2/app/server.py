"""HTTP API for the lab queue."""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from app.queue import join, take


def serve(host: str, port: int, data_dir: str) -> None:
    """Run the HTTP queue server."""

    data_path = Path(data_dir)
    data_path.mkdir(parents=True, exist_ok=True)

    queue_path = data_path / "queue.txt"

    class QueueHandler(BaseHTTPRequestHandler):

        def send_text(self, status: int, body: str) -> None:
            payload = body.encode("utf-8")

            self.send_response(status)
            self.send_header(
                "Content-Type",
                "text/plain; charset=utf-8"
            )
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()

            self.wfile.write(payload)

        def do_GET(self) -> None:
            if self.path == "/health":
                self.send_text(200, "ok")
            else:
                self.send_text(404, "not found")

        def do_POST(self) -> None:

            if self.path == "/join":
                try:
                    length = int(self.headers.get("Content-Length", "0"))

                    if length <= 0:
                        raise ValueError("Missing request body")

                    raw_body = self.rfile.read(length)
                    payload = json.loads(raw_body.decode("utf-8"))

                    if not isinstance(payload, dict):
                        raise TypeError("Invalid JSON object")

                    name = payload.get("name")

                    if not isinstance(name, str):
                        raise TypeError("Invalid name")

                    ticket = join(queue_path, name)

                except (ValueError, TypeError, UnicodeDecodeError):
                    self.send_text(400, "invalid name")
                    return

                self.send_text(200, str(ticket))
                return

            if self.path == "/next":
                try:
                    name = take(queue_path)

                except LookupError:
                    self.send_text(404, "empty")
                    return

                self.send_text(200, name)
                return

            self.send_text(404, "not found")


    class QueueHTTPServer(ThreadingHTTPServer):
        request_queue_size = 256

    server = QueueHTTPServer((host, port), QueueHandler)
    server.daemon_threads = True

    try:
        server.serve_forever()
    finally:
        server.server_close()


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    data_dir = os.environ.get("DATA_DIR", "/data")

    serve("0.0.0.0", port, data_dir)


if __name__ == "__main__":
    main()
