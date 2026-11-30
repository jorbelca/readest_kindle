#!/usr/bin/env python3
"""Verify files in a preparation manifest against their pinned SHA-256 digests."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


def verify_manifest(manifest_path: Path) -> list[tuple[Path, str]]:
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"No se pudo leer el manifiesto: {error}") from error

    if (
        not isinstance(manifest, dict)
        or not isinstance(manifest.get("files"), list)
        or not manifest["files"]
    ):
        raise ValueError("El manifiesto debe contener una lista 'files' no vacía.")

    root = manifest_path.parent.resolve()
    verified = []

    for entry in manifest["files"]:
        if not isinstance(entry, dict):
            raise ValueError("Cada elemento de 'files' debe ser un objeto.")

        name = entry.get("name")
        expected = entry.get("sha256")
        if not isinstance(name, str) or not name:
            raise ValueError("Cada archivo debe tener un nombre relativo.")
        if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise ValueError(f"SHA-256 inválido para {name!r}.")

        relative_path = Path(name)
        if relative_path.is_absolute():
            raise ValueError(f"Se requiere una ruta relativa: {name!r}.")

        candidate = root / relative_path
        try:
            resolved_path = candidate.resolve(strict=True)
            resolved_path.relative_to(root)
        except (OSError, ValueError) as error:
            raise ValueError(f"Ruta ausente o fuera del directorio de preparación: {name!r}.") from error

        if candidate.is_symlink() or not resolved_path.is_file():
            raise ValueError(f"No es un archivo regular: {name!r}.")

        digest = hashlib.sha256()
        try:
            with resolved_path.open("rb") as file:
                for chunk in iter(lambda: file.read(1024 * 1024), b""):
                    digest.update(chunk)
        except OSError as error:
            raise ValueError(f"No se pudo leer {name!r}: {error}") from error

        actual = digest.hexdigest()
        if actual != expected:
            raise ValueError(f"SHA-256 no coincide para {name!r}: {actual}.")
        verified.append((relative_path, actual))

    return verified


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "manifest",
        nargs="?",
        type=Path,
        default=Path("preparacion/manifest.json"),
        help="ruta al manifiesto (por defecto: preparacion/manifest.json)",
    )
    args = parser.parse_args()

    try:
        verified = verify_manifest(args.manifest)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    for name, digest in verified:
        print(f"OK  {name}  sha256:{digest}")
    print(f"Verificados: {len(verified)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
