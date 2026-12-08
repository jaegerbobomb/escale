"""S026a — where the barcode reader is required (CI), its absence fails instead of
skipping the tests that use it."""

from __future__ import annotations

import os
import shutil

import pytest

from escale_core.barcodes import zbar_reader, zxing_reader


@pytest.mark.skipif(not os.environ.get("ESCALE_REQUIRE_BARCODES"), reason="not required here")
def test_the_barcode_reader_is_installed() -> None:
    assert zxing_reader() is not None, "uv sync --extra barcodes"
    assert shutil.which("pdftoppm") is not None, "apt install poppler-utils"
    assert zbar_reader() is not None, "the phone's decoder (S026b): apt install libzbar0"


def test_without_zxing_cpp_there_is_no_reader(monkeypatch: pytest.MonkeyPatch) -> None:
    import importlib.util

    real = importlib.util.find_spec
    monkeypatch.setattr(
        importlib.util, "find_spec", lambda name, *a: None if name == "zxingcpp" else real(name)
    )
    assert zxing_reader() is None
