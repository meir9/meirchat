#!/usr/bin/env python3
"""Local launcher for Windows, other desktops and a-Shell on iPhone."""
import http.client
import json
import os
import socket
import sys

try:
    import certifi
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
except ImportError:
    pass


def _port_in_use(host, port):
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def _is_meirchat(host, port):
    conn = http.client.HTTPConnection(host, port, timeout=2)
    try:
        conn.request("GET", "/__local_health")
        response = conn.getresponse()
        if response.status != 200:
            return False
        result = json.loads(response.read(2048))
        return isinstance(result, dict) and result.get("service") == "meirchat"
    except (ValueError, OSError, http.client.HTTPException):
        return False
    finally:
        conn.close()


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", "8090"))
    host = os.environ.get("MEIRCHAT_HOST", "").strip() or "127.0.0.1"
    os.environ["MEIRCHAT_HOST"] = host
    address = "127.0.0.1" if host == "0.0.0.0" else host
    url = f"http://{address}:{port}/tr"
    studio_url = f"http://{address}:{port}/studio"

    def ready():
        print(f"Meirchat hazır. Klasik: {url}  |  Stüdyo: {studio_url}", flush=True)
        if os.name == "nt" and address in ("localhost", "127.0.0.1"):
            try:
                import webbrowser
                webbrowser.open(url)
            except (ImportError, OSError):
                pass

    if _port_in_use(address, port):
        if _is_meirchat(address, port):
            print("Meirchat zaten çalışıyor.", flush=True)
            ready()
            return
        raise SystemExit(f"{port} numaralı bağlantı noktası başka bir uygulamada açık. "
                         "Farklı bir numara seçin (ör. python start.py 8091).")

    print("Meirchat başlıyor. Durdurmak için Ctrl + C tuşlarına basın.", flush=True)
    import server
    sys.argv = [sys.argv[0], str(port)]
    server.main(on_ready=ready)


if __name__ == "__main__":
    main()
