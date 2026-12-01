# Bitácora de hitos

## M0 — Línea base
- Hecho: [medido, 2026-11-30] Ejecutadas 13 pruebas Python y 7 pruebas Node.
- Observado: [medido, 2026-11-30] Ambas suites pasaron; el verificador marcó M0 `CUMPLIDO`.
- Sigue: completar M1 con datos capturados desde el Kindle, no desde un navegador de escritorio.

## M1 — Preparación de la medición
- Hecho: [medido, 2026-11-30] Añadido el recolector LAN con token, PNG gris y captura de UA desde la cabecera HTTP; la sonda expone las 16 claves del contrato.
- Observado: [medido, 2026-11-30] Pasaron 17 pruebas Python del repositorio, 8 Node y 67 pruebas de `Plan` (1 omitida); los tests herméticos verifican el contrato, el 403 sin escritura y el enlace local.
- Sigue: el usuario debe abrir la URL del recolector en el Kindle y enviar la medición. No se ha medido el dispositivo.
- Hecho: [medido, 2026-12-01] Añadido fallback explícito de DPR estimado (`1`, marcado con `dpr_estimado: true`) y diagnóstico HTTP detallado en el terminal del recolector.
- Observado: [medido, 2026-12-01] Una prueba hermética confirma que el contrato rechaza un DPR ausente; la sonda ahora envía un valor de respaldo identificado como estimación. No hay evidencia de que esta fuera la causa del rechazo en el Kindle.
- Sigue: reiniciar el recolector actualizado, volver a enviar desde el Kindle y revisar la respuesta/terminal. M1 permanece pendiente hasta que el recolector guarde una medición real válida.
- Hecho: [medido, 2026-12-01] Cambiada la entrada para usar una URL corta y una cookie de sesión `HttpOnly`; ya no hace falta escribir ni mostrar el token en el Kindle.
- Observado: [medido, 2026-12-01] La prueba hermética confirma que la página recibe la cookie sin incluir el token en el HTML y que el recolector acepta informes autenticados por cookie. No se ha repetido aún en el Kindle.
- Sigue: reiniciar `tools/recolector.py`, abrir la URL corta y enviar otra vez desde el Kindle; verificar el resultado real antes de avanzar M1.

### Salida del verificador — primer intento de M1
El primer intento falló porque la prueba de rechazo de IP usaba una dirección que Python clasificó como privada y el servidor intentó enlazarla. Se corrigió el caso de prueba y se restringieron las direcciones aceptadas a loopback y rangos IPv4 privados RFC1918.

```text
M0  Línea base: suite en verde         FALLIDO
      - fallan las pruebas de la suite de Python
      - OSError: [Errno 49] Can't assign requested address
      - Ran 17 tests in 2.036s
      - FAILED (errors=1)
M1  Medición en el Kindle              BLOQUEADO
M2  Decisión de ruta                   BLOQUEADO
M3  Readest arranca en el Kindle       BLOQUEADO
M4  Abre un libro y navega             BLOQUEADO
M5  Rendimiento dentro de umbrales     BLOQUEADO
M6  Entrega reproducible               BLOQUEADO

Siguiente: M0 — Línea base: suite en verde
```

### Salida del verificador — M1 preparado

```text
M0  Línea base: suite en verde         CUMPLIDO
M1  Medición en el Kindle              PENDIENTE
      - falta evidencias/m1-sonda.json
M2  Decisión de ruta                   BLOQUEADO
M3  Readest arranca en el Kindle       BLOQUEADO
M4  Abre un libro y navega             BLOQUEADO
M5  Rendimiento dentro de umbrales     BLOQUEADO
M6  Entrega reproducible              BLOQUEADO

Siguiente: M1 — Medición en el Kindle
```

## M1 — Medición recibida y evaluada
- Hecho: [medido, 2026-12-01 09:51:51 UTC] El recolector guardó `m1-sonda.json` desde el Kindle; el verificador marcó M1 `CUMPLIDO`.
- Observado: [medido, 2026-12-01] 5/16 características disponibles; pantalla 1072 × 1448, DPR nativo 1.7964; `rendimiento_img_ms` nulo. Rutas: `C_RENDER_REMOTO` y `D_KOREADER_SYNC` viables; `A_WEB_DIRECTA` y `B_WEB_ADAPTADA` descartadas; `E_LINUX_CHROOT` no evaluable.
- Sigue: M2 exige que el usuario elija la ruta y fije/acepte los umbrales; la propuesta recomienda C sin aprobación.

## M2 — Propuesta pendiente de decisión humana
- Hecho: [supuesto, 2026-12-01] Preparada `m2-decision.propuesta.json`, recomendando C con el alcance y valores iniciales del plan, aún no aprobados.
- Observado: [medido, 2026-12-01] La evaluación de `decidir_ruta.py` no ofrece una ruta local viable; C es remota y D no ejecuta Readest.
- Sigue: el usuario decide la ruta, confirma si acepta sus limitaciones y fija los cuatro umbrales en `evidencias/m2-decision.json`.
