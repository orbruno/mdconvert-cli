# mdconvert-cli

A simple CLI tool to convert Markdown files to PDF or DOCX formats.

## Features

- **Multiple Output Formats**: Convert to PDF or DOCX
- **Markdown Support**: Tables, fenced code blocks, syntax highlighting, and TOC
- **Custom CSS**: Apply custom styling to PDF output
- **Default Styling**: Clean, readable default stylesheet for PDFs
- **Auto-detection**: Automatically detects output format from file extension
- **Backward Compatible**: `md2pdf` command still works for PDF conversion

## Installation

### Prerequisites

For **PDF** conversion:
```bash
# macOS
brew install pango

# Linux (Debian/Ubuntu)
sudo apt-get install libpango-1.0-0 libpangoft2-1.0-0
```

For **DOCX** conversion:
```bash
# macOS
brew install pandoc

# Linux (Debian/Ubuntu)
sudo apt-get install pandoc
```

### Local Installation (for development or project-specific use)

```bash
git clone https://github.com/yourusername/mdconvert-cli.git
cd mdconvert-cli
uv sync
```

### Global Installation (recommended)

To install `mdconvert-cli` globally so you can run it from any directory:

```bash
cd mdconvert-cli
uv tool install .
```

## Usage

### Basic Usage

```bash
# Convert to PDF (auto-detected from extension)
mdconvert README.md output.pdf

# Convert to DOCX (auto-detected from extension)
mdconvert README.md output.docx

# Explicit format specification
mdconvert README.md -f pdf
mdconvert README.md -f docx

# Default output (input filename with .pdf extension)
mdconvert README.md
```

### PDF-Specific Options

```bash
# Custom CSS for PDF styling
mdconvert README.md output.pdf --css custom.css
mdconvert README.md -f pdf -c custom.css
```

### Backward Compatibility

The original `md2pdf` command is still available and defaults to PDF output:

```bash
md2pdf README.md              # Creates README.pdf
md2pdf README.md output.pdf   # Creates output.pdf
md2pdf README.md --css custom.css
```

### Local Usage (after `uv sync`)

From the `mdconvert-cli` directory:

```bash
uv run mdconvert input.md output.pdf
uv run mdconvert input.md output.docx
```

### Global Usage (after `uv tool install`)

From any directory:

```bash
mdconvert input.md output.pdf
mdconvert input.md output.docx
```

## Command-Line Options

- `input_file`: Path to the markdown file to convert (required)
- `output_file`: Path to the output file (optional, defaults to input name with appropriate extension)
- `--format`, `-f`: Output format: `pdf` or `docx` (auto-detected from output file extension)
- `--css`, `-c`: Path to custom CSS file for PDF styling (PDF only)

## Examples

```bash
# Convert to PDF with default styling
mdconvert document.md

# Convert to DOCX
mdconvert document.md report.docx

# Convert to PDF with custom styling
mdconvert document.md styled.pdf --css mystyle.css

# Explicit format (ignores output filename extension)
mdconvert document.md output.txt -f pdf
```

## Output Formats

### PDF
- Uses `weasyprint` for conversion
- Supports custom CSS styling
- Includes default clean styling
- Preserves markdown formatting including code blocks, tables, and images

### DOCX
- Uses `pypandoc` (Pandoc wrapper) for conversion
- Includes table of contents
- Syntax highlighting in code blocks
- Compatible with Microsoft Word and LibreOffice

## Dependencies

- **Core**: click, markdown
- **PDF**: weasyprint (requires pango system library)
- **DOCX**: pypandoc (requires pandoc system binary)

## Supported Markdown Extensions

- Tables
- Fenced code blocks
- Code syntax highlighting
- Table of contents
- Sane lists (improved list handling)

## Project Structure

```
mdconvert-cli/
├── md2pdf_cli/
│   ├── __init__.py           # Main CLI interface
│   ├── converters/
│   │   ├── __init__.py
│   │   ├── pdf.py            # PDF conversion logic
│   │   └── docx.py           # DOCX conversion logic
│   └── styles/
│       └── default.css       # Default PDF stylesheet
├── pyproject.toml
└── README.md
```

## Troubleshooting

### PDF Conversion Issues

If you encounter errors with PDF conversion on macOS:
```bash
brew install pango
```

On Linux:
```bash
sudo apt-get install libpango-1.0-0 libpangoft2-1.0-0
```

### DOCX Conversion Issues

If pypandoc reports Pandoc is not installed:
```bash
# macOS
brew install pandoc

# Linux
sudo apt-get install pandoc
```

## Version History

- **v0.2.0**: Added DOCX support, refactored code structure, renamed to mdconvert-cli
- **v0.1.0**: Initial release with PDF support (md2pdf-cli)
