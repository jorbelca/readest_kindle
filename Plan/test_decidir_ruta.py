import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import decidir_ruta  # noqa: E402

AGENTE_KINDLE = ("Mozilla/5.0 (X11; U; Linux armv7l like Android; en-us) "
                 "AppleWebKit/531.2+ (KHTML, like Gecko) Version/5.0 Safari/533.2+ Kindle/3.0+")
ES5_CON_APOYOS = ("typed_arrays", "xhr", "filereader", "mutation_observer",
                  "css_columnas", "eventos_tactiles")


def sonda(red="lan", activas=(), **extra):
    caracteristicas = {c: False for c in decidir_ruta.CARACTERISTICAS}
    caracteristicas.update({c: True for c in activas})
    dato = {
        "hito": "M1",
        "origen": "recolector" if red == "lan" else "manual",
        "red": red,
        "recibido_utc": "2026-12-01T10:00:00Z",
        "user_agent": AGENTE_KINDLE,
        "caracteristicas": caracteristicas,
        "pantalla": {"ancho": 1072, "alto": 1448, "dpr": 1},
    }
    dato.update(extra)
    return dato


def ids(resultado, clave):
    return [r["id"] for r in resultado[clave]]


class ValidarSondaTest(unittest.TestCase):
    def test_sonda_valida_no_da_errores(self):
        self.assertEqual(decidir_ruta.validar_sonda(sonda()), [])

    def test_exige_todas_las_caracteristicas(self):
        dato = sonda()
        del dato["caracteristicas"]["shadow_dom"]
        errores = decidir_ruta.validar_sonda(dato)
        self.assertTrue(any("shadow_dom" in e for e in errores))

    def test_caracteristica_no_booleana_es_error(self):
        dato = sonda()
        dato["caracteristicas"]["fetch"] = "si"
        self.assertTrue(decidir_ruta.validar_sonda(dato))

    def test_recolector_sin_lan_es_incoherente(self):
        dato = sonda(red="archivo", origen="recolector")
        self.assertTrue(any("recolector" in e for e in decidir_ruta.validar_sonda(dato)))

    def test_user_agent_sin_kindle_exige_confirmacion(self):
        dato = sonda(user_agent="Mozilla/5.0 Chrome/120")
        self.assertTrue(decidir_ruta.validar_sonda(dato))
        dato["confirmacion_usuario"] = True
        self.assertEqual(decidir_ruta.validar_sonda(dato), [])

    def test_pantalla_y_fecha_se_validan(self):
        dato = sonda(recibido_utc="ayer")
        dato["pantalla"]["ancho"] = 0
        errores = decidir_ruta.validar_sonda(dato)
        self.assertTrue(any("recibido_utc" in e for e in errores))
        self.assertTrue(any("ancho" in e for e in errores))

    def test_no_objeto_es_error(self):
        self.assertTrue(decidir_ruta.validar_sonda([]))


class EvaluarRutasTest(unittest.TestCase):
    def test_navegador_moderno_habilita_todas_las_rutas_con_lan(self):
        activas = decidir_ruta.CARACTERISTICAS
        resultado = decidir_ruta.evaluar_rutas(sonda(activas=activas))
        self.assertEqual(ids(resultado, "viables"),
                         ["A_WEB_DIRECTA", "B_WEB_ADAPTADA", "C_RENDER_REMOTO", "D_KOREADER_SYNC"])
        self.assertEqual(resultado["descartadas"], [])

    def test_solo_es5_descarta_a_y_mantiene_b_y_c(self):
        resultado = decidir_ruta.evaluar_rutas(sonda(activas=ES5_CON_APOYOS))
        self.assertIn("A_WEB_DIRECTA", ids(resultado, "descartadas"))
        self.assertIn("B_WEB_ADAPTADA", ids(resultado, "viables"))
        self.assertIn("C_RENDER_REMOTO", ids(resultado, "viables"))

    def test_motivo_de_descarte_lista_lo_que_falta(self):
        resultado = decidir_ruta.evaluar_rutas(sonda(activas=ES5_CON_APOYOS))
        motivo = next(r["motivo"] for r in resultado["descartadas"] if r["id"] == "A_WEB_DIRECTA")
        self.assertIn("modulos_es", motivo)
        self.assertIn("custom_elements", motivo)

    def test_sin_mutation_observer_se_descarta_b(self):
        activas = [c for c in ES5_CON_APOYOS if c != "mutation_observer"]
        resultado = decidir_ruta.evaluar_rutas(sonda(activas=activas))
        self.assertIn("B_WEB_ADAPTADA", ids(resultado, "descartadas"))

    def test_sin_medir_lan_la_ruta_c_no_es_evaluable(self):
        resultado = decidir_ruta.evaluar_rutas(sonda(red="archivo", activas=ES5_CON_APOYOS))
        self.assertIn("C_RENDER_REMOTO", ids(resultado, "no_evaluables"))
        self.assertNotIn("C_RENDER_REMOTO", ids(resultado, "viables"))

    def test_respaldo_siempre_viable_y_no_cumple_objetivo(self):
        resultado = decidir_ruta.evaluar_rutas(sonda(red="archivo"))
        respaldo = next(r for r in resultado["viables"] if r["id"] == decidir_ruta.RUTA_DE_RESPALDO)
        self.assertEqual(respaldo["cumple_objetivo"], "no")

    def test_chroot_siempre_es_no_evaluable(self):
        resultado = decidir_ruta.evaluar_rutas(sonda())
        self.assertIn("E_LINUX_CHROOT", ids(resultado, "no_evaluables"))

    def test_cumple_objetivo_por_ruta(self):
        resultado = decidir_ruta.evaluar_rutas(sonda(activas=decidir_ruta.CARACTERISTICAS))
        niveles = {r["id"]: r["cumple_objetivo"] for r in resultado["viables"]}
        self.assertEqual(niveles, {"A_WEB_DIRECTA": "si", "B_WEB_ADAPTADA": "parcial",
                                   "C_RENDER_REMOTO": "remoto", "D_KOREADER_SYNC": "no"})

    def test_sonda_invalida_lanza_error(self):
        with self.assertRaises(ValueError):
            decidir_ruta.evaluar_rutas({"hito": "M1"})


class LineaDeComandosTest(unittest.TestCase):
    def ejecutar(self, argumentos):
        salida, errores = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(errores):
            codigo = decidir_ruta.main(argumentos)
        return codigo, salida.getvalue(), errores.getvalue()

    def test_salida_json(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "m1.json"
            ruta.write_text(json.dumps(sonda(activas=ES5_CON_APOYOS)), encoding="utf-8")
            codigo, salida, _ = self.ejecutar([str(ruta), "--json"])
        self.assertEqual(codigo, 0)
        self.assertIn("B_WEB_ADAPTADA", ids(json.loads(salida), "viables"))

    def test_salida_legible_avisa_si_solo_queda_el_respaldo(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "m1.json"
            ruta.write_text(json.dumps(sonda(red="archivo")), encoding="utf-8")
            codigo, salida, _ = self.ejecutar([str(ruta)])
        self.assertEqual(codigo, 0)
        self.assertIn("AVISO", salida)

    def test_fichero_ausente_devuelve_2(self):
        codigo, _, errores = self.ejecutar(["/no/existe.json"])
        self.assertEqual(codigo, 2)
        self.assertIn("error", errores)

    def test_json_roto_devuelve_2(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "m1.json"
            ruta.write_text("{no es json", encoding="utf-8")
            codigo, _, _ = self.ejecutar([str(ruta)])
        self.assertEqual(codigo, 2)


if __name__ == "__main__":
    unittest.main()
