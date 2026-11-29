"""Entry point of the app built by ``flet build apk`` (S013).

``flet build`` packages this folder; Escale's own packages come from the workspace
(``[tool.flet.dev_packages]`` in ``pyproject.toml``) and ``assets`` links to the UI's.
"""

import flet as ft

from escale_flet.app import main

ft.run(main, assets_dir="assets")
