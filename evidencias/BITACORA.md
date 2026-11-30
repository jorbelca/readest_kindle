# Bitácora de hitos

## M0 — Línea base
- Hecho: [medido, 2026-11-30] Ejecutadas 13 pruebas Python y 7 pruebas Node.
- Observado: [medido, 2026-11-30] Ambas suites pasaron; el verificador marcó M0 `CUMPLIDO`.
- Sigue: completar M1 con datos capturados desde el Kindle, no desde un navegador de escritorio.

## M1 — Preparación de la medición
- Hecho: [medido, 2026-11-30] Añadido el recolector LAN con token, PNG gris y captura de UA desde la cabecera HTTP; la sonda expone las 16 claves del contrato.
- Observado: [medido, 2026-11-30] Pasaron 17 pruebas Python del repositorio, 8 Node y 67 pruebas de `Plan` (1 omitida); los tests herméticos verifican el contrato, el 403 sin escritura y el enlace local.
- Sigue: el usuario debe abrir la URL del recolector en el Kindle y enviar la medición. No se ha medido el dispositivo.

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
