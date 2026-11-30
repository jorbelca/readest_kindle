#!/usr/bin/env python3
"""Evalúa qué rutas permiten ejecutar Readest en el Kindle según la sonda (hito M1).

Uso:
    python3 decidir_ruta.py [evidencias/m1-sonda.json] [--json]

Los requisitos de cada ruta son una aproximación inicial. Se afinan con
evidencia real del dispositivo y todo cambio en ellos debe llevar su prueba.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

CARACTERISTICAS = (
    "es2015_sintaxis",
    "modulos_es",
    "promesas",
    "fetch",
    "xhr",
    "custom_elements",
    "shadow_dom",
    "blob_arraybuffer",
    "filereader",
    "mutation_observer",
    "typed_arrays",
    "css_flexbox",
    "css_grid",
    "css_columnas",
    "eventos_tactiles",
    "localstorage",
)
ORIGENES = ("recolector", "manual")
REDES = ("lan", "archivo")
RUTA_DE_RESPALDO = "D_KOREADER_SYNC"

# cumple_objetivo: "si" ejecuta Readest en el dispositivo; "parcial" es una
# adaptación; "remoto" corre en otro equipo; "no" no ejecuta Readest.
RUTAS = (
    {
        "id": "A_WEB_DIRECTA",
        "nombre": "Readest web tal cual en el navegador del Kindle",
        "cumple_objetivo": "si",
        "requiere": (
            "es2015_sintaxis", "modulos_es", "promesas", "fetch",
            "custom_elements", "shadow_dom", "blob_arraybuffer",
            "css_flexbox", "css_grid",
        ),
    },
    {
        "id": "B_WEB_ADAPTADA",
        "nombre": "Adaptación a ES5 con polyfills (Foliate y piezas de Readest)",
        "cumple_objetivo": "parcial",
        "requiere": (
            "typed_arrays", "xhr", "filereader", "mutation_observer",
            "css_columnas", "eventos_tactiles",
        ),
    },
    {
        "id": "C_RENDER_REMOTO",
        "nombre": "Readest real en el Mac; el Kindle muestra y controla",
        "cumple_objetivo": "remoto",
        "requiere": (),
        "requiere_red": "lan",
    },
    {
        "id": RUTA_DE_RESPALDO,
        "nombre": "KOReader con sincronización (no ejecuta Readest)",
        "cumple_objetivo": "no",
        "requiere": (),
    },
)

NO_EVALUABLES = (
    {
        "id": "E_LINUX_CHROOT",
        "nombre": "Linux en chroot con navegador moderno (requiere jailbreak)",
        "cumple_objetivo": "desconocido",
        "motivo": "hipótesis sin verificar: la sonda no puede evaluarla y la "
                  "memoria del dispositivo es el límite previsible",
    },
)


def entero_positivo(valor: Any) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool) and valor > 0


def numero_positivo(valor: Any) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and valor > 0


def fecha_valida(valor: Any) -> bool:
    if not isinstance(valor, str):
        return False
    try:
        datetime.fromisoformat(valor.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def validar_sonda(sonda: Any) -> List[str]:
    """Devuelve la lista de errores del contrato de evidencia M1 (vacía si es válido)."""
    if not isinstance(sonda, dict):
        return ["la sonda debe ser un objeto JSON"]
    errores: List[str] = []
    if sonda.get("hito") != "M1":
        errores.append("'hito' debe ser 'M1'")
    if sonda.get("origen") not in ORIGENES:
        errores.append("'origen' debe ser 'recolector' o 'manual'")
    if sonda.get("red") not in REDES:
        errores.append("'red' debe ser 'lan' o 'archivo'")
    if sonda.get("origen") == "recolector" and sonda.get("red") != "lan":
        errores.append("el origen 'recolector' implica red 'lan'")
    if not fecha_valida(sonda.get("recibido_utc")):
        errores.append("'recibido_utc' ausente o no es ISO 8601")

    agente = sonda.get("user_agent")
    if not isinstance(agente, str) or not agente.strip():
        errores.append("'user_agent' ausente")
    elif "kindle" not in agente.lower() and sonda.get("confirmacion_usuario") is not True:
        errores.append("el user agent no menciona Kindle: solo vale si la persona "
                       "confirma con 'confirmacion_usuario': true")

    caracteristicas = sonda.get("caracteristicas")
    if not isinstance(caracteristicas, dict):
        errores.append("'caracteristicas' debe ser un objeto")
    else:
        for clave in CARACTERISTICAS:
            if not isinstance(caracteristicas.get(clave), bool):
                errores.append(f"característica '{clave}' ausente o no booleana")

    pantalla = sonda.get("pantalla")
    if not isinstance(pantalla, dict):
        errores.append("'pantalla' debe ser un objeto")
    else:
        for clave in ("ancho", "alto"):
            if not entero_positivo(pantalla.get(clave)):
                errores.append(f"pantalla.{clave} debe ser un entero positivo")
        if not numero_positivo(pantalla.get("dpr")):
            errores.append("pantalla.dpr debe ser un número positivo")
    return errores


def _item(ruta: Dict[str, Any], motivo: str) -> Dict[str, str]:
    return {
        "id": ruta["id"],
        "nombre": ruta["nombre"],
        "cumple_objetivo": ruta["cumple_objetivo"],
        "motivo": motivo,
    }


def evaluar_rutas(sonda: Any) -> Dict[str, List[Dict[str, str]]]:
    """Clasifica las rutas en viables, descartadas y no evaluables.

    Lanza ValueError si la sonda no cumple el contrato.
    """
    errores = validar_sonda(sonda)
    if errores:
        raise ValueError("; ".join(errores))
    caracteristicas = sonda["caracteristicas"]
    resultado: Dict[str, List[Dict[str, str]]] = {
        "viables": [], "descartadas": [], "no_evaluables": [],
    }
    for ruta in RUTAS:
        red_exigida: Optional[str] = ruta.get("requiere_red")
        faltan = [c for c in ruta["requiere"] if not caracteristicas[c]]
        if red_exigida and sonda["red"] != red_exigida:
            resultado["no_evaluables"].append(_item(
                ruta, "no se midió el acceso por LAN: repetir M1 con el recolector"))
        elif faltan:
            resultado["descartadas"].append(_item(ruta, "faltan: " + ", ".join(faltan)))
        else:
            resultado["viables"].append(_item(ruta, "requisitos de la sonda cumplidos"))
    for ruta in NO_EVALUABLES:
        resultado["no_evaluables"].append(_item(ruta, ruta["motivo"]))
    return resultado


def _imprimir(resultado: Dict[str, List[Dict[str, str]]]) -> None:
    etiquetas = (("viables", "VIABLE"), ("no_evaluables", "NO EVALUABLE"),
                 ("descartadas", "DESCARTADA"))
    for clave, etiqueta in etiquetas:
        for ruta in resultado[clave]:
            print(f"{etiqueta:<13} {ruta['id']:<17} [{ruta['cumple_objetivo']}] {ruta['motivo']}")
    if not any(r["cumple_objetivo"] != "no" for r in resultado["viables"]):
        print("AVISO: ninguna ruta viable ejecuta Readest; replantear el objetivo con el usuario.")


def main(argv: Optional[List[str]] = None) -> int:
    analizador = argparse.ArgumentParser(description="Evalúa las rutas viables según la sonda M1.")
    analizador.add_argument("sonda", nargs="?", default="evidencias/m1-sonda.json")
    analizador.add_argument("--json", action="store_true", dest="como_json")
    argumentos = analizador.parse_args(argv)
    try:
        sonda = json.loads(Path(argumentos.sonda).read_text(encoding="utf-8"))
        resultado = evaluar_rutas(sonda)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if argumentos.como_json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        _imprimir(resultado)
    return 0


if __name__ == "__main__":
    sys.exit(main())
