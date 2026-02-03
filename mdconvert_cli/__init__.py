"""
mdconvert-cli: Convert Markdown files to PDF or DOCX

A simple CLI tool to convert Markdown files to various document formats.
"""
import click
import os
import sys


@click.command()
@click.argument("input_file", type=click.Path(exists=True, readable=True))
@click.argument("output_file", type=click.Path(writable=True), required=False)
@click.option(
    "--format", "-f",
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
    format: str | None,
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
    # Auto-detect format from output extension if not specified
    if not format:
        if output_file:
            ext = os.path.splitext(output_file)[1].lower()
            if ext == ".docx":
                format = "docx"
            elif ext == ".pdf":
                format = "pdf"
            else:
                # Default to PDF for unknown extensions
                format = "pdf"
                click.echo(
                    click.style(
                        f"Warning: Unknown extension '{ext}', defaulting to PDF",
                        fg="yellow"
                    )
                )
        else:
            # Default to PDF if no output file specified
            format = "pdf"

    # Normalize format to lowercase
    format = format.lower()

    # Generate default output filename if not provided
    if not output_file:
        base_name = os.path.splitext(input_file)[0]
        output_file = f"{base_name}.{format}"

    # Validate CSS option (only for PDF)
    if css and format != "pdf":
        click.echo(
            click.style(
                "Warning: --css option is only applicable for PDF output, ignoring",
                fg="yellow"
            )
        )

    # Route to appropriate converter
    try:
        if format == "pdf":
            from .converters.pdf import convert_to_pdf
            convert_to_pdf(input_file, output_file, css)
        elif format == "docx":
            from .converters.docx import convert_to_docx
            convert_to_docx(input_file, output_file)
        else:
            click.echo(
                click.style(f"Error: Unsupported format '{format}'", fg="red"),
                err=True
            )
            sys.exit(1)
    except Exception as e:
        # Errors are already handled in converter modules
        sys.exit(1)


if __name__ == "__main__":
    main()
