"""Jalankan StokKu di komputer lokal dan periksa respons HTTP."""

import json
import webbrowser
from http.client import HTTPConnection, HTTPException
from threading import Thread

from werkzeug.serving import make_server


def check_server(host, port):
    """Pastikan alamat lokal merespons dengan indeks StokKu."""
    connection = HTTPConnection(host, port, timeout=3)
    try:
        connection.request("GET", "/")
        result = connection.getresponse()
        return result.status == 200 and json.load(result).get("aplikasi") == "StokKu"
    except (OSError, HTTPException, ValueError, AttributeError) as error:
        print(f"Pemeriksaan port {port} gagal: {error}", flush=True)
        return False
    finally:
        connection.close()


def serve(app, open_browser=False):
    """Coba port utama, lalu port bebas jika alamat utama tidak merespons."""
    host = "127.0.0.1"
    for port in (8765, 0):
        try:
            server = make_server(host, port, app, threaded=True)
        except (OSError, SystemExit):
            continue
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            if not check_server(host, server.server_port):
                continue
            url = f"http://{host}:{server.server_port}/"
            print(f"StokKu siap di {url}  |  Tekan Ctrl+C untuk berhenti.", flush=True)
            if open_browser:
                webbrowser.open(url)
            while worker.is_alive():
                worker.join(0.5)
            return
        except KeyboardInterrupt:
            return
        finally:
            server.shutdown()
            server.server_close()
    raise SystemExit("Koneksi lokal gagal. Periksa pesan di atas dan coba lagi.")
