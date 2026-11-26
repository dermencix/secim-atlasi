"""Geliştirme sunucusu: statik dosyalar + HTTP Range (PMTiles için gerekli).

Python'un http.server modülü Range isteklerini desteklemez; PMTiles istemcisi arşivin yalnızca
gerekli bayt aralıklarını ister. Yalnızca yerel geliştirme içindir.

Kullanım: python scripts/serve.py [port] [kök_dizin]
"""
import os
import re
import urllib.parse
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

RANGE = re.compile(r"bytes=(\d*)-(\d*)$")
NATIONAL_PREFIX = "/data/national/"
NATIONAL_DIR = os.environ.get("SECIM_DATA", os.path.expanduser(r"~\secim-data"))


class RangeHandler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".pmtiles": "application/octet-stream",
                      ".js": "text/javascript", ".json": "application/json"}

    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def translate_path(self, path):
        # /data/national/… → OneDrive dışındaki büyük veri klasörü (turkiye.pmtiles, sonuc/il52.json …)
        p = urllib.parse.unquote(path.split("?", 1)[0].split("#", 1)[0])
        if p.startswith(NATIONAL_PREFIX):
            parts = [x for x in p[len(NATIONAL_PREFIX):].split("/") if x not in ("", ".", "..")]
            return os.path.join(NATIONAL_DIR, *parts)
        return super().translate_path(path)

    def send_gzip(self, path):
        """İstemci gzip kabul ediyorsa ve hazır .gz kopya varsa onu Content-Encoding: gzip ile gönder."""
        gz = path + ".gz"
        if "gzip" not in self.headers.get("Accept-Encoding", "") or not os.path.isfile(gz):
            return None
        f = open(gz, "rb")
        self.send_response(200)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(os.path.getsize(gz)))
        self.end_headers()
        return f

    def send_head(self):
        m = RANGE.match(self.headers.get("Range", "").strip())
        path = self.translate_path(self.path)
        if not m and path.endswith(".json") and os.path.isfile(path):
            f = self.send_gzip(path)
            if f:
                return f
        if not m or not os.path.isfile(path):
            return super().send_head()
        size = os.path.getsize(path)
        start, end = m.group(1), m.group(2)
        if start == "":  # son N bayt
            start, end = max(0, size - int(end)), size - 1
        else:
            start, end = int(start), min(int(end) if end else size - 1, size - 1)
        if start >= size or start > end:
            self.send_error(416, "Range Not Satisfiable")
            return None
        f = open(path, "rb")
        f.seek(start)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        self._remaining = end - start + 1
        return f

    def copyfile(self, source, outputfile):
        remaining = getattr(self, "_remaining", None)
        if remaining is None:
            return super().copyfile(source, outputfile)
        while remaining > 0:
            chunk = source.read(min(65536, remaining))
            if not chunk:
                break
            outputfile.write(chunk)
            remaining -= len(chunk)
        self._remaining = None


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    root = sys.argv[2] if len(sys.argv) > 2 else "web"
    print(f"http://127.0.0.1:{port}  (kök: {root})", flush=True)
    # Grafik bütün yılların özetini aynı anda ister: varsayılan bekleme kuyruğu (5) dolunca bağlantılar reddediliyordu
    # (uzun test çalıştırmalarında ERR_CONNECTION_REFUSED / ERR_NO_BUFFER_SPACE). Kuyruk büyük, bağlantılar yeniden kullanılır.
    ThreadingHTTPServer.request_queue_size = 256
    ThreadingHTTPServer.daemon_threads = True
    RangeHandler.protocol_version = "HTTP/1.1"
    ThreadingHTTPServer(("127.0.0.1", port), partial(RangeHandler, directory=root)).serve_forever()
