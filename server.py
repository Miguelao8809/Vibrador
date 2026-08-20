import os
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

rooms = {}
lock = threading.Lock()
next_id = 1


class Handler(BaseHTTPRequestHandler):

    def send_json(self, data, status=200):
        response = json.dumps(data).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

        self.wfile.write(response)

    def do_GET(self):
        parsed = urlparse(self.path)

        # Teste do servidor
        if parsed.path == "/":
            self.send_json({
                "ok": True,
                "service": "Vibra Amigo V1"
            })
            return

        # Receber eventos
        if parsed.path == "/poll":
            params = parse_qs(parsed.query)

            room = params.get("room", [""])[0].upper()

            try:
                after = int(params.get("after", ["0"])[0])
            except ValueError:
                after = 0

            with lock:
                event = rooms.get(room)

                if event and event["id"] > after:
                    result = event
                else:
                    result = None

            self.send_json({
                "ok": True,
                "event": result
            })

            return

        self.send_json({
            "ok": False,
            "error": "not_found"
        }, 404)

    def do_POST(self):
        global next_id

        if self.path != "/send":
            self.send_json({
                "ok": False,
                "error": "not_found"
            }, 404)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            data = json.loads(body.decode("utf-8"))
        except Exception:
            self.send_json({
                "ok": False,
                "error": "invalid_json"
            }, 400)
            return

        room = str(data.get("room", "")).strip().upper()
        sender = str(data.get("sender", ""))
        event_type = str(data.get("type", ""))

        if not room or not sender or event_type != "vibrate":
            self.send_json({
                "ok": False,
                "error": "invalid_data"
            }, 400)
            return

        with lock:
            event = {
                "id": next_id,
                "sender": sender,
                "type": "vibrate"
            }

            next_id += 1
            rooms[room] = event

        self.send_json({
            "ok": True,
            "id": event["id"]
        })


    def log_message(self, format, *args):
        print(format % args)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))

    print(f"Vibra Amigo rodando na porta {port}")

    server = ThreadingHTTPServer(
        ("0.0.0.0", port),
        Handler
    )

    server.serve_forever()
