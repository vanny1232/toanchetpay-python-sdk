# Installation

Requires Python 3.10 or later. In this directory run:

```sh
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
python -m pip install .
# Optional QR images:
python -m pip install ".[qr]"
python -m unittest discover -s tests -v
```

See README.md for configuration and payment examples.
