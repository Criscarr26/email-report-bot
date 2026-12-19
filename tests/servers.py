"""Tiny IMAP and SMTP servers on 127.0.0.1. They let the tests use the real protocols without accounts."""
import re
import socketserver
import threading
from contextlib import contextmanager

USER, PASSWORD = "reader@example.com", "local-test-only"


class ImapHandler(socketserver.StreamRequestHandler):
    def handle(self):
        self.wfile.write(b"* OK ready\r\n")
        for line in self.rfile:
            tag, _, command = line.decode().strip().partition(" ")
            self.server.commands.append(command)
            name = command.split(" ")[0].upper()
            answer = "OK done"
            if name == "CAPABILITY":
                self.wfile.write(b"* CAPABILITY IMAP4REV1\r\n")
            elif name == "LOGIN":
                if command != f'LOGIN {USER} "{PASSWORD}"':
                    answer = "NO invalid credentials"
            elif name in ("SELECT", "EXAMINE"):
                self.wfile.write(f"* {len(self.server.messages)} EXISTS\r\n".encode())
            elif name == "SEARCH":
                wanted = re.search(r'FROM "([^"]+)"', command)
                found = [str(i) for i, raw in enumerate(self.server.messages, 1)
                         if not wanted or wanted[1].encode() in raw.split(b"\r\n\r\n")[0]]
                self.wfile.write(("* SEARCH " + " ".join(found)).strip().encode() + b"\r\n")
            elif name == "FETCH":
                number = int(command.split(" ")[1])
                raw = self.server.messages[number - 1]
                self.wfile.write(f"* {number} FETCH (BODY[] {{{len(raw)}}}\r\n".encode() + raw + b")\r\n")
            self.wfile.write(f"{tag} {answer}\r\n".encode())
            if name == "LOGOUT":
                return


class SmtpHandler(socketserver.StreamRequestHandler):
    def say(self, text):
        self.wfile.write(text.encode() + b"\r\n")

    def handle(self):
        self.say("220 ready")
        while line := self.rfile.readline():
            name = line.split(b" ")[0].strip().upper()
            if name == b"DATA":
                self.say("354 go ahead")
                data = b""
                while (part := self.rfile.readline()) != b".\r\n":
                    data += part[1:] if part.startswith(b"..") else part
                self.server.messages.append(data)
                self.say("250 stored")
            elif name == b"RCPT" and self.server.reject:
                self.say("550 no such user")
            elif name == b"QUIT":
                self.say("221 bye")
                return
            else:
                self.say("250 ok")


@contextmanager
def serve(handler, messages=(), reject=False):
    with socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler) as server:
        server.daemon_threads = True
        server.messages, server.commands, server.reject = list(messages), [], reject
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield server
        server.shutdown()
