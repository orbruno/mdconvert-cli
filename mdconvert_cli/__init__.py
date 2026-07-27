"""
mdconvert-cli: Convert Markdown files to PDF or DOCX

A simple CLI tool to convert Markdown files to various document formats.
"""
import math
from pathlib import Path

import click


FORMAT_MAP = {".pdf": "pdf", ".docx": "docx"}


def _detect_format(output_file: str | None) -> str:
    """Detect output format from file extension, defaulting to PDF."""
    if not output_file:
        return "pdf"

    ext = Path(output_file).suffix.lower()
    if ext in FORMAT_MAP:
        return FORMAT_MAP[ext]

    click.echo(
        click.style(f"Warning: Unknown extension '{ext}', defaulting to PDF", fg="yellow")
    )
    return "pdf"


def _validate_mermaid_scale(
    context: click.Context,
    parameter: click.Parameter,
    value: float | None,
) -> float | None:
    """Reject non-finite scale values before invoking a converter."""
    del context, parameter
    if value is not None and not math.isfinite(value):
        raise click.BadParameter("must be a finite number greater than zero")
    return value


@click.command()
@click.argument("input_file", type=click.Path(exists=True, readable=True))
@click.argument("output_file", type=click.Path(writable=True), required=False)
@click.option(
    "--format",
    "-f",
    "output_format",
    type=click.Choice(["pdf", "docx"], case_sensitive=False),
    help="Output format (auto-detected from output file extension if not specified)",
)
@click.option(
    "--css",
    "-c",
    type=click.Path(exists=True),
    help="Path to custom CSS file (PDF only)",
)
@click.option(
    "--mermaid/--no-mermaid",
    "mermaid_enabled",
    default=True,
    show_default=True,
    help="Automatically render fenced Mermaid diagrams (PDF only).",
)
@click.option(
    "--mermaid-format",
    type=click.Choice(["svg", "png"], case_sensitive=False),
    default="svg",
    show_default=True,
    help="Image format for rendered Mermaid diagrams (PDF only).",
)
@click.option(
    "--mermaid-config",
    type=click.Path(
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
        resolve_path=True,
    ),
    metavar="PATH",
    help="Path to a Mermaid JSON configuration file (PDF only).",
)
@click.option(
    "--mermaid-scale",
    type=click.FloatRange(min=0, min_open=True),
    callback=_validate_mermaid_scale,
    metavar="FLOAT",
    help="Positive Puppeteer scale factor, most relevant for PNG (PDF only).",
)
def main(
    input_file: str,
    output_file: str | None,
    output_format: str | None,
    css: str | None,
    mermaid_enabled: bool,
    mermaid_format: str,
    mermaid_config: str | None,
    mermaid_scale: float | None,
) -> None:
    """
    Convert a Markdown file to PDF or DOCX.

    INPUT_FILE: Path to the markdown file to convert.

    OUTPUT_FILE: Path to the output file. If not provided, defaults to input filename
    with appropriate extension (.pdf or .docx).

    Examples:

    \b
    # Auto-detect format from extension
    mdconvert README.md output.docx
    mdconvert README.md output.pdf

    \b
    # Explicit format specification
    mdconvert README.md -f docx
    mdconvert README.md -f pdf --css custom.css

    \b
    # Configure or disable Mermaid rendering for PDF
    md2pdf diagram.md --mermaid-format png --mermaid-scale 2
    md2pdf diagram.md --no-mermaid

    \b
    # Backward compatible (defaults to PDF)
    md2pdf README.md
    """
    if not output_format:
        output_format = _detect_format(output_file)

    output_format = output_format.lower()

    if not output_file:
        output_file = str(Path(input_file).with_suffix(f".{output_format}"))

    if css and output_format != "pdf":
        click.echo(
            click.style(
                "Warning: --css option is only applicable for PDF output, ignoring",
                fg="yellow"
            )
        )

    if output_format == "pdf":
        from .converters.pdf import convert_to_pdf

        convert_to_pdf(
            input_file,
            output_file,
            css,
            mermaid_enabled=mermaid_enabled,
            mermaid_format=mermaid_format.lower(),
            mermaid_config=mermaid_config,
            mermaid_scale=mermaid_scale,
        )
    elif output_format == "docx":
        from .converters.docx import convert_to_docx

        mermaid_options_used = (
            not mermaid_enabled
            or mermaid_format.lower() != "svg"
            or mermaid_config is not None
            or mermaid_scale is not None
        )
        if mermaid_options_used:
            click.echo(
                click.style(
                    "Warning: Mermaid options are only applicable for PDF output, "
                    "ignoring",
                    fg="yellow",
                )
            )
        convert_to_docx(input_file, output_file)
    else:
        raise click.ClickException(f"Unsupported format '{output_format}'")


if __name__ == "__main__":
    main()
