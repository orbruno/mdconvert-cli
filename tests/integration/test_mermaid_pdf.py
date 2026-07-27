"""Local integration test for Mermaid and WeasyPrint."""

from __future__ import annotations

import base64
import shutil
import subprocess
from pathlib import Path

import pytest

from mdconvert_cli.converters.pdf import convert_to_pdf


MMDC = shutil.which("mmdc")

pytestmark = pytest.mark.skipif(
    MMDC is None,
    reason="Local Mermaid CLI is not available",
)


def test_real_multiple_mermaid_pdf_with_relative_image_and_spaces(
    tmp_path: Path,
) -> None:
    working_directory = tmp_path / "input and output with spaces"
    assets = working_directory / "assets"
    assets.mkdir(parents=True)
    pixel_png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwC"
        "AAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
    )
    (assets / "pixel.png").write_bytes(pixel_png)

    source = working_directory / "multiple diagrams.md"
    source.write_text(
        """# Integration marker

Existing relative image:

![Pixel](assets/pixel.png)

```mermaid
flowchart LR
  Alpha[Alpha] --> Beta[Beta]
```

Between diagrams.

```mermaid
sequenceDiagram
  participant Left
  participant Right
  Left->>Right: Message
```
""",
        encoding="utf-8",
    )
    output = working_directory / "multiple diagrams.pdf"

    convert_to_pdf(str(source), str(output))

    assert output.read_bytes().startswith(b"%PDF-")
    assert output.stat().st_size > 1_000

    pdftotext = shutil.which("pdftotext")
    if pdftotext is not None:
        result = subprocess.run(
            [pdftotext, str(output), "-"],
            check=True,
            capture_output=True,
            text=True,
            shell=False,
        )
        assert "Integration marker" in result.stdout
        assert "Between diagrams." in result.stdout
        assert "Alpha" in result.stdout
        assert "Beta" in result.stdout
        assert "flowchart LR" not in result.stdout
        assert "sequenceDiagram" not in result.stdout
