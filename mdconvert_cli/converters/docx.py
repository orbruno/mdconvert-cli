"""DOCX converter using pypandoc."""
import click
import sys


def convert_to_docx(input_file, output_file):
    """
    Convert a Markdown file to DOCX.

    Args:
        input_file: Path to the markdown file to convert
        output_file: Path to the output DOCX file
    """
    click.echo(f"Converting {input_file} to {output_file}...")

    try:
        import pypandoc
    except ImportError:
        click.echo(
            click.style(
                "Error: pypandoc is not installed. Install it with: uv add pypandoc",
                fg="red"
            ),
            err=True
        )
        sys.exit(1)

    # Check if pandoc binary is available
    try:
        pypandoc.get_pandoc_version()
    except OSError:
        click.echo(
            click.style(
                "Error: Pandoc is not installed. Install it with: brew install pandoc",
                fg="red"
            ),
            err=True
        )
        sys.exit(1)

    try:
        # Convert markdown to DOCX using pypandoc
        pypandoc.convert_file(
            input_file,
            'docx',
            outputfile=output_file,
            extra_args=[
                '--standalone',
                '--toc',  # Include table of contents
                '--syntax-highlighting=tango'  # Syntax highlighting style
            ]
        )

        click.echo(click.style(f"Successfully created {output_file}", fg="green"))

    except Exception as e:
        click.echo(click.style(f"Error: {e}", fg="red"), err=True)
        raise click.Abort()
