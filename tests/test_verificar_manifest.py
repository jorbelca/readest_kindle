from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from verificar_manifest import main, verify_manifest


class VerifyManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        (self.root / "descargas").mkdir()
        self.manifest_path = self.root / "manifest.json"
        self.file_path = self.root / "descargas" / "wb2.zip"
        self.file_path.write_bytes(b"fixture package")

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_manifest(self, name="descargas/wb2.zip", digest=None):
        if digest is None:
            digest = hashlib.sha256(self.file_path.read_bytes()).hexdigest()
        self.manifest_path.write_text(
            json.dumps({"files": [{"name": name, "sha256": digest}]}),
            encoding="utf-8",
        )

    def test_accepts_matching_file(self):
        self.write_manifest()

        verified = verify_manifest(self.manifest_path)

        self.assertEqual(verified[0][0], Path("descargas/wb2.zip"))
        self.assertEqual(verified[0][1], hashlib.sha256(b"fixture package").hexdigest())

    def test_rejects_hash_mismatch(self):
        self.write_manifest(digest="0" * 64)

        with self.assertRaisesRegex(ValueError, "no coincide"):
            verify_manifest(self.manifest_path)

    def test_rejects_missing_file(self):
        self.write_manifest(name="descargas/no-existe.zip")

        with self.assertRaisesRegex(ValueError, "Ruta ausente"):
            verify_manifest(self.manifest_path)

    def test_rejects_path_outside_preparation_directory(self):
        self.write_manifest(name="../fuera.zip")

        with self.assertRaisesRegex(ValueError, "fuera del directorio"):
            verify_manifest(self.manifest_path)

    def test_rejects_malformed_digest(self):
        self.write_manifest(digest="not-a-sha256")

        with self.assertRaisesRegex(ValueError, "SHA-256 inválido"):
            verify_manifest(self.manifest_path)

    def test_rejects_empty_manifest(self):
        self.manifest_path.write_text(json.dumps({"files": []}), encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "lista 'files' no vacía"):
            verify_manifest(self.manifest_path)

    def test_rejects_invalid_json(self):
        self.manifest_path.write_text("{", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "No se pudo leer el manifiesto"):
            verify_manifest(self.manifest_path)

    def test_rejects_symbolic_link(self):
        outside = self.root.parent / f"{self.root.name}-outside.zip"
        outside.write_bytes(b"fixture package")
        try:
            (self.root / "descargas" / "link.zip").symlink_to(outside)
            self.write_manifest(
                name="descargas/link.zip",
                digest=hashlib.sha256(outside.read_bytes()).hexdigest(),
            )

            with self.assertRaisesRegex(ValueError, "fuera del directorio"):
                verify_manifest(self.manifest_path)
        finally:
            outside.unlink(missing_ok=True)

    def test_cli_returns_success_for_verified_manifest(self):
        self.write_manifest()
        stdout = io.StringIO()

        with patch("sys.argv", ["verificar_manifest.py", str(self.manifest_path)]):
            with redirect_stdout(stdout):
                result = main()

        self.assertEqual(result, 0)
        self.assertIn("Verificados: 1", stdout.getvalue())

    def test_cli_returns_failure_for_invalid_manifest(self):
        self.manifest_path.write_text("{}", encoding="utf-8")
        stderr = io.StringIO()

        with patch("sys.argv", ["verificar_manifest.py", str(self.manifest_path)]):
            with redirect_stderr(stderr):
                result = main()

        self.assertEqual(result, 1)
        self.assertIn("ERROR:", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
