# Readest Kindle

### Bringing Readest to the Kindle Paperwhite

This project explores how to run the **Readest application on a Kindle
Paperwhite**. That is the goal—not simply installing KOReader or syncing reading
progress with Readest.

> **Status: early prototype.** The repository now includes a first EPUB reader
> using the same Foliate engine embedded by Readest. It is not the full Readest
> application and has not been validated on Kindle hardware.

## Why test the browser first?

Readest's upstream web app targets Chrome 92, Firefox 92, and Safari 15.2.
Community documentation for a PW3 running firmware 5.12.3 reports a much older
browser with JavaScript limited to ES5. That report does **not** cover the
target device's firmware (5.16.2.1.1), so the actual browser capabilities need
to be measured before choosing an implementation path. The current reader
engine also requires JavaScript modules, Custom Elements, Shadow DOM, and
`Blob.arrayBuffer()`.

## EPUB reader prototype

The prototype uses the `readest/foliate-js` revision embedded by Readest, pinned
as a Git submodule. It currently opens EPUB files, provides previous/next and
table-of-contents navigation, and stores the reading position in browser
`localStorage` for that file.

Foliate is distributed under the MIT license; its upstream license and
copyright notice are retained in the submodule.

Clone with the submodule and serve the project over HTTP:

```sh
git clone --recurse-submodules https://github.com/jorbelca/readest_kindle.git
cd readest_kindle
python3 -m http.server 8000
```

Open `http://localhost:8000/reader/` and choose an EPUB. The engine is served
locally; the prototype does not upload the book. Kindle compatibility remains
unverified. Use the browser probe below to check the required runtime APIs on
the target device before treating this as a Kindle-ready application.

The KOReader integration is a possible interim workaround, but it does not run
the Readest application and does not meet this project's goal.

## Kindle browser probe

The probe checks the 16 browser features used by the M1 route evaluator,
displays screen dimensions, and lets you test touch input and whether
`localStorage` survives reopening the page. Opened from `file://`, it makes no
network requests. When served by the local collector, it sends a report only
after you press the measurement button. If the browser does not expose
`devicePixelRatio`, the report uses `1` as an explicit estimate and marks
`pantalla.dpr_estimado` as `true`; it does not present that fallback as a
device measurement.

1. Copy `probe/kindle-readest-probe.html` and `probe/feature-detection.js`
   together to the Kindle's USB storage root.
2. Open the Experimental Browser and visit:

   ```text
   file:///mnt/us/kindle-readest-probe.html
   ```

3. Record the user agent and feature results. Save the test marker, close and
   reopen the page, then check whether the marker remains.

Opening a local HTML file is documented by the community for the PW3, but this
probe has not yet been validated on firmware 5.16.2.1.1. It measures the
browser; it does not prove that Readest will run there. The standalone
JavaScript file must be copied beside the HTML file.

To collect the probe over the same Wi-Fi network as the Kindle, run:

```sh
python3 tools/recolector.py
```

Open the short URL printed by the collector on the Kindle and tap **Medir y
enviar resultado**. No token needs to be typed: the server sets a session
cookie automatically, and the report/image requests use it in the background.
The default port is 8000; if it is already occupied, use
`python3 tools/recolector.py --port 8001`.
The server binds to a private LAN address, writes
`evidencias/m1-sonda.json` only for a valid token and report, and stops with
Ctrl-C. It does not expose a port to the internet. This Kindle measurement is
the remaining manual part of milestone M1.

## Download integrity checker

The checker verifies local files against the SHA-256 values in
`preparacion/manifest.json`. From the repository root, run:

```sh
python3 verificar_manifest.py
```

To check a different manifest:

```sh
python3 verificar_manifest.py path/to/manifest.json
```

Each entry in `files` must contain a `name` relative to the manifest directory
and a lowercase, 64-character hexadecimal `sha256` digest:

```json
{
  "files": [
    {
      "name": "descargas/package.zip",
      "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    }
  ]
}
```

The checker rejects missing files, symbolic links, paths that resolve outside
the preparation directory, and mismatched hashes. Metadata such as `version`
and `url` is informational; the checker does not download files or authenticate
their source. A matching hash confirms only that the file matches the pinned
value—it does not establish that the file is safe.

## Development

Requirements:

- Python 3.9 or later
- Node.js with the built-in `node:test` runner

Run the test suites:

```sh
python3 -m unittest discover -s tests -v
node --test tests/*.test.cjs tests/*.test.mjs
```

The Python tests cover manifest verification and CLI behavior. The Node tests
cover progress persistence and browser feature detection using simulated
environments. Actual Kindle compatibility must be checked on the device.

## Repository layout

| Path | Purpose |
| --- | --- |
| `probe/` | Offline browser compatibility probe |
| `reader/` | EPUB reader prototype and progress persistence |
| `vendor/foliate-js/` | Pinned Foliate engine submodule used by Readest |
| `tools/recolector.py` | Token-protected local M1 probe collector |
| `verificar_manifest.py` | Local SHA-256 manifest checker |
| `preparacion/manifest.json` | Pinned preparation metadata |
| `preparacion/descargas/` | Local downloads, excluded from Git |
| `tests/` | Python and Node tests |
| `plan-de-accion.md` | Device-specific plan, kept locally and excluded from Git |

## Safety and scope

- The checker does not mount, read, or modify Kindle storage.
- The probe does not jailbreak the device, change firmware, install software, or
  access the network.
- Any device preparation or installation must be checked against current
  compatibility information and official instructions first.
- The device details in the manifest identify a target configuration; they do
  not mean the Kindle has been modified.

## References

- [Readest upstream browser targets](https://github.com/readest/readest/blob/main/apps/readest-app/package.json)
- [Community PW3 browser investigation](https://github.com/martin-at-ipal/kindle-web-tools)
- [WinterBreak2 guide](https://kindlemodding.org/jailbreaking/WinterBreak2/)
- [Preventing automatic Kindle updates](https://kindlemodding.org/jailbreaking/prevent-auto-update/)
- [Installing KOReader with KPM](https://kindlemodding.org/jailbreaking/whats-next/getting-koreader/)
- [Readest and KOReader synchronization](https://github.com/readest/readest/wiki/Sync-with-Koreader-devices)
- [WinterBreak2 v1.1.0 release](https://github.com/KindleModding/Winterbreak2/releases/tag/v1.1.0)
