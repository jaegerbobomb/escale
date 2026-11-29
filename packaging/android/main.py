"""Entry point of the app built by ``flet build apk`` (S013).

``flet build`` packages this folder; Escale's own packages come from the workspace
(``[tool.flet.dev_packages]`` in ``pyproject.toml``) and ``assets`` links to the UI's.
"""

import os
from pathlib import Path

import flet as ft

from escale_flet.app import main

# Which build this is (commit, CI run), written by CI next to this file; shown in the
# preferences so that two test APKs can be told apart.
_build = Path(__file__).with_name("build-info.txt")
if _build.exists():
    os.environ.setdefault("ESCALE_BUILD", _build.read_text().strip())

ft.run(main, assets_dir="assets")
