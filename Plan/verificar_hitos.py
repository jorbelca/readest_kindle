#!/usr/bin/env python3
"""Comprueba qué hitos de plan-agente.md están cumplidos a partir de evidencias.

Uso:
    python3 verificar_hitos.py [--hasta M3] [--json] [--raiz RUTA]

Código de salida: 0 si todos los hitos evaluados están CUMPLIDO o NO_APLICA;
1 si alguno no lo está; 2 si hay un error de uso.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, List, Optional, Sequence, Tuple

import decidir_ruta
from decidir_ruta import entero_positivo, fecha_valida, numero_positivo

CUMPLIDO, PENDIENTE, FALLIDO = "CUMPLIDO", "PENDIENTE", "FALLIDO"
BLOQUEADO, NO_APLICA = "BLOQUEADO", "NO_APLICA"
ESTADOS_OK = (CUMPLIDO, NO_APLICA)

TAM_MIN_CAPTURA = 2048
FIRMAS_IMAGEN = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")
PAGINAS_MIN = 3
UMBRALES = ("cambio_pagina_p50_ms", "cambio_pagina_p95_ms",
            "sesion_minutos_min", "muestras_min")
SECCIONES_INSTALAR = ("Requisitos", "Pasos", "Cómo revertir", "Problemas conocidos")

Ejecutor = Callable[[List[str], Path], Tuple[int, str]]


class EvidenciaAusente(Exception):
    """Falta el archivo de evidencia: el hito está pendiente."""


class EvidenciaInvalida(Exception):
    """El archivo existe pero no es JSON válido."""

    def __init__(self, errores: List[str]):
        super().__init__("; ".join(errores))
        self.errores = errores


@dataclass
class Resultado:
    hito: str
    titulo: str
    estado: str
    detalle: List[str] = field(default_factory=list)


def ejecutar_comando(args: List[str], cwd: Path) -> Tuple[int, str]:
    try:
        proceso = subprocess.run(args, cwd=str(cwd), capture_output=True,
                                 text=True, timeout=900)
    except subprocess.TimeoutExpired:
        return 124, "tiempo agotado"
    return proceso.returncode, (proceso.stdout or "") + (proceso.stderr or "")


class Contexto:
    def __init__(self, raiz: Path, ejecutor: Ejecutor = ejecutar_comando):
        self.raiz = Path(raiz)
        self.ejecutor = ejecutor

    @property
    def evidencias(self) -> Path:
        return self.raiz / "evidencias"

    def leer(self, nombre: str) -> Any:
        ruta = self.evidencias / nombre
        if not ruta.is_file():
            raise EvidenciaAusente(f"falta evidencias/{nombre}")
        try:
            return json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise EvidenciaInvalida([f"evidencias/{nombre} no es JSON válido: {error}"])


# ---------- utilidades compartidas ----------

def percentil(valores: Sequence[float], p: float) -> float:
    """Percentil por rango más cercano."""
    ordenados = sorted(valores)
    posicion = max(1, math.ceil(p / 100 * len(ordenados)))
    return ordenados[posicion - 1]


def _texto(valor: Any) -> bool:
    return isinstance(valor, str) and bool(valor.strip())


def _cola(salida: str, lineas: int = 12) -> List[str]:
    return salida.strip().splitlines()[-lineas:]


def _contar_pruebas(salida: str) -> Tuple[int, int]:
    ejecutadas = re.search(r"Ran (\d+) tests? in", salida)
    omitidas = re.search(r"skipped=(\d+)", salida)
    return (int(ejecutadas.group(1)) if ejecutadas else 0,
            int(omitidas.group(1)) if omitidas else 0)


def _ejecutar_pruebas(ctx: Contexto, args: List[str], nombre: str) -> List[str]:
    codigo, salida = ctx.ejecutor([sys.executable, "-m", "unittest", *args], ctx.raiz)
    ejecutadas, omitidas = _contar_pruebas(salida)
    if codigo != 0:
        return [f"fallan las pruebas de {nombre}", *_cola(salida)]
    if ejecutadas - omitidas < 1:
        return [f"{nombre}: ninguna prueba se ejecutó de verdad (vacías u omitidas)"]
    return []


def _pruebas_del_hito(ctx: Contexto, hito: str) -> List[str]:
    patron = f"test_hito_{hito.lower()}*.py"
    if not list((ctx.raiz / "tests").glob(patron)):
        return [f"falta la prueba automática tests/{patron}"]
    return _ejecutar_pruebas(
        ctx, ["discover", "-s", "tests", "-p", patron], f"el hito {hito}")


def _comunes(dato: Any, hito: str, campo_humano: str = "confirmado_por") -> List[str]:
    if not isinstance(dato, dict):
        return ["debe ser un objeto JSON"]
    errores = []
    if dato.get("hito") != hito:
        errores.append(f"'hito' debe ser '{hito}'")
    if dato.get(campo_humano) != "usuario":
        errores.append(f"'{campo_humano}' debe ser 'usuario': lo confirma una persona, no el agente")
    if not fecha_valida(dato.get("fecha_utc")):
        errores.append("'fecha_utc' ausente o no es ISO 8601")
    return errores


def _ruta_coincide(ctx: Contexto, dato: dict) -> List[str]:
    elegida = ctx.leer("m2-decision.json").get("ruta_elegida")
    if dato.get("ruta") != elegida:
        return [f"'ruta' ({dato.get('ruta')!r}) no coincide con la elegida en M2 ({elegida!r})"]
    return []


def _comprobar_captura(ctx: Contexto, dato: dict) -> List[str]:
    nombre = dato.get("captura")
    if not _texto(nombre):
        return ["falta 'captura' (archivo dentro de evidencias/)"]
    ruta = (ctx.evidencias / nombre).resolve()
    try:
        ruta.relative_to(ctx.evidencias.resolve())
    except ValueError:
        return ["'captura' debe estar dentro de evidencias/"]
    if not ruta.is_file():
        return [f"no existe evidencias/{nombre}"]
    if ruta.stat().st_size < TAM_MIN_CAPTURA:
        return [f"evidencias/{nombre} es demasiado pequeño para ser una captura real"]
    with ruta.open("rb") as archivo:
        cabecera = archivo.read(8)
    if not cabecera.startswith(FIRMAS_IMAGEN):
        return [f"evidencias/{nombre} no es PNG ni JPEG"]
    return []


def _comprobar_umbrales(umbrales: Any) -> List[str]:
    if not isinstance(umbrales, dict):
        return ["falta 'umbrales' (objeto con " + ", ".join(UMBRALES) + ")"]
    return [f"umbral '{clave}' ausente o no es un número positivo"
            for clave in UMBRALES if not numero_positivo(umbrales.get(clave))]


# ---------- comprobaciones de cada hito ----------

def comprobar_m0(ctx: Contexto) -> List[str]:
    return _ejecutar_pruebas(ctx, ["discover", "-s", "tests"], "la suite de Python")


def comprobar_m1(ctx: Contexto) -> List[str]:
    return decidir_ruta.validar_sonda(ctx.leer("m1-sonda.json"))


def comprobar_m2(ctx: Contexto) -> List[str]:
    sonda = ctx.leer("m1-sonda.json")
    decision = ctx.leer("m2-decision.json")
    errores = _comunes(decision, "M2", "aprobado_por")
    if not isinstance(decision, dict):
        return errores
    try:
        viables = {r["id"]: r for r in decidir_ruta.evaluar_rutas(sonda)["viables"]}
    except ValueError as error:
        return errores + [f"la sonda de M1 ya no es válida: {error}"]
    ruta = viables.get(decision.get("ruta_elegida"))
    if ruta is None:
        return errores + [f"'ruta_elegida' ({decision.get('ruta_elegida')!r}) no es viable "
                          f"según la sonda; viables: {', '.join(viables)}"]
    if ruta["cumple_objetivo"] == "no":
        if decision.get("objetivo_reformulado") is not True:
            errores.append("la ruta de respaldo no ejecuta Readest: exige "
                           "'objetivo_reformulado': true")
        return errores
    if ruta["cumple_objetivo"] != "si":
        if decision.get("acepta_limitaciones") is not True:
            errores.append("esta ruta no ejecuta Readest en el dispositivo: exige "
                           "'acepta_limitaciones': true")
        if not _texto(decision.get("alcance")):
            errores.append("falta 'alcance' (qué parte de Readest se considera suficiente)")
    return errores + _comprobar_umbrales(decision.get("umbrales"))


def comprobar_m3(ctx: Contexto) -> List[str]:
    dato = ctx.leer("m3-arranque.json")
    errores = _comunes(dato, "M3")
    if isinstance(dato, dict):
        errores += _ruta_coincide(ctx, dato) + _comprobar_captura(ctx, dato)
        if not _texto(dato.get("descripcion")):
            errores.append("falta 'descripcion'")
    return errores + _pruebas_del_hito(ctx, "M3")


def comprobar_m4(ctx: Contexto) -> List[str]:
    dato = ctx.leer("m4-libro.json")
    errores = _comunes(dato, "M4")
    if isinstance(dato, dict):
        errores += _ruta_coincide(ctx, dato) + _comprobar_captura(ctx, dato)
        if not _texto(dato.get("libro")):
            errores.append("falta 'libro'")
        paginas = dato.get("paginas_avanzadas")
        if not entero_positivo(paginas) or paginas < PAGINAS_MIN:
            errores.append(f"'paginas_avanzadas' debe ser un entero >= {PAGINAS_MIN}")
        for clave in ("toc_probada", "posicion_persiste"):
            if dato.get(clave) is not True:
                errores.append(f"'{clave}' debe ser true")
    return errores + _pruebas_del_hito(ctx, "M4")


def comprobar_m5(ctx: Contexto) -> List[str]:
    dato = ctx.leer("m5-rendimiento.json")
    errores = _comunes(dato, "M5")
    if not isinstance(dato, dict):
        return errores
    errores += _ruta_coincide(ctx, dato)
    if dato.get("origen") not in decidir_ruta.ORIGENES:
        errores.append("'origen' debe ser 'recolector' o 'manual'")
    muestras = dato.get("muestras_ms")
    if (not isinstance(muestras, list) or not muestras
            or not all(numero_positivo(m) for m in muestras)):
        return errores + ["'muestras_ms' debe ser una lista de números positivos"]
    umbrales = ctx.leer("m2-decision.json").get("umbrales", {})
    if len(muestras) < umbrales["muestras_min"]:
        errores.append(f"hay {len(muestras)} muestras; se exigen {umbrales['muestras_min']}")
    for p, clave in ((50, "cambio_pagina_p50_ms"), (95, "cambio_pagina_p95_ms")):
        medido = percentil(muestras, p)
        if medido > umbrales[clave]:
            errores.append(f"p{p} = {medido} ms supera el umbral {umbrales[clave]} ms")
    sesion = dato.get("sesion_minutos")
    if not numero_positivo(sesion) or sesion < umbrales["sesion_minutos_min"]:
        errores.append(f"'sesion_minutos' debe ser >= {umbrales['sesion_minutos_min']}")
    return errores


def comprobar_m6(ctx: Contexto) -> List[str]:
    dato = ctx.leer("m6-reproduccion.json")
    errores = _comunes(dato, "M6", "reproducido_por")
    if isinstance(dato, dict) and not re.fullmatch(r"[0-9a-f]{7,40}", str(dato.get("commit", ""))):
        errores.append("'commit' debe ser un hash hexadecimal de 7 a 40 caracteres")
    guia = ctx.raiz / "INSTALAR.md"
    if not guia.is_file():
        return errores + ["falta INSTALAR.md"]
    texto = guia.read_text(encoding="utf-8")
    for seccion in SECCIONES_INSTALAR:
        if not re.search(rf"^#+\s*{re.escape(seccion)}\b", texto, re.MULTILINE | re.IGNORECASE):
            errores.append(f"INSTALAR.md no tiene la sección '{seccion}'")
    return errores


@dataclass(frozen=True)
class Hito:
    id: str
    titulo: str
    comprobar: Callable[[Contexto], List[str]]
    depende_de_ruta: bool = False


HITOS = (
    Hito("M0", "Línea base: suite en verde", comprobar_m0),
    Hito("M1", "Medición en el Kindle", comprobar_m1),
    Hito("M2", "Decisión de ruta", comprobar_m2),
    Hito("M3", "Readest arranca en el Kindle", comprobar_m3, True),
    Hito("M4", "Abre un libro y navega", comprobar_m4, True),
    Hito("M5", "Rendimiento dentro de umbrales", comprobar_m5, True),
    Hito("M6", "Entrega reproducible", comprobar_m6),
)


# ---------- evaluación ----------

def _usa_respaldo(ctx: Contexto) -> bool:
    try:
        decision = ctx.leer("m2-decision.json")
    except (EvidenciaAusente, EvidenciaInvalida):
        return False
    return (isinstance(decision, dict)
            and decision.get("ruta_elegida") == decidir_ruta.RUTA_DE_RESPALDO
            and decision.get("objetivo_reformulado") is True)


def _evaluar(hito: Hito, ctx: Contexto) -> Resultado:
    if hito.depende_de_ruta and _usa_respaldo(ctx):
        return Resultado(hito.id, hito.titulo, NO_APLICA,
                         ["objetivo reformulado: se eligió la ruta de respaldo"])
    try:
        errores = hito.comprobar(ctx)
    except EvidenciaAusente as aviso:
        return Resultado(hito.id, hito.titulo, PENDIENTE, [str(aviso)])
    except EvidenciaInvalida as aviso:
        return Resultado(hito.id, hito.titulo, FALLIDO, aviso.errores)
    return Resultado(hito.id, hito.titulo, FALLIDO if errores else CUMPLIDO, errores)


def verificar(ctx: Contexto, hasta: Optional[str] = None) -> List[Resultado]:
    if hasta is not None and hasta not in [h.id for h in HITOS]:
        raise ValueError(f"hito desconocido: {hasta}")
    resultados: List[Resultado] = []
    avanza = True
    for hito in HITOS:
        if avanza:
            resultados.append(_evaluar(hito, ctx))
            avanza = resultados[-1].estado in ESTADOS_OK
        else:
            resultados.append(Resultado(hito.id, hito.titulo, BLOQUEADO,
                                        ["hay un hito anterior sin cumplir"]))
        if hito.id == hasta:
            break
    return resultados


def formatear(resultados: List[Resultado]) -> str:
    lineas: List[str] = []
    for r in resultados:
        lineas.append(f"{r.hito}  {r.titulo:<34} {r.estado}")
        if r.estado in (PENDIENTE, FALLIDO):
            lineas.extend(f"      - {detalle}" for detalle in r.detalle)
    siguiente = next((r for r in resultados if r.estado not in ESTADOS_OK), None)
    lineas.append(f"\nSiguiente: {siguiente.hito} — {siguiente.titulo}" if siguiente
                  else "\nTodos los hitos evaluados están cumplidos.")
    return "\n".join(lineas)


def main(argv: Optional[List[str]] = None, ejecutor: Ejecutor = ejecutar_comando) -> int:
    analizador = argparse.ArgumentParser(description="Verifica los hitos de plan-agente.md.")
    analizador.add_argument("--hasta", help="último hito a evaluar, por ejemplo M3")
    analizador.add_argument("--json", action="store_true", dest="como_json")
    analizador.add_argument("--raiz", default=str(Path(__file__).resolve().parent))
    argumentos = analizador.parse_args(argv)
    try:
        resultados = verificar(Contexto(Path(argumentos.raiz), ejecutor), argumentos.hasta)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if argumentos.como_json:
        print(json.dumps([asdict(r) for r in resultados], ensure_ascii=False, indent=2))
    else:
        print(formatear(resultados))
    return 0 if all(r.estado in ESTADOS_OK for r in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
