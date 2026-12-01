#!/usr/bin/env python3
"""Recolector local de la sonda M1; no requiere dependencias externas."""
from __future__ import annotations

import argparse
import hmac
import ipaddress
import json
import math
import secrets
import socket
import struct
import sys
import tempfile
import threading
import zlib
from datetime import datetime, timezone
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROBE_ROOT = PROJECT_ROOT / "probe"
EVIDENCE_PATH = PROJECT_ROOT / "evidencias" / "m1-sonda.json"
MAX_QUERY_LENGTH = 32_768
MAX_PIXELS = 4_000_000
PRIVATE_IPV4_NETWORKS = tuple(
    ipaddress.ip_network(network)
    for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)
ACK_PNG = None

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from Plan import decidir_ruta  # noqa: E402


def _chunk(name: bytes, data: bytes) -> bytes:
    body = name + data
    return struct.pack("!I", len(data)) + body + struct.pack("!I", zlib.crc32(body) & 0xFFFFFFFF)


def grayscale_png(width: int, height: int) -> bytes:
    if (isinstance(width, bool) or isinstance(height, bool)
            or not isinstance(width, int) or not isinstance(height, int)
            or width < 1 or height < 1 or width * height > MAX_PIXELS):
        raise ValueError("dimensiones PNG fuera de los límites permitidos")
    header = struct.pack("!IIBBBBB", width, height, 8, 0, 0, 0, 0)
    scanline = b"\x00" + b"\x80" * width
    pixels = zlib.compress(scanline * height, level=1)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header)
            + _chunk(b"IDAT", pixels) + _chunk(b"IEND", b""))


ACK_PNG = grayscale_png(1, 1)


def local_lan_ip() -> str:
    """Choose the IPv4 interface used for LAN routing without sending a packet."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route_probe:
            route_probe.connect(("192.0.2.1", 80))
            address = ipaddress.IPv4Address(route_probe.getsockname()[0])
    except OSError as error:
        raise RuntimeError("no se pudo determinar la interfaz LAN local") from error
    if not any(address in network for network in PRIVATE_IPV4_NETWORKS):
        raise RuntimeError("no se encontró una dirección IPv4 privada para la LAN")
    return str(address)


def _write_evidence(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, prefix=".m1-sonda-", delete=False
    ) as temporary:
        temporary.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        temporary_path = Path(temporary.name)
    temporary_path.replace(path)


def create_server(
    token: str,
    evidence_path: Path = EVIDENCE_PATH,
    host: str = "127.0.0.1",
    port: int = 0,
    probe_directory: Path = PROBE_ROOT,
) -> ThreadingHTTPServer:
    address = ipaddress.ip_address(host)
    is_local = isinstance(address, ipaddress.IPv4Address) and (
        address.is_loopback
        or any(address in network for network in PRIVATE_IPV4_NETWORKS)
    )
    if not is_local or address.is_unspecified:
        raise ValueError("el servidor solo puede enlazarse a una IPv4 local privada")
    if not isinstance(port, int) or isinstance(port, bool) or not 0 <= port <= 65535:
        raise ValueError("el puerto debe estar entre 0 y 65535")
    if not isinstance(token, str) or len(token) < 16:
        raise ValueError("el token debe tener al menos 16 caracteres")

    evidence_path = Path(evidence_path)
    probe_directory = Path(probe_directory)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format_string: str, *args) -> None:
            status = args[1] if len(args) > 1 else "?"
            print(f"{self.address_string()} - {self.command} "
                  f"{urlsplit(self.path).path} -> {status}")

        def _respond(
            self, status: int, body: bytes, content_type: str, headers=()
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for name, value in headers:
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def _query(self, query_string: str):
            try:
                return parse_qs(query_string, keep_blank_values=True, max_num_fields=8)
            except ValueError:
                return None

        def _has_token(self) -> bool:
            cookies = SimpleCookie()
            try:
                cookies.load(self.headers.get("Cookie", ""))
            except CookieError:
                return False
            supplied = cookies.get("m1_session")
            return bool(supplied and hmac.compare_digest(supplied.value, token))

        def _forbidden(self) -> None:
            print("Solicitud rechazada: falta una cookie de sesión válida")
            self._respond(403, b"sesion invalida", "text/plain; charset=utf-8")

        def _bad_request(self, message: str) -> None:
            print(f"Informe rechazado: {message}")
            self._respond(400, message.encode("utf-8"), "text/plain; charset=utf-8")

        def do_GET(self) -> None:
            if len(self.path) > MAX_QUERY_LENGTH:
                self._respond(414, b"URI demasiado larga", "text/plain; charset=utf-8")
                return
            parsed = urlsplit(self.path)
            query = self._query(parsed.query)
            if query is None:
                self._bad_request("parámetros inválidos")
                return

            if parsed.path == "/reporte":
                self._receive_report(query)
            elif parsed.path == "/pantalla.png":
                self._serve_image(query)
            else:
                self._serve_probe(parsed.path)

        def _serve_probe(self, path: str) -> None:
            files = {
                "/": ("kindle-readest-probe.html", "text/html; charset=utf-8"),
                "/kindle-readest-probe.html": ("kindle-readest-probe.html", "text/html; charset=utf-8"),
                "/feature-detection.js": ("feature-detection.js", "application/javascript; charset=utf-8"),
            }
            entry = files.get(path)
            if entry is None:
                self._respond(404, b"no encontrado", "text/plain; charset=utf-8")
                return
            try:
                body = (probe_directory / entry[0]).read_bytes()
            except OSError:
                self._respond(404, b"recurso de sonda no disponible", "text/plain; charset=utf-8")
                return
            headers = ()
            if entry[0] == "kindle-readest-probe.html":
                marker = b'<script src="feature-detection.js"></script>'
                bootstrap = (
                    b"<script>window.ReadestKindleCollectorEnabled = true;</script>"
                    + marker
                )
                body = body.replace(marker, bootstrap, 1)
                headers = (
                    ("Set-Cookie", f"m1_session={token}; Path=/; HttpOnly; SameSite=Strict"),
                )
            self._respond(200, body, entry[1], headers)

        def _serve_image(self, query: dict) -> None:
            if not self._has_token():
                self._forbidden()
                return
            try:
                width = int(query.get("ancho", [""])[0])
                height = int(query.get("alto", [""])[0])
                body = grayscale_png(width, height)
            except (TypeError, ValueError):
                self._bad_request("dimensiones de pantalla inválidas")
                return
            self._respond(200, body, "image/png")

        def _receive_report(self, query: dict) -> None:
            if not self._has_token():
                self._forbidden()
                return
            payloads = query.get("payload", [])
            if len(payloads) != 1 or len(payloads[0]) > 16_384:
                self._bad_request("informe ausente o demasiado largo")
                return
            try:
                payload = json.loads(payloads[0])
            except (TypeError, ValueError):
                self._bad_request("el informe no es JSON válido")
                return
            if not isinstance(payload, dict):
                self._bad_request("el informe debe ser un objeto JSON")
                return

            report = {
                "hito": "M1",
                "origen": "recolector",
                "red": "lan",
                "recibido_utc": datetime.now(timezone.utc).isoformat(
                    timespec="seconds"
                ).replace("+00:00", "Z"),
                "user_agent": self.headers.get("User-Agent", ""),
                "caracteristicas": payload.get("caracteristicas"),
                "pantalla": payload.get("pantalla"),
            }
            duration = payload.get("rendimiento_img_ms")
            if (isinstance(duration, (int, float)) and not isinstance(duration, bool)
                    and math.isfinite(duration) and duration >= 0):
                report["rendimiento_img_ms"] = duration
            else:
                report["rendimiento_img_ms"] = None

            if "kindle" not in report["user_agent"].lower():
                if payload.get("confirmacion_usuario") is True:
                    report["confirmacion_usuario"] = True
            errors = decidir_ruta.validar_sonda(report)
            if errors:
                self._bad_request("; ".join(errors))
                return
            try:
                _write_evidence(evidence_path, report)
            except OSError as error:
                self._respond(500, str(error).encode("utf-8"), "text/plain; charset=utf-8")
                return
            self._respond(200, ACK_PNG, "image/png")

    return ThreadingHTTPServer((str(address), port), Handler)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Sirve y recoge la sonda M1 en la LAN.")
    parser.add_argument("--port", type=int, default=8000, help="puerto local (por defecto 8000)")
    args = parser.parse_args(argv)
    try:
        host = local_lan_ip()
        token = secrets.token_urlsafe(24)
        server = create_server(token, EVIDENCE_PATH, host, args.port)
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))
    print(f"Abre esta URL corta en el Kindle: http://{host}:{server.server_port}/")
    print("Para detener el recolector, pulsa Ctrl-C.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nRecolector detenido.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
