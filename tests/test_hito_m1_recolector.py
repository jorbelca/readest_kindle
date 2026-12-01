import http.client
import json
import struct
import tempfile
import threading
import unittest
import zlib
from pathlib import Path
from urllib.parse import quote

from Plan import decidir_ruta
from tools.recolector import create_server


CARACTERISTICAS = {
    name: False for name in decidir_ruta.CARACTERISTICAS
}
PANTALLA = {"ancho": 1072, "alto": 1448, "dpr": 1, "dpr_estimado": True}
PAYLOAD = {
    "caracteristicas": CARACTERISTICAS,
    "pantalla": PANTALLA,
    "rendimiento_img_ms": 850,
    "confirmacion_usuario": False,
    "user_agent": "valor proporcionado por la página, no fiable",
}


class RecolectorM1Test(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.evidence = self.root / "evidencias" / "m1-sonda.json"
        self.token = "token-de-prueba-suficientemente-largo"
        self.server = create_server(
            self.token,
            evidence_path=self.evidence,
            host="127.0.0.1",
            probe_directory=Path(__file__).resolve().parents[1] / "probe",
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self._close_server)

    def _close_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def _request(self, path, user_agent="Mozilla/5.0 Kindle/3.0+", cookie=None):
        connection = http.client.HTTPConnection(
            self.server.server_address[0], self.server.server_port, timeout=3
        )
        self.addCleanup(connection.close)
        headers = {"User-Agent": user_agent}
        if cookie:
            headers["Cookie"] = cookie
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        return (
            response.status,
            response.getheader("Content-Type"),
            response.read(),
            response.getheader("Set-Cookie"),
        )

    def test_short_probe_url_sets_http_only_cookie_without_exposing_token(self):
        status, content_type, body, set_cookie = self._request("/")

        self.assertEqual(status, 200)
        self.assertEqual(content_type, "text/html; charset=utf-8")
        self.assertIn(b"ReadestKindleCollectorEnabled = true", body)
        self.assertNotIn(self.token.encode(), body)
        self.assertIn(f"m1_session={self.token}", set_cookie)
        self.assertIn("HttpOnly", set_cookie)

    def test_valid_report_uses_cookie_and_http_user_agent(self):
        path = "/reporte?payload=" + quote(json.dumps(PAYLOAD))

        status, content_type, _, _ = self._request(
            path, cookie=f"m1_session={self.token}"
        )

        self.assertEqual(status, 200)
        self.assertEqual(content_type, "image/png")
        report = json.loads(self.evidence.read_text(encoding="utf-8"))
        self.assertEqual(report["user_agent"], "Mozilla/5.0 Kindle/3.0+")
        self.assertNotEqual(report["user_agent"], PAYLOAD["user_agent"])
        self.assertEqual(report["origen"], "recolector")
        self.assertEqual(report["red"], "lan")
        self.assertTrue(report["pantalla"]["dpr_estimado"])
        self.assertEqual(decidir_ruta.validar_sonda(report), [])

    def test_missing_session_cookie_is_forbidden_and_creates_no_evidence(self):
        path = "/reporte?payload=" + quote(json.dumps(PAYLOAD))

        status, _, _, _ = self._request(path)

        self.assertEqual(status, 403)
        self.assertFalse(self.evidence.exists())
        self.assertFalse(self.evidence.parent.exists())

    def test_report_without_required_device_pixel_ratio_is_rejected(self):
        payload = dict(PAYLOAD)
        payload["pantalla"] = {"ancho": 1072, "alto": 1448}
        path = "/reporte?payload=" + quote(json.dumps(payload))

        status, _, body, _ = self._request(
            path, cookie=f"m1_session={self.token}"
        )

        self.assertEqual(status, 400)
        self.assertIn("pantalla.dpr debe ser un número positivo".encode("utf-8"), body)
        self.assertFalse(self.evidence.exists())

    def test_screen_image_is_grayscale_png_with_requested_dimensions(self):
        path = "/pantalla.png?ancho=2&alto=3"

        status, content_type, image, _ = self._request(
            path, cookie=f"m1_session={self.token}"
        )

        self.assertEqual(status, 200)
        self.assertEqual(content_type, "image/png")
        self.assertEqual(image[:8], b"\x89PNG\r\n\x1a\n")
        width, height, depth, color_type = struct.unpack("!IIBB", image[16:26])
        self.assertEqual((width, height, depth, color_type), (2, 3, 8, 0))
        raw = zlib.decompress(image[41:-16])
        self.assertEqual(raw, b"\x00\x80\x80" * 3)

    def test_server_rejects_wildcard_or_nonlocal_bind_addresses(self):
        with self.assertRaises(ValueError):
            create_server(self.token, self.evidence, host="0.0.0.0")
        with self.assertRaises(ValueError):
            create_server(self.token, self.evidence, host="8.8.8.8")


if __name__ == "__main__":
    unittest.main()
