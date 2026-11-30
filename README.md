# Readest Kindle

El objetivo del proyecto es conseguir ejecutar la aplicación **Readest en un
Kindle Paperwhite**. Ese es el resultado esperado; todavía no está conseguido
ni hay una solución de ejecución implementada en este repositorio.

El estado actual es preparatorio: hay un manifiesto de una descarga fijada y un
verificador local de SHA-256. La investigación anterior consideró KOReader y
su sincronización con Readest como alternativa temporal, pero esa opción no
equivale a ejecutar Readest en el Kindle. El repositorio todavía no ejecuta
Readest, no instala KOReader ni accede al dispositivo conectado.

El siguiente trabajo es identificar una vía técnica viable para ejecutar la
aplicación real en el Kindle y validar primero un prototipo mínimo en el
dispositivo. No se debe presentar la sincronización con KOReader como objetivo
cumplido.

## Requisitos

- Python 3.9 o posterior.
- No requiere paquetes externos.

## Verificar los archivos preparados

Desde la raíz del proyecto:

```sh
python3 verificar_manifest.py
```

El comando lee `preparacion/manifest.json` y comprueba que cada archivo
referenciado existe dentro de la carpeta de preparación y coincide con el
SHA-256 fijado. Se puede indicar otro manifiesto:

```sh
python3 verificar_manifest.py ruta/al/manifest.json
```

El manifiesto registra el nombre relativo, versión, URL oficial y hash
esperado. Los archivos descargados se mantienen fuera del control de versiones;
descarga únicamente desde la URL oficial fijada y verifica el hash antes de
usarlos.

### Formato del manifiesto

Cada elemento de `files` debe incluir `name` y `sha256`:

```json
{
  "files": [
    {
      "name": "descargas/paquete.zip",
      "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    }
  ]
}
```

`name` es una ruta relativa al directorio donde reside el manifiesto.
El verificador rechaza archivos ausentes, enlaces simbólicos y rutas que
resuelvan fuera de ese directorio. `sha256` debe ser hexadecimal en minúsculas
de 64 caracteres. Campos como `version` y `url` son informativos: no se usan
para descargar ni autenticar el archivo.

Una coincidencia de hash confirma que los bytes coinciden con el valor del
manifiesto. Por sí sola no certifica que un archivo sea seguro ni sustituye la
revisión de su origen y de las instrucciones oficiales vigentes.

## Estructura actual

- `verificar_manifest.py`: verificador local y su interfaz de línea de comandos.
- `preparacion/manifest.json`: versión y hash fijados del paquete de preparación.
- `preparacion/descargas/`: destino local de descargas; se excluye de Git.
- `tests/`: pruebas unitarias con la biblioteca estándar de Python.
- `plan-de-accion.md`: plan específico del dispositivo, conservado solo en la
  copia local y excluido de Git.

## Criterio de éxito

El objetivo solo se considerará alcanzado cuando la aplicación Readest (o una
adaptación real de su aplicación) arranque y permita leer en el Kindle. Instalar
KOReader, sincronizar progreso o verificar paquetes son tareas auxiliares, no
un sustituto de ese resultado.

## Tests

Ejecuta la suite estándar de Python:

```sh
python3 -m unittest discover -s tests -v
```

Los tests cubren varios archivos, hashes válidos e inválidos, archivos
ausentes, manifiestos vacíos o mal formados, rutas que salen del directorio de
preparación y resultados de la CLI.

## Límites de seguridad y alcance

- El verificador actual no monta, lee ni modifica la unidad del Kindle.
- No automatiza el jailbreak, el relleno de almacenamiento, cambios de
  firmware, instalaciones ni ajustes de red. Cualquier preparación o prueba
  futura en el dispositivo requiere confirmar primero compatibilidad y seguir
  las guías oficiales vigentes.
- Comprueba la compatibilidad del modelo y firmware y sigue las guías oficiales
  actuales antes de cualquier operación manual.
- Los datos del manifiesto describen un dispositivo objetivo; no implican que
  el dispositivo haya sido modificado.

## Referencias oficiales

- [Guía WinterBreak2 de KindleModding](https://kindlemodding.org/jailbreaking/WinterBreak2/)
- [Prevención de actualizaciones de KindleModding](https://kindlemodding.org/jailbreaking/prevent-auto-update/)
- [Instalación de KOReader con KPM](https://kindlemodding.org/jailbreaking/whats-next/getting-koreader/)
- [Sincronización de Readest con KOReader](https://github.com/readest/readest/wiki/Sync-with-Koreader-devices)
- [Release de WinterBreak2 v1.1.0](https://github.com/KindleModding/Winterbreak2/releases/tag/v1.1.0)
