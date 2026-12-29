"""A small email server and inbox for testing. Nothing leaves this computer.

Emails go to port 1025. The inbox is at http://127.0.0.1:8095.
An address that starts with "reject" is refused, to test what happens when an email fails.
"""
import email
import email.policy
import html
import socketserver
import sys
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAILS: list[dict] = []
PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Test inbox</title><meta name="viewport" content="width=device-width">
<style>body{font:17px/1.6 "IBM Plex Sans Arabic","Segoe UI",Tahoma,sans-serif;color:#16202b;margin:0;background:#e9edf1}h1{font-size:19px;padding:14px 28px;background:#fff;margin:0;border-bottom:1px solid #d5dce3}
main{max-width:980px;margin:20px auto;padding:0 20px}article{background:#fff;border-radius:8px;padding:18px 24px;margin-bottom:12px}header{display:flex;gap:16px;color:#5c6b7a;font-size:15px}header time{margin-left:auto}
h2{font-size:20px;margin:4px 0 6px}p{margin:2px 0}table{border-collapse:collapse;width:100%;margin-top:8px}td,th{border-bottom:1px solid #d5dce3;padding:6px 8px;text-align:start}</style><h1>Test inbox</h1><main>"""


class Smtp(socketserver.StreamRequestHandler):
    def say(self, text: str) -> None:
        self.wfile.write(text.encode() + b"\r\n")

    def handle(self) -> None:
        self.say("220 test inbox")
        to: list[str] = []
        while line := self.rfile.readline():
            word = line.decode(errors="replace").strip()
            command = word[:4].upper()
            if command == "QUIT":
                return self.say("221 bye")
            if command == "RCPT":
                address = word.split("<")[-1].split(">")[0]
                if address.startswith("reject"):
                    self.say("550 no such mailbox")
                    continue
                to.append(address)
            elif command == "RSET":
                to = []
            elif command == "DATA":
                self.say("354 go on")
                data = b""
                while (part := self.rfile.readline()) not in (b".\r\n", b""):
                    data += part[1:] if part.startswith(b"..") else part
                mail = email.message_from_bytes(data, policy=email.policy.default)
                MAILS.append({"to": ", ".join(to), "subject": str(mail["subject"]), "body": mail.get_body(("html", "plain")).get_content(), "time": datetime.now()})
                to = []
            self.say("250 ok")


class Inbox(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        # The body is trusted here because only your own workflow writes to this test inbox.
        shown = "".join(f'<article><header><span>To: {html.escape(m["to"])}</span><time>{m["time"]:%H:%M}</time></header>'
                        f'<h2 dir="auto">{html.escape(m["subject"])}</h2>{m["body"]}</article>' for m in reversed(MAILS))
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write((PAGE + (shown or "<p>No emails yet.</p>") + "</main></html>").encode())

    def log_message(self, *args) -> None:
        pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = daemon_threads = True


if __name__ == "__main__":
    host = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
    threading.Thread(target=Server((host, 1025), Smtp).serve_forever, daemon=True).start()
    print(f"Emails: {host}:1025   Inbox: http://127.0.0.1:8095")
    ThreadingHTTPServer(("127.0.0.1", 8095), Inbox).serve_forever()
