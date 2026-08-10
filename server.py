"""Compatible V2.3 startup entry point.

All HTTP, persistence, provider, and business logic lives under backend/.
The launch command remains: python server.py
"""

import threading
import webbrowser
from http.server import ThreadingHTTPServer

from backend.app import create_backend
from backend.config import HOST, PORT
from backend.handler import create_handler


backend_app = create_backend()
Handler = create_handler(backend_app)


def main():
    backend_app.database.read()
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError:
        webbrowser.open(f"http://{HOST}:{PORT}")
        return
    print(f"苏迪 AI 生图助手 V2.3 已启动：http://{HOST}:{PORT}")
    threading.Timer(0.7, lambda: webbrowser.open(f"http://{HOST}:{PORT}")).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
