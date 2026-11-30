# Readest Kindle

Utilidades pequeñas para preparar y verificar, desde el ordenador, algunos
archivos que podrían usarse al configurar KOReader en un Kindle y sincronizar
su progreso de lectura con Readest.

El proyecto está en una fase inicial: por ahora incluye un manifiesto con una
versión fijada de WinterBreak2 y un verificador local de SHA-256. No ejecuta un
jailbreak, no instala KOReader ni accede al Kindle conectado.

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

Una coincidencia de hash confirma que los bytes coinciden con el valor del
manifiesto. Por sí sola no certifica que un archivo sea seguro ni sustituye la
revisión de su origen y de las instrucciones oficiales vigentes.

## Tests

Ejecuta la suite estándar de Python:

```sh
python3 -m unittest discover -s tests -v
```

Los tests cubren hashes válidos e inválidos, archivos ausentes, manifiestos
vacíos o mal formados y rutas que salen del directorio de preparación.

## Límites de seguridad y alcance

- No conectes el programa a la unidad del Kindle ni ejecutes archivos en el
  dispositivo desde aquí.
- No automatiza el jailbreak, el relleno de almacenamiento, cambios de
  firmware, instalaciones ni ajustes de red.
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
