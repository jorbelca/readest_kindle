import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import decidir_ruta  # noqa: E402
import verificar_hitos as vh  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
FECHA = "2026-12-01T10:00:00Z"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * vh.TAM_MIN_CAPTURA
UMBRALES = {"cambio_pagina_p50_ms": 3000, "cambio_pagina_p95_ms": 6000,
            "sesion_minutos_min": 30, "muestras_min": 20}
INSTALAR = "\n".join(f"## {s}\ntexto" for s in vh.SECCIONES_INSTALAR)
APOYOS_ES5 = ("typed_arrays", "xhr", "filereader", "mutation_observer",
              "css_columnas", "eventos_tactiles")


def suite_verde(args, cwd):
    return 0, "Ran 2 tests in 0.01s\n\nOK"


class BaseTest(unittest.TestCase):
    def setUp(self):
        self._carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(self._carpeta.cleanup)
        self.raiz = Path(self._carpeta.name)
        (self.raiz / "evidencias").mkdir()
        (self.raiz / "tests").mkdir()

    def ctx(self, ejecutor=suite_verde):
        return vh.Contexto(self.raiz, ejecutor)

    def estados(self, hasta=None, ejecutor=suite_verde):
        return {r.hito: r.estado for r in vh.verificar(self.ctx(ejecutor), hasta)}

    def escribir(self, nombre, dato):
        (self.raiz / "evidencias" / nombre).write_text(json.dumps(dato), encoding="utf-8")

    def leer(self, nombre):
        return json.loads((self.raiz / "evidencias" / nombre).read_text(encoding="utf-8"))

    def modificar(self, nombre, **cambios):
        dato = self.leer(nombre)
        dato.update(cambios)
        self.escribir(nombre, dato)

    # --- construcción de evidencias válidas ---
    def m1(self, lan=True):
        caracteristicas = {c: c in APOYOS_ES5 for c in decidir_ruta.CARACTERISTICAS}
        self.escribir("m1-sonda.json", {
            "hito": "M1", "origen": "recolector" if lan else "manual",
            "red": "lan" if lan else "archivo", "recibido_utc": FECHA,
            "user_agent": "Mozilla/5.0 AppleWebKit/531.2+ Kindle/3.0+",
            "caracteristicas": caracteristicas,
            "pantalla": {"ancho": 1072, "alto": 1448, "dpr": 1},
        })

    def m2(self, ruta="C_RENDER_REMOTO", **extra):
        dato = {"hito": "M2", "ruta_elegida": ruta, "aprobado_por": "usuario",
                "fecha_utc": FECHA, "acepta_limitaciones": True,
                "alcance": "Readest corre en el Mac", "umbrales": UMBRALES}
        dato.update(extra)
        self.escribir("m2-decision.json", dato)

    def prueba_de_hito(self, hito):
        (self.raiz / "tests" / f"test_hito_{hito}_demo.py").write_text("# demo", encoding="utf-8")

    def captura(self, nombre):
        (self.raiz / "evidencias" / nombre).write_bytes(PNG)

    def m3(self, ruta="C_RENDER_REMOTO"):
        self.captura("m3.png")
        self.prueba_de_hito("m3")
        self.escribir("m3-arranque.json", {
            "hito": "M3", "ruta": ruta, "captura": "m3.png", "descripcion": "Interfaz en el Kindle",
            "confirmado_por": "usuario", "fecha_utc": FECHA})

    def m4(self, ruta="C_RENDER_REMOTO"):
        self.captura("m4.png")
        self.prueba_de_hito("m4")
        self.escribir("m4-libro.json", {
            "hito": "M4", "ruta": ruta, "libro": "ejemplo.epub", "paginas_avanzadas": 3,
            "toc_probada": True, "posicion_persiste": True, "captura": "m4.png",
            "confirmado_por": "usuario", "fecha_utc": FECHA})

    def m5(self, ruta="C_RENDER_REMOTO"):
        self.escribir("m5-rendimiento.json", {
            "hito": "M5", "ruta": ruta, "origen": "recolector",
            "muestras_ms": [1500] * 10 + [2500] * 10, "sesion_minutos": 45,
            "confirmado_por": "usuario", "fecha_utc": FECHA})

    def m6(self):
        (self.raiz / "INSTALAR.md").write_text(INSTALAR, encoding="utf-8")
        self.escribir("m6-reproduccion.json", {
            "hito": "M6", "reproducido_por": "usuario", "commit": "abc1234", "fecha_utc": FECHA})

    def construir(self, hasta="M6"):
        pasos = [("M1", self.m1), ("M2", self.m2), ("M3", self.m3),
                 ("M4", self.m4), ("M5", self.m5), ("M6", self.m6)]
        for hito, paso in pasos:
            paso()
            if hito == hasta:
                break


class FlujoGeneralTest(BaseTest):
    def test_repositorio_vacio_solo_cumple_la_linea_base(self):
        self.assertEqual(self.estados(), {
            "M0": vh.CUMPLIDO, "M1": vh.PENDIENTE, "M2": vh.BLOQUEADO, "M3": vh.BLOQUEADO,
            "M4": vh.BLOQUEADO, "M5": vh.BLOQUEADO, "M6": vh.BLOQUEADO})

    def test_escenario_completo_cumple_todos(self):
        self.construir()
        self.assertTrue(all(e == vh.CUMPLIDO for e in self.estados().values()))

    def test_hasta_limita_lo_evaluado(self):
        self.construir("M1")
        self.assertEqual(list(self.estados(hasta="M1")), ["M0", "M1"])

    def test_hasta_desconocido_lanza_error(self):
        with self.assertRaises(ValueError):
            vh.verificar(self.ctx(), "M9")

    def test_percentil_por_rango_mas_cercano(self):
        datos = list(range(1, 21))
        self.assertEqual(vh.percentil(datos, 50), 10)
        self.assertEqual(vh.percentil(datos, 95), 19)
        self.assertEqual(vh.percentil([7], 95), 7)


class M0Test(BaseTest):
    def test_suite_roja_falla_y_bloquea(self):
        estados = self.estados(ejecutor=lambda a, c: (1, "FAILED (failures=1)"))
        self.assertEqual(estados["M0"], vh.FALLIDO)
        self.assertEqual(estados["M1"], vh.BLOQUEADO)

    def test_suite_sin_pruebas_falla(self):
        estados = self.estados(ejecutor=lambda a, c: (0, "Ran 0 tests in 0.0s\n\nNO TESTS RAN"))
        self.assertEqual(estados["M0"], vh.FALLIDO)

    def test_suite_toda_omitida_falla(self):
        estados = self.estados(ejecutor=lambda a, c: (0, "Ran 3 tests in 0.1s\n\nOK (skipped=3)"))
        self.assertEqual(estados["M0"], vh.FALLIDO)


class M1Test(BaseTest):
    def test_sonda_valida_cumple(self):
        self.m1()
        self.assertEqual(self.estados(hasta="M1")["M1"], vh.CUMPLIDO)

    def test_sonda_incompleta_falla(self):
        self.m1()
        dato = self.leer("m1-sonda.json")
        del dato["caracteristicas"]["fetch"]
        self.escribir("m1-sonda.json", dato)
        self.assertEqual(self.estados(hasta="M1")["M1"], vh.FALLIDO)

    def test_json_roto_falla_en_vez_de_quedar_pendiente(self):
        (self.raiz / "evidencias" / "m1-sonda.json").write_text("{roto", encoding="utf-8")
        self.assertEqual(self.estados(hasta="M1")["M1"], vh.FALLIDO)


class M2Test(BaseTest):
    def setUp(self):
        super().setUp()
        self.m1()

    def estado_m2(self):
        return self.estados(hasta="M2")["M2"]

    def test_decision_valida_cumple(self):
        self.m2()
        self.assertEqual(self.estado_m2(), vh.CUMPLIDO)

    def test_ruta_no_viable_falla(self):
        self.m2(ruta="A_WEB_DIRECTA")
        self.assertEqual(self.estado_m2(), vh.FALLIDO)

    def test_ruta_inexistente_falla(self):
        self.m2(ruta="Z_INVENTADA")
        self.assertEqual(self.estado_m2(), vh.FALLIDO)

    def test_aprobacion_debe_ser_del_usuario(self):
        self.m2(aprobado_por="agente")
        self.assertEqual(self.estado_m2(), vh.FALLIDO)

    def test_ruta_remota_exige_aceptar_limitaciones(self):
        self.m2(acepta_limitaciones=False)
        self.assertEqual(self.estado_m2(), vh.FALLIDO)

    def test_ruta_remota_exige_alcance(self):
        self.m2(alcance="  ")
        self.assertEqual(self.estado_m2(), vh.FALLIDO)

    def test_exige_umbrales(self):
        self.m2(umbrales={"cambio_pagina_p50_ms": 3000})
        self.assertEqual(self.estado_m2(), vh.FALLIDO)

    def test_respaldo_exige_reformular_objetivo(self):
        self.m2(ruta="D_KOREADER_SYNC")
        self.assertEqual(self.estado_m2(), vh.FALLIDO)

    def test_respaldo_reformulado_deja_m3_a_m5_sin_aplicar(self):
        self.m2(ruta="D_KOREADER_SYNC", objetivo_reformulado=True)
        estados = self.estados()
        self.assertEqual(estados["M2"], vh.CUMPLIDO)
        for hito in ("M3", "M4", "M5"):
            self.assertEqual(estados[hito], vh.NO_APLICA)
        self.assertEqual(estados["M6"], vh.PENDIENTE)

    def test_sin_lan_la_ruta_remota_no_se_puede_elegir(self):
        self.m1(lan=False)
        self.m2(ruta="C_RENDER_REMOTO")
        self.assertEqual(self.estado_m2(), vh.FALLIDO)


class M3M4Test(BaseTest):
    def setUp(self):
        super().setUp()
        self.construir("M2")

    def estado(self, hito):
        return self.estados(hasta=hito)[hito]

    def test_m3_valido_cumple(self):
        self.m3()
        self.assertEqual(self.estado("M3"), vh.CUMPLIDO)

    def test_m3_sin_prueba_automatica_falla(self):
        self.m3()
        (self.raiz / "tests" / "test_hito_m3_demo.py").unlink()
        self.assertEqual(self.estado("M3"), vh.FALLIDO)

    def test_m3_con_pruebas_omitidas_falla(self):
        self.m3()

        def omitidas(args, cwd):
            if "-p" in args:
                return 0, "Ran 2 tests in 0.1s\n\nOK (skipped=2)"
            return suite_verde(args, cwd)

        self.assertEqual(self.estados(hasta="M3", ejecutor=omitidas)["M3"], vh.FALLIDO)

    def test_m3_con_pruebas_rojas_falla(self):
        self.m3()

        def rojas(args, cwd):
            return (1, "FAILED") if "-p" in args else suite_verde(args, cwd)

        self.assertEqual(self.estados(hasta="M3", ejecutor=rojas)["M3"], vh.FALLIDO)

    def test_m3_captura_fuera_de_evidencias_falla(self):
        self.m3()
        (self.raiz / "fuera.png").write_bytes(PNG)
        self.modificar("m3-arranque.json", captura="../fuera.png")
        self.assertEqual(self.estado("M3"), vh.FALLIDO)

    def test_m3_captura_que_no_es_imagen_falla(self):
        self.m3()
        (self.raiz / "evidencias" / "m3.png").write_bytes(b"x" * vh.TAM_MIN_CAPTURA)
        self.assertEqual(self.estado("M3"), vh.FALLIDO)

    def test_m3_captura_minuscula_falla(self):
        self.m3()
        (self.raiz / "evidencias" / "m3.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        self.assertEqual(self.estado("M3"), vh.FALLIDO)

    def test_m3_ruta_distinta_a_la_de_m2_falla(self):
        self.m3()
        self.modificar("m3-arranque.json", ruta="B_WEB_ADAPTADA")
        self.assertEqual(self.estado("M3"), vh.FALLIDO)

    def test_m3_exige_confirmacion_humana(self):
        self.m3()
        self.modificar("m3-arranque.json", confirmado_por="agente")
        self.assertEqual(self.estado("M3"), vh.FALLIDO)

    def test_m4_valido_cumple(self):
        self.m3()
        self.m4()
        self.assertEqual(self.estado("M4"), vh.CUMPLIDO)

    def test_m4_exige_paginas_minimas(self):
        self.m3()
        self.m4()
        self.modificar("m4-libro.json", paginas_avanzadas=2)
        self.assertEqual(self.estado("M4"), vh.FALLIDO)

    def test_m4_exige_indice_y_persistencia(self):
        self.m3()
        self.m4()
        self.modificar("m4-libro.json", posicion_persiste=False)
        self.assertEqual(self.estado("M4"), vh.FALLIDO)


class M5M6Test(BaseTest):
    def setUp(self):
        super().setUp()
        self.construir("M4")

    def estado(self, hito):
        return self.estados(hasta=hito)[hito]

    def test_m5_valido_cumple(self):
        self.m5()
        self.assertEqual(self.estado("M5"), vh.CUMPLIDO)

    def test_m5_p95_sobre_el_umbral_falla(self):
        self.m5()
        self.modificar("m5-rendimiento.json", muestras_ms=[1000] * 18 + [9000, 9000])
        self.assertEqual(self.estado("M5"), vh.FALLIDO)

    def test_m5_mediana_sobre_el_umbral_falla(self):
        self.m5()
        self.modificar("m5-rendimiento.json", muestras_ms=[4000] * 20)
        self.assertEqual(self.estado("M5"), vh.FALLIDO)

    def test_m5_pocas_muestras_falla(self):
        self.m5()
        self.modificar("m5-rendimiento.json", muestras_ms=[1000] * 5)
        self.assertEqual(self.estado("M5"), vh.FALLIDO)

    def test_m5_sesion_corta_falla(self):
        self.m5()
        self.modificar("m5-rendimiento.json", sesion_minutos=5)
        self.assertEqual(self.estado("M5"), vh.FALLIDO)

    def test_m5_ignora_el_percentil_declarado_y_calcula_el_suyo(self):
        self.m5()
        self.modificar("m5-rendimiento.json", muestras_ms=[8000] * 20, p50_declarado=100)
        self.assertEqual(self.estado("M5"), vh.FALLIDO)

    def test_m6_valido_cumple(self):
        self.m5()
        self.m6()
        self.assertEqual(self.estado("M6"), vh.CUMPLIDO)

    def test_m6_sin_seccion_de_reversion_falla(self):
        self.m5()
        self.m6()
        (self.raiz / "INSTALAR.md").write_text("## Requisitos\n## Pasos\n", encoding="utf-8")
        self.assertEqual(self.estado("M6"), vh.FALLIDO)

    def test_m6_commit_invalido_falla(self):
        self.m5()
        self.m6()
        self.modificar("m6-reproduccion.json", commit="no-es-hash")
        self.assertEqual(self.estado("M6"), vh.FALLIDO)


class LineaDeComandosTest(BaseTest):
    def ejecutar(self, argumentos):
        salida, errores = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(errores):
            codigo = vh.main(["--raiz", str(self.raiz), *argumentos], ejecutor=suite_verde)
        return codigo, salida.getvalue()

    def test_codigo_0_cuando_todo_lo_evaluado_esta_cumplido(self):
        codigo, salida = self.ejecutar(["--hasta", "M0"])
        self.assertEqual(codigo, 0)
        self.assertIn("cumplidos", salida)

    def test_codigo_1_si_hay_pendientes_y_dice_el_siguiente(self):
        codigo, salida = self.ejecutar([])
        self.assertEqual(codigo, 1)
        self.assertIn("Siguiente: M1", salida)

    def test_codigo_2_con_hito_desconocido(self):
        codigo, _ = self.ejecutar(["--hasta", "M9"])
        self.assertEqual(codigo, 2)

    def test_salida_json(self):
        _, salida = self.ejecutar(["--hasta", "M1", "--json"])
        datos = json.loads(salida)
        self.assertEqual([d["hito"] for d in datos], ["M0", "M1"])


class CoherenciaConElPlanTest(unittest.TestCase):
    def test_el_plan_describe_todos_los_hitos(self):
        plan = RAIZ / "plan-agente.md"
        if not plan.is_file():
            self.skipTest("plan-agente.md no está en la raíz del repositorio")
        texto = plan.read_text(encoding="utf-8")
        for hito in vh.HITOS:
            self.assertRegex(texto, rf"(?m)^#+\s*{hito.id}\b", f"el plan no tiene sección {hito.id}")


if __name__ == "__main__":
    unittest.main()
