"""A local stand-in for api.resend.com. It answers with the documented statuses and messages, and keeps what it accepted.

    venv/bin/python -m backend.tests.fake_resend 8025 owner@example.com      for trying the screens by hand
"""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = "re_test_key"


class FakeResend:
    def __init__(self, owner: str, port: int = 0):
        self.owner, self.verified, self.next_error, self.accepted = owner, set(), None, []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_): pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                status, answer = fake.answer(self.path, self.headers, body)
                data = json.dumps(answer).encode() if isinstance(answer, dict) else answer.encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def answer(self, path, headers, body):
        def error(status, name, message):
            return status, {"statusCode": status, "name": name, "message": message}
        if headers.get("User-Agent", "Python-urllib").startswith("Python-urllib"):
            return 403, "error code: 1010\n"
        if path != "/emails":
            return error(404, "not_found", "The requested endpoint does not exist.")
        if headers.get("Authorization") != f"Bearer {KEY}":
            return error(401, "validation_error", "API key is invalid")
        if self.next_error:
            return error(*self.next_error)
        domain = body["from"].rstrip(">").rsplit("@", 1)[1]
        if domain == "resend.dev":
            if body["to"] != [self.owner]:
                return error(403, "validation_error", f"You can only send testing emails to your own email address ({self.owner}). To send emails to other "
                             "recipients, please verify a domain at resend.com/domains, and change the `from` address to an email using this domain.")
        elif domain not in self.verified:
            return error(403, "validation_error", f"The {domain} domain is not verified. Please, add and verify your domain on https://resend.com/domains")
        self.accepted.append(body)
        return 200, {"id": f"00000000-0000-4000-8000-{len(self.accepted):012d}"}


if __name__ == "__main__":
    fake = FakeResend(sys.argv[2], int(sys.argv[1]))
    print("listening on", fake.url, flush=True)
    seen = 0
    while True:
        threading.Event().wait(0.5)
        for mail in fake.accepted[seen:]:
            print(mail["to"], mail["subject"], flush=True)
        seen = len(fake.accepted)
