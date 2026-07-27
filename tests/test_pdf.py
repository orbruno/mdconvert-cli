"""Tests for the Mermaid boundary in PDF conversion."""

from __future__ import annotations

import re
import subprocess
import sys
import types
from pathlib import Path
from urllib.parse import unquote, urlparse

import click
import pytest

import mdconvert_cli.mermaid as mermaid
from mdconvert_cli.converters.pdf import convert_to_pdf


def _install_fake_weasyprint(
    monkeypatch: pytest.MonkeyPatch,
    html_class: type,
) -> None:
    module = types.ModuleType("weasyprint")

    class FakeCSS:
        def __init__(self, filename: str) -> None:
            self.filename = filename

    module.HTML = html_class
    module.CSS = FakeCSS
    monkeypatch.setitem(sys.modules, "weasyprint", module)


def _fake_renderer(
    calls: list[list[str]],
    *,
    fail_on: int | None = None,
):
    def run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        del kwargs
        calls.append(command)
        if fail_on == len(calls):
            raise subprocess.CalledProcessError(
                1,
                command,
                stderr="Diagram syntax is invalid",
            )

        output_path = Path(command[command.index("--output") + 1])
        output_path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg">'
            '<text x="0" y="12">Diagram</text></svg>',
            encoding="utf-8",
        )
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    return run


def _temporary_image_path(html: str) -> Path:
    match = re.search(r'src="(file:[^"]+diagram-\d+\.(?:svg|png))"', html)
    assert match is not None
    return Path(unquote(urlparse(match.group(1)).path))


def test_pdf_keeps_temp_image_alive_and_preserves_source_base_url(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source_directory = tmp_path / "source directory with spaces"
    assets = source_directory / "assets"
    assets.mkdir(parents=True)
    (assets / "existing.png").write_bytes(b"existing")
    source = source_directory / "document with spaces.md"
    source.write_text(
        """# Document

![Existing](assets/existing.png)

```mermaid
graph TD
  A-->B
```
""",
        encoding="utf-8",
    )
    output = source_directory / "output with spaces.pdf"
    observed: dict[str, object] = {}

    class TrackingHTML:
        def __init__(self, *, string: str, base_url: str) -> None:
            observed["html"] = string
            observed["base_url"] = base_url

        def write_pdf(self, target: str, *, stylesheets: list[object]) -> None:
            del stylesheets
            image_path = _temporary_image_path(str(observed["html"]))
            observed["temporary_image"] = image_path
            assert image_path.is_file()
            assert 'src="assets/existing.png"' in str(observed["html"])
            Path(target).write_bytes(b"%PDF-1.7\n")

    calls: list[list[str]] = []
    _install_fake_weasyprint(monkeypatch, TrackingHTML)
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(mermaid.subprocess, "run", _fake_renderer(calls))

    convert_to_pdf(str(source), str(output))

    assert output.read_bytes() == b"%PDF-1.7\n"
    assert observed["base_url"] == str(source_directory.absolute())
    temporary_image = observed["temporary_image"]
    assert isinstance(temporary_image, Path)
    assert not temporary_image.exists()


def test_pdf_without_mermaid_never_discovers_renderer(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / "plain.md"
    source.write_text("# Plain\n\nNo diagram.\n", encoding="utf-8")
    output = tmp_path / "plain.pdf"

    class PlainHTML:
        def __init__(self, *, string: str, base_url: str) -> None:
            assert "No diagram." in string
            assert base_url == str(tmp_path.absolute())

        def write_pdf(self, target: str, *, stylesheets: list[object]) -> None:
            del stylesheets
            Path(target).write_bytes(b"%PDF-1.7\n")

    _install_fake_weasyprint(monkeypatch, PlainHTML)

    def fail_discovery(name: str) -> str:
        del name
        pytest.fail("shutil.which must not run for a no-Mermaid document")

    monkeypatch.setattr(mermaid.shutil, "which", fail_discovery)

    convert_to_pdf(str(source), str(output))

    assert output.is_file()


def test_disabled_mermaid_reaches_markdown_as_source_code(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / "disabled.md"
    source.write_text(
        "```mermaid\ngraph TD\n  A-->B\n```\n",
        encoding="utf-8",
    )
    output = tmp_path / "disabled.pdf"
    observed_html: list[str] = []

    class DisabledHTML:
        def __init__(self, *, string: str, base_url: str) -> None:
            del base_url
            observed_html.append(string)

        def write_pdf(self, target: str, *, stylesheets: list[object]) -> None:
            del stylesheets
            Path(target).write_bytes(b"%PDF-1.7\n")

    _install_fake_weasyprint(monkeypatch, DisabledHTML)
    monkeypatch.setattr(
        mermaid.shutil,
        "which",
        lambda name: pytest.fail("mmdc discovery must be disabled"),
    )

    convert_to_pdf(str(source), str(output), mermaid_enabled=False)

    assert 'class="codehilite"' in observed_html[0]
    assert "--&gt;" in observed_html[0]
    assert "Mermaid diagram" not in observed_html[0]
    assert "file:" not in observed_html[0]


def test_invalid_second_diagram_preserves_existing_output(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / "invalid.md"
    source.write_text(
        """```mermaid
graph TD
  A-->B
```
```mermaid
invalid source
```
""",
        encoding="utf-8",
    )
    output = tmp_path / "existing.pdf"
    original = b"existing PDF content"
    output.write_bytes(original)

    class UnexpectedHTML:
        def __init__(self, *, string: str, base_url: str) -> None:
            del string, base_url
            pytest.fail("WeasyPrint must not start after Mermaid failure")

    calls: list[list[str]] = []
    _install_fake_weasyprint(monkeypatch, UnexpectedHTML)
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(
        mermaid.subprocess,
        "run",
        _fake_renderer(calls, fail_on=2),
    )

    with pytest.raises(click.ClickException, match=r"diagram 2.*syntax is invalid"):
        convert_to_pdf(str(source), str(output))

    assert output.read_bytes() == original
    temporary_directories = {
        Path(command[command.index("--input") + 1]).parent for command in calls
    }
    assert all(not directory.exists() for directory in temporary_directories)


def test_weasyprint_failure_is_not_relabelled_and_cleans_temp_image(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / "diagram.md"
    source.write_text(
        "```mermaid\ngraph TD\n  A-->B\n```\n",
        encoding="utf-8",
    )
    output = tmp_path / "diagram.pdf"
    observed: dict[str, Path] = {}

    class FailingHTML:
        def __init__(self, *, string: str, base_url: str) -> None:
            del base_url
            observed["image"] = _temporary_image_path(string)

        def write_pdf(self, target: str, *, stylesheets: list[object]) -> None:
            del target, stylesheets
            assert observed["image"].exists()
            raise OSError("write failed")

    calls: list[list[str]] = []
    _install_fake_weasyprint(monkeypatch, FailingHTML)
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(mermaid.subprocess, "run", _fake_renderer(calls))

    with pytest.raises(click.ClickException, match="Failed to write PDF: write failed"):
        convert_to_pdf(str(source), str(output))

    assert not observed["image"].exists()
