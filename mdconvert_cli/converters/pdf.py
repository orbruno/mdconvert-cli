"""PDF converter using WeasyPrint."""
import os
import sys
from pathlib import Path

import click
import markdown

from ..mermaid import MermaidRenderError, render_mermaid_blocks


def _setup_macos_library_paths() -> None:
    """Configure dynamic library paths for Homebrew on macOS.

    WeasyPrint depends on pango/glib which are installed via Homebrew.
    macOS doesn't search Homebrew lib paths by default, so we add them
    to DYLD_FALLBACK_LIBRARY_PATH before importing WeasyPrint.
    """
    if sys.platform != "darwin":
        return

    library_paths = [
        "/opt/homebrew/lib",  # Apple Silicon
        "/usr/local/lib",     # Intel
    ]
    current_path = os.environ.get("DYLD_FALLBACK_LIBRARY_PATH", "")
    new_paths = [p for p in library_paths if os.path.exists(p) and p not in current_path]

    if new_paths:
        os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = ":".join(new_paths) + ":" + current_path


def convert_to_pdf(
    input_file: str,
    output_file: str,
    css_file: str | None = None,
    *,
    mermaid_enabled: bool = True,
    mermaid_format: str = "svg",
    mermaid_config: str | None = None,
    mermaid_scale: float | None = None,
) -> None:
    """
    Convert a Markdown file to PDF.

    Args:
        input_file: Path to the markdown file to convert
        output_file: Path to the output PDF file
        css_file: Optional path to custom CSS file
        mermaid_enabled: Whether Mermaid fences should be rendered
        mermaid_format: Mermaid image format (svg or png)
        mermaid_config: Optional Mermaid JSON configuration path
        mermaid_scale: Optional positive Puppeteer scale factor

    Raises:
        click.ClickException: If conversion fails due to missing dependencies or I/O errors.
    """
    _setup_macos_library_paths()

    try:
        from weasyprint import HTML, CSS
    except OSError as e:
        msg = f"Failed to load WeasyPrint dependencies: {e}"
        if sys.platform == "darwin":
            msg += "\nTip: Ensure you have pango installed: 'brew install pango'"
        raise click.ClickException(msg)

    click.echo(f"Converting {input_file} to {output_file}...")

    input_path = Path(input_file)
    md_content = input_path.read_text(encoding="utf-8")

    styles = []
    if css_file:
        styles.append(CSS(filename=css_file))
    else:
        default_css = Path(__file__).parent.parent / "styles" / "default.css"
        if default_css.exists():
            styles.append(CSS(filename=str(default_css)))

    try:
        with render_mermaid_blocks(
            md_content,
            enabled=mermaid_enabled,
            output_format=mermaid_format,
            config_file=mermaid_config,
            scale=mermaid_scale,
        ) as processed_markdown:
            html_content = markdown.markdown(
                processed_markdown,
                extensions=["tables", "fenced_code", "codehilite", "toc", "sane_lists"],
            )

            full_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="utf-8">
            </head>
            <body>
                {html_content}
            </body>
            </html>
            """

            # base_url resolves relative images from the source Markdown.
            HTML(
                string=full_html,
                base_url=str(input_path.parent.absolute()),
            ).write_pdf(output_file, stylesheets=styles)
    except MermaidRenderError as error:
        raise click.ClickException(str(error)) from error
    except OSError as e:
        raise click.ClickException(f"Failed to write PDF: {e}")

    click.echo(click.style(f"Successfully created {output_file}", fg="green"))
