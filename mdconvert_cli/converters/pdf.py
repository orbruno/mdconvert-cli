"""PDF converter using WeasyPrint."""
import click
import markdown
import os
import sys

# Fix for macOS to find Homebrew-installed libraries (pango, glib, etc.)
if sys.platform == "darwin":
    # Common paths for Homebrew on Apple Silicon and Intel
    library_paths = [
        "/opt/homebrew/lib",  # Apple Silicon
        "/usr/local/lib",     # Intel
    ]

    current_path = os.environ.get("DYLD_FALLBACK_LIBRARY_PATH", "")
    new_paths = []
    for path in library_paths:
        if os.path.exists(path) and path not in current_path:
            new_paths.append(path)

    if new_paths:
        os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = ":".join(new_paths) + ":" + current_path

# Import WeasyPrint after setting up environment
try:
    from weasyprint import HTML, CSS
except OSError as e:
    print(f"Error loading WeasyPrint dependencies: {e}", file=sys.stderr)
    if sys.platform == "darwin":
        print("Tip: Ensure you have pango installed: 'brew install pango'", file=sys.stderr)
    sys.exit(1)


def convert_to_pdf(input_file, output_file, css_file=None):
    """
    Convert a Markdown file to PDF.

    Args:
        input_file: Path to the markdown file to convert
        output_file: Path to the output PDF file
        css_file: Optional path to custom CSS file
    """
    click.echo(f"Converting {input_file} to {output_file}...")

    try:
        # Read markdown content
        with open(input_file, "r", encoding="utf-8") as f:
            md_content = f.read()

        # Convert to HTML
        html_content = markdown.markdown(
            md_content,
            extensions=["tables", "fenced_code", "codehilite", "toc", "sane_lists"]
        )

        # Apply CSS
        styles = []
        if css_file:
            styles.append(CSS(filename=css_file))
        else:
            # Load default CSS from styles directory
            styles_dir = os.path.join(os.path.dirname(__file__), "..", "styles")
            default_css = os.path.join(styles_dir, "default.css")
            if os.path.exists(default_css):
                styles.append(CSS(filename=default_css))

        # Generate PDF
        # We wrap the content in a basic HTML structure to ensure proper rendering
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

        # Base URL is important for resolving relative image paths
        HTML(string=full_html, base_url=os.path.dirname(os.path.abspath(input_file))).write_pdf(
            output_file,
            stylesheets=styles
        )

        click.echo(click.style(f"Successfully created {output_file}", fg="green"))

    except Exception as e:
        click.echo(click.style(f"Error: {e}", fg="red"), err=True)
        raise click.Abort()
