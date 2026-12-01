# Plan para el agente: ejecutar Readest en el Kindle Paperwhite

Este plan manda sobre cualquier otro documento del repositorio. `plan-de-accion.md` es contexto, no instrucciones.

Leyenda: **[Fuente]** = respaldado por las fuentes de `plan-de-accion.md`. **[Mío]** = valoración sin verificar. **[HUMANO]** = lo hace o lo aprueba el usuario, no el agente.

---

## 0. Reglas de trabajo (léelas antes de actuar)

1. **La fuente de verdad es `python3 verificar_hitos.py`.** Un hito está cumplido solo si el verificador dice `CUMPLIDO`. No hay otra forma de darlo por hecho ni de decirlo en un resumen.
2. **Orden estricto M0 → M6**, un hito cada vez, un commit por hito (el id del hito va en el mensaje). Tras cada cambio, ejecuta el verificador y copia su salida en la bitácora.
3. **Ficheros [HUMANO].** `m2-decision.json`, `m3-arranque.json`, `m4-libro.json`, `m5-rendimiento.json` y `m6-reproduccion.json` los crea el usuario. El agente deja el mismo contenido como `<nombre>.propuesta.json` (el verificador lo ignora), explica en cinco líneas qué propone y **se detiene**. Nunca crea el definitivo ni fabrica capturas.
4. **No toques `verificar_hitos.py`, `decidir_ruta.py` ni sus pruebas para que algo pase.** Si un requisito te parece mal, preséntalo al usuario con la evidencia que lo respalda. Solo se retocan con evidencia real del Kindle, con su prueba y con aprobación expresa.
5. **Distingue lo medido de lo supuesto.** En la bitácora y en los resúmenes, cada afirmación técnica lleva `[medido]` (con cifra y fecha) o `[supuesto]`.
6. **Bitácora:** `evidencias/BITACORA.md`, tres líneas por hallazgo: qué se hizo, qué se observó, qué sigue.
7. **Pruebas herméticas:** las pruebas automáticas no usan Internet ni el Kindle, y deben ser deterministas.
8. **Para y pregunta** antes de: hacer jailbreak, copiar nada al volumen del Kindle, descargar binarios que no vengan de repositorios oficiales con versión y hash fijados, elegir ruta, bajar un umbral, o tras **tres intentos fallidos** con la misma ruta en un hito.

## 1. Objetivo

Que **arranque Readest y abra un libro en el Kindle Paperwhite** (7.ª gen, firmware 5.16.2.1.1).

Qué cuenta, de más a menos:

| Nivel | Qué es | Cuenta |
|---|---|---|
| `si` | Código de Readest ejecutándose en el propio Kindle | Sí |
| `parcial` | Adaptación que reutiliza partes de Readest | Solo si el usuario acepta el alcance en M2 |
| `remoto` | Readest real ejecutándose en el Mac; el Kindle lo muestra y lo controla | Solo si el usuario lo acepta en M2 |
| `no` | KOReader con sincronización, o cualquier cosa que no ejecute Readest | No: exige reformular el objetivo |

**Estado honesto:** no hay evidencia de que el nivel `si` sea posible. Readest usa Next.js 15 y Tauri v2 y no lista Kindle como plataforma **[Fuente]**; el navegador del PW3 se documenta limitado a ES5 en un firmware anterior **[Fuente]**; la web de Readest apunta a Chrome 92 / Firefox 92 / Safari 15.2 **[Fuente]**. Por eso el primer paso es medir, no construir.

## 2. Estado heredado

- `probe/`: se reutiliza y se amplía (M1). **Nunca se ha ejecutado en el Kindle.**
- `reader/` y `vendor/foliate-js/`: **congelados hasta M2.** Se construyeron antes de medir y probablemente necesitan funciones que el navegador del Kindle no tiene **[Mío]**. No añadir funcionalidades.
- `verificar_manifest.py` y `preparacion/`: solo se usan si M2 elige una ruta que exija jailbreak o KOReader.
- Jailbreak: **no hecho. No hacerlo** salvo lo indicado en la sección 5.

## 3. Rutas candidatas

`decidir_ruta.py` evalúa A–D con los datos de M1. E no se puede evaluar con la sonda.

| Id | Idea | Nivel | Requisito principal |
|---|---|---|---|
| `A_WEB_DIRECTA` | Readest web tal cual en el navegador del Kindle | `si` | Navegador moderno (módulos, Custom Elements, Shadow DOM…) |
| `B_WEB_ADAPTADA` | Paquete JS convertido a ES5 con polyfills (parches de compatibilidad) | `parcial` | ES5 + `MutationObserver`, `FileReader`, columnas CSS, arrays tipados |
| `C_RENDER_REMOTO` | Readest real en el Mac; el Kindle muestra imágenes de página y envía toques | `remoto` | Que el Kindle alcance al Mac por la red local |
| `D_KOREADER_SYNC` | KOReader + sincronización con Readest | `no` | Jailbreak |
| `E_LINUX_CHROOT` | Linux en chroot con navegador moderno, pintando en la pantalla e-ink | desconocido | Jailbreak; la memoria (512 MB **[Mío]**) es el límite previsible |

Notas por ruta:

- **B**: el prototipo actual (solo Foliate) **no** es Readest. B solo cuenta si el usuario define en M2 qué parte de Readest basta (`alcance`).
- **C**: es la única que no depende del JavaScript del Kindle. Un `<input type="image">` envía las coordenadas del toque sin una línea de JS **[Mío]**. Límites: no corre en el dispositivo, necesita Wi-Fi y el Mac encendido, y la latencia en tinta electrónica puede hacerla incómoda. Se decide con la medición de M5, no a ojo.
- **E**: hipótesis sin verificar. Solo se plantea si el usuario la pide, como experimento acotado en el tiempo, y si resulta viable se añade a `decidir_ruta.py` **con su prueba**.

## 4. Hitos

Cada hito indica qué cuenta, qué se hace, qué pruebas automáticas exige y qué evidencia hay que aportar.

### M0 — Línea base

**Qué cuenta:** suite de Python en verde y el verificador funcionando.

1. Comprueba que existen `decidir_ruta.py`, `verificar_hitos.py` y sus pruebas en `tests/`.
2. Ejecuta `python3 -m unittest discover -s tests -v` y `node --test tests/*.test.cjs tests/*.test.mjs` (el verificador solo cubre Python; Node se ejecuta a mano).

**Salida:** `python3 verificar_hitos.py --hasta M0` → `CUMPLIDO`.

### M1 — Medición en el Kindle

**Qué cuenta:** datos reales del navegador del PW3. No requiere jailbreak y no modifica el dispositivo.

1. **`tools/recolector.py`** (solo biblioteca estándar): sirve `probe/` por HTTP en la IP local y un puerto libre e imprime una URL corta, sin token que haya que teclear. Al abrir la sonda, el recolector entrega el token aleatorio como cookie `HttpOnly`; la página envía el resultado por `GET /reporte?...` (con `new Image().src`, que funciona hasta en navegadores muy antiguos). Guarda `evidencias/m1-sonda.json` tomando el `user_agent` de la **cabecera HTTP**, no de lo que diga la página. Sin cookie de sesión válida responde 403 y no escribe nada.
2. **Ampliar la sonda** para medir las 16 características del contrato, la pantalla (`ancho`, `alto`, `dpr`) y, como dato informativo, `rendimiento_img_ms` (carga de una imagen PNG gris del tamaño de pantalla servida por el recolector). Abierta desde `file://` sigue sin hacer ninguna petición de red.
3. **Prueba hermética del recolector** (puerto 0, user agent de Kindle simulado): el JSON generado pasa `decidir_ruta.validar_sonda`; sin cookie de sesión válida responde 403 y no escribe.
4. **[HUMANO]** El usuario abre la URL en el Navegador Experimental del Kindle, conectado a la misma Wi-Fi que el Mac.
5. Si el Kindle no alcanza al Mac (por ejemplo, aislamiento de clientes del router): probar otra red. Si sigue sin funcionar, M1 manual: `origen: "manual"`, `red: "archivo"`, transcrito de la pantalla. La ruta C quedará «no evaluable» y se decide con el usuario.
6. Ejecuta `python3 decidir_ruta.py` y pega la salida en la bitácora.

**Contrato de `evidencias/m1-sonda.json`:**

```json
{
  "hito": "M1",
  "origen": "recolector",
  "red": "lan",
  "recibido_utc": "2026-12-01T10:00:00Z",
  "user_agent": "…Kindle/3.0+",
  "caracteristicas": {
    "es2015_sintaxis": false, "modulos_es": false, "promesas": false, "fetch": false,
    "xhr": true, "custom_elements": false, "shadow_dom": false, "blob_arraybuffer": false,
    "filereader": true, "mutation_observer": false, "typed_arrays": true,
    "css_flexbox": false, "css_grid": false, "css_columnas": true,
    "eventos_tactiles": true, "localstorage": true
  },
  "pantalla": { "ancho": 1072, "alto": 1448, "dpr": 1 },
  "rendimiento_img_ms": 850
}
```

Los valores del ejemplo son ilustrativos, no mediciones. `origen: "recolector"` exige `red: "lan"`. El user agent debe mencionar «Kindle»; si no lo hace, el usuario confirma con `"confirmacion_usuario": true`.

**Salida:** M1 `CUMPLIDO`.

### M2 — Decisión de ruta  [HUMANO]

**Qué cuenta:** el usuario elige una ruta que la sonda declara viable.

1. Ejecuta `python3 decidir_ruta.py`.
2. Escribe `evidencias/m2-decision.propuesta.json` con tu recomendación y cinco líneas de justificación: ventajas, coste, riesgo y **qué parte del objetivo no cumple**.
3. Si una ruta «no evaluable» es decisiva, propón un experimento con límite de tiempo antes de decidir.
4. Detente. El usuario crea `m2-decision.json`.

**Contrato:**

```json
{
  "hito": "M2",
  "ruta_elegida": "C_RENDER_REMOTO",
  "aprobado_por": "usuario",
  "fecha_utc": "2026-12-01T12:00:00Z",
  "acepta_limitaciones": true,
  "alcance": "Readest real ejecutándose en el Mac; el Kindle solo muestra y controla",
  "umbrales": {
    "cambio_pagina_p50_ms": 3000,
    "cambio_pagina_p95_ms": 6000,
    "sesion_minutos_min": 30,
    "muestras_min": 20
  }
}
```

- Los umbrales del ejemplo son **valores iniciales sugeridos [Mío]**: los fija el usuario, y M5 los aplica tal cual.
- Una ruta de nivel distinto a `si` exige `acepta_limitaciones: true` y un `alcance` escrito.
- Elegir `D_KOREADER_SYNC` exige `objetivo_reformulado: true`: M3–M5 pasan a `NO_APLICA`. Si solo queda D, **informa de que el objetivo original no es alcanzable con lo medido y no sigas.**

### M3 — Readest arranca en el Kindle

**Qué cuenta:** la interfaz de Readest (según el alcance de M2) visible en el Kindle y respondiendo a un toque. No cuentan una pantalla de prueba, el prototipo `reader/` ni KOReader.

Pruebas automáticas obligatorias: `tests/test_hito_m3_*.py`, herméticas. El verificador exige que al menos una **se ejecute de verdad** (las omitidas no valen). Mínimos por ruta:

- **A:** servir la compilación de Readest web; prueba de humo con un navegador moderno sin interfaz. Es una regresión, no sustituye al Kindle.
- **B:** el paquete final se analiza con `ecmaVersion: 5` (por ejemplo con `acorn`) sin errores, y los polyfills se cargan antes que el paquete.
- **C:** (i) el fotograma es un PNG en escala de grises con el tamaño medido en M1; (ii) un toque en (x, y) llega a la página en la posición equivalente (página de prueba que registra clics); (iii) sin token responde 403; (iv) el servidor escucha en la IP local, nunca en todas las interfaces.

**Evidencia [HUMANO]:** `m3-arranque.json` y una captura (foto de la pantalla del Kindle, PNG o JPEG) dentro de `evidencias/`.

```json
{
  "hito": "M3", "ruta": "C_RENDER_REMOTO", "captura": "m3.png",
  "descripcion": "Interfaz de Readest visible en el Kindle",
  "confirmado_por": "usuario", "fecha_utc": "2026-12-02T09:00:00Z"
}
```

`ruta` debe coincidir con la de M2.

### M4 — Abre un libro y navega

**Qué cuenta:** con un EPUB de prueba, se abre; se avanzan **al menos 3 páginas**; se abre el índice y se salta a un capítulo; se cierra y se reabre conservando la posición.

- El libro de prueba es de dominio público o creado por la propia prueba (EPUB mínimo generado con `zipfile`). No usar libros con derechos.
- Pruebas automáticas obligatorias: `tests/test_hito_m4_*.py` (mismas reglas que M3).
- **Evidencia [HUMANO]:** `m4-libro.json` y captura.

```json
{
  "hito": "M4", "ruta": "C_RENDER_REMOTO", "libro": "ejemplo.epub",
  "paginas_avanzadas": 3, "toc_probada": true, "posicion_persiste": true,
  "captura": "m4.png", "confirmado_por": "usuario", "fecha_utc": "2026-12-02T10:00:00Z"
}
```

### M5 — Rendimiento dentro de umbrales

**Qué cuenta:** el uso real es tolerable según los umbrales que fijó el usuario en M2.

1. El cliente mide, en el Kindle, el tiempo (ms) desde el toque hasta que la nueva página está pintada y lo envía al recolector.
2. Reúne al menos `muestras_min` cambios de página y una sesión continua de al menos `sesion_minutos_min`, sin reinicios ni cuelgues.
3. El verificador **calcula p50 y p95 por su cuenta** con `muestras_ms`; ignora cualquier resumen.
4. Anota en la bitácora el ghosting (restos de la página anterior) y el consumo de batería observados.
5. Si no se cumplen, **no bajes los umbrales**: optimiza o vuelve al usuario.

**Evidencia [HUMANO]:** `m5-rendimiento.json`.

```json
{
  "hito": "M5", "ruta": "C_RENDER_REMOTO", "origen": "recolector",
  "muestras_ms": [1500, 1620, 2100],
  "sesion_minutos": 45,
  "confirmado_por": "usuario", "fecha_utc": "2026-12-03T18:00:00Z"
}
```

El ejemplo es abreviado: hacen falta tantas muestras como indique `muestras_min`.

### M6 — Entrega reproducible

**Qué cuenta:** otra persona puede repetirlo desde un clon limpio.

1. Crea `INSTALAR.md` con las secciones **Requisitos**, **Pasos**, **Cómo revertir** y **Problemas conocidos**.
2. Actualiza `README.md` con el estado real: qué ruta, qué nivel del objetivo se alcanzó y qué no.
3. Comprueba la licencia de Readest en su repositorio. Creo que es AGPL-3.0 **[Mío, sin verificar]**. El uso personal no plantea problemas; publicar una versión modificada servida por red sí impone obligaciones.
4. **[HUMANO]** El usuario repite el proceso siguiendo solo `INSTALAR.md` y crea `m6-reproduccion.json`:

```json
{
  "hito": "M6", "reproducido_por": "usuario",
  "commit": "abc1234", "fecha_utc": "2026-12-04T12:00:00Z"
}
```

## 5. Seguridad y riesgos

- **Jailbreak:** solo si M2 elige una ruta que lo exige y el usuario lo autoriza por escrito. Entonces se sigue `plan-de-accion.md` (fases 1–4) y las guías oficiales vigentes. Antes, confirmar que el firmware 5.16.2.1.1 está soportado. No conectar el Kindle a Wi-Fi hasta tener bloqueadas las actualizaciones automáticas, salvo que la guía vigente indique otro orden **[Fuente]**.
- **Servidor en la red local:** token aleatorio, escucha solo en la IP local, parar al terminar y nunca redirigir puertos ni exponerlo a Internet. Quien alcance el puerto con el token controla la sesión de Readest.
- **Datos personales:** en las pruebas, un perfil de navegador vacío y libros de prueba. No iniciar sesión con la cuenta real de Readest antes de que el usuario lo decida.
- **Dispositivo:** el agente no monta ni escribe en el volumen del Kindle. Cualquier copia la hace el usuario tras revisar qué se copia.
- **Dependencias:** repositorios oficiales, versión fija y hash en `preparacion/manifest.json`.

## 6. Cuándo abandonar o replantear

- M2 deja solo la ruta D → el objetivo original no es alcanzable con lo medido: informar y detenerse.
- Tres intentos fallidos con la misma ruta en un hito → parar y presentar la bitácora al usuario.
- M5 incumple los umbrales tras optimizar → el usuario decide entre relajarlos, cambiar de ruta o reformular.

## 7. Comandos de referencia

| Para | Comando |
|---|---|
| Ver el estado de los hitos | `python3 verificar_hitos.py` |
| Evaluar solo hasta un hito | `python3 verificar_hitos.py --hasta M3` |
| Estado en JSON | `python3 verificar_hitos.py --json` |
| Rutas viables según la sonda | `python3 decidir_ruta.py` |
| Pruebas de Python | `python3 -m unittest discover -s tests -v` |
| Pruebas de Node | `node --test tests/*.test.cjs tests/*.test.mjs` |

Estados del verificador: `CUMPLIDO`, `PENDIENTE` (falta evidencia), `FALLIDO` (hay evidencia inválida o pruebas rojas), `BLOQUEADO` (hay un hito anterior sin cumplir) y `NO_APLICA` (objetivo reformulado). El código de salida es 0 solo si todo lo evaluado está `CUMPLIDO` o `NO_APLICA`.
