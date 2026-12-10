# Reproduce the bounded gateway research
Download the [encoded archive](https://github.com/MikhailSergeev369/sijil-ietf/blob/fb27b63e354354e8caa76f01340501890604194f/reproductions/shared-gateway-2026-12-10/reproduction.zip.b64) using GitHub Raw.
Decode: `base64 -d reproduction.zip.b64 > reproduction.zip`.
SHA-256 of decoded ZIP: `60a817b6f9f9f2d76a19b7b47e580a1cb722e91b9c9ab7291393b47c5c95f181`.
Unzip and enter aee-public; verify `sha256sum -c MANIFEST.sha256`.
Use Python 3 with cryptography; see README and retained environment files.
Run `python aee-v8/audit.py`, then `(cd aee-v9 && python check.py)`, `(cd aee-v10 && python run.py)`, `(cd final && python run.py)`.
The local rerun on 10 December returned 45/45 regression, 18/18 alternative, 10/10 V9, 6/6 V10, 6/6 V11. These are overlapping comparisons, not unique cases. No new network run. No full AEE conformance or external independent reproduction.
The archive excludes the private reply draft and Python caches. It retains synthetic test records and endpoint-derived transport values; these do not establish interface-level observation.
