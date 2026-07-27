"""Tests for the command-line interface."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner

from mdconvert_cli import main
from mdconvert_cli.converters import docx, pdf


def _source_file(tmp_path: Path) -> Path:
    source = tmp_path / "input file.md"
    source.write_text("# Document\n", encoding="utf-8")
    return source


def test_help_documents_mermaid_options_and_svg_default() -> None:
    result = CliRunner().invoke(main, ["--help"])

    assert result.exit_code == 0
    assert "--no-mermaid" in result.output
    assert "--mermaid-format [svg|png]" in result.output
    assert "--mermaid-config" in result.output
    assert "--mermaid-scale FLOAT" in result.output
    assert "default: svg" in result.output


def test_pdf_defaults_preserve_compatible_call_and_enable_mermaid(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = _source_file(tmp_path)
    output = tmp_path / "output file.pdf"
    received: dict[str, object] = {}

    def convert(
        input_file: str,
        output_file: str,
        css_file: str | None,
        **kwargs: object,
    ) -> None:
        received.update(
            input_file=input_file,
            output_file=output_file,
            css_file=css_file,
            **kwargs,
        )

    monkeypatch.setattr(pdf, "convert_to_pdf", convert)

    result = CliRunner().invoke(main, [str(source), str(output)])

    assert result.exit_code == 0
    assert received == {
        "input_file": str(source),
        "output_file": str(output),
        "css_file": None,
        "mermaid_enabled": True,
        "mermaid_format": "svg",
        "mermaid_config": None,
        "mermaid_scale": None,
    }


def test_pdf_forwards_css_and_all_mermaid_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = _source_file(tmp_path)
    output = tmp_path / "output file.pdf"
    css = tmp_path / "style file.css"
    css.write_text("body { color: black; }", encoding="utf-8")
    config = tmp_path / "mermaid config.json"
    config.write_text('{"theme": "neutral"}', encoding="utf-8")
    received: dict[str, object] = {}

    def convert(
        input_file: str,
        output_file: str,
        css_file: str | None,
        **kwargs: object,
    ) -> None:
        received.update(
            input_file=input_file,
            output_file=output_file,
            css_file=css_file,
            **kwargs,
        )

    monkeypatch.setattr(pdf, "convert_to_pdf", convert)

    result = CliRunner().invoke(
        main,
        [
            str(source),
            str(output),
            "-c",
            str(css),
            "--no-mermaid",
            "--mermaid-format",
            "PNG",
            "--mermaid-config",
            str(config),
            "--mermaid-scale",
            "2.5",
        ],
    )

    assert result.exit_code == 0
    assert received["css_file"] == str(css)
    assert received["mermaid_enabled"] is False
    assert received["mermaid_format"] == "png"
    assert received["mermaid_config"] == str(config.resolve())
    assert received["mermaid_scale"] == 2.5


@pytest.mark.parametrize(
    ("scale", "message"),
    [
        ("0", "not in the range x>0"),
        ("-0.5", "not in the range x>0"),
        ("nan", "must be a finite number greater than zero"),
        ("inf", "must be a finite number greater than zero"),
    ],
)
def test_cli_rejects_invalid_scale(
    tmp_path: Path,
    scale: str,
    message: str,
) -> None:
    source = _source_file(tmp_path)

    result = CliRunner().invoke(
        main,
        [str(source), "--mermaid-scale", scale],
    )

    assert result.exit_code == 2
    assert message in result.output


def test_docx_ignores_explicit_mermaid_options_with_warning(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = _source_file(tmp_path)
    output = tmp_path / "output.docx"
    received: list[tuple[str, str]] = []
    monkeypatch.setattr(
        docx,
        "convert_to_docx",
        lambda input_file, output_file: received.append((input_file, output_file)),
    )

    result = CliRunner().invoke(
        main,
        [str(source), str(output), "--no-mermaid"],
    )

    assert result.exit_code == 0
    assert "Mermaid options are only applicable for PDF output" in result.output
    assert received == [(str(source), str(output))]


def test_default_output_name_and_explicit_pdf_format_remain_compatible(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = _source_file(tmp_path)
    received: list[tuple[str, str, str | None]] = []
    monkeypatch.setattr(
        pdf,
        "convert_to_pdf",
        lambda input_file, output_file, css_file, **kwargs: received.append(
            (input_file, output_file, css_file)
        ),
    )

    result = CliRunner().invoke(main, [str(source), "-f", "pdf"])

    assert result.exit_code == 0
    assert received == [(str(source), str(source.with_suffix(".pdf")), None)]
