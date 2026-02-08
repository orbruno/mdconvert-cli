"""
mdconvert-cli: Convert Markdown files to PDF or DOCX

A simple CLI tool to convert Markdown files to various document formats.
"""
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


@click.command()
@click.argument("input_file", type=click.Path(exists=True, readable=True))
@click.argument("output_file", type=click.Path(writable=True), required=False)
@click.option(
    "--format", "-f", "output_format",
    type=click.Choice(["pdf", "docx"], case_sensitive=False),
    help="Output format (auto-detected from output file extension if not specified)"
)
@click.option(
    "--css", "-c",
    type=click.Path(exists=True),
    help="Path to custom CSS file (PDF only)"
)
def main(
    input_file: str,
    output_file: str | None,
    output_format: str | None,
    css: str | None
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
        convert_to_pdf(input_file, output_file, css)
    elif output_format == "docx":
        from .converters.docx import convert_to_docx
        convert_to_docx(input_file, output_file)
    else:
        raise click.ClickException(f"Unsupported format '{output_format}'")


if __name__ == "__main__":
    main()
