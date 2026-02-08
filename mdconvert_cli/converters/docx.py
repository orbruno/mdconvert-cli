"""DOCX converter using pypandoc."""
import click


def convert_to_docx(input_file: str, output_file: str) -> None:
    """
    Convert a Markdown file to DOCX.

    Args:
        input_file: Path to the markdown file to convert
        output_file: Path to the output DOCX file

    Raises:
        click.ClickException: If pypandoc or pandoc is not available, or conversion fails.
    """
    try:
        import pypandoc
    except ImportError:
        raise click.ClickException(
            "pypandoc is not installed. Install it with: uv add pypandoc"
        )

    try:
        pypandoc.get_pandoc_version()
    except OSError:
        raise click.ClickException(
            "Pandoc is not installed. Install it with: brew install pandoc"
        )

    click.echo(f"Converting {input_file} to {output_file}...")

    try:
        pypandoc.convert_file(
            input_file,
            'docx',
            outputfile=output_file,
            extra_args=[
                '--standalone',
                '--toc',
                '--syntax-highlighting=tango'
            ]
        )
    except (OSError, RuntimeError) as e:
        raise click.ClickException(f"DOCX conversion failed: {e}")

    click.echo(click.style(f"Successfully created {output_file}", fg="green"))
