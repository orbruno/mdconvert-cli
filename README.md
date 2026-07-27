# mdconvert-cli

`mdconvert-cli` converts Markdown files to PDF or DOCX. PDF conversion supports local automatic rendering of fenced Mermaid diagrams while preserving the established `mdconvert` and `md2pdf` commands.

Current version: 0.3.0
Author: Orlando Bruno

## Features

- PDF output through Python-Markdown and WeasyPrint.
- DOCX output through Pandoc.
- Automatic output-format detection.
- Custom CSS for PDF.
- Tables, fenced code, syntax highlighting, table of contents, and sane lists.
- Automatic local Mermaid rendering for PDF.
- Multiple Mermaid diagrams per document.
- SVG diagrams by default, with explicit PNG support.
- Optional Mermaid JSON configuration and render scale.
- Automatic cleanup of diagram sources and images on success or failure.
- Existing relative Markdown image resolution.
- Compatible `mdconvert` and `md2pdf` entry points.

## Prerequisites

### Python Environment

The project requires Python 3.11 or newer and uses `uv` for dependency and tool management.

### PDF

WeasyPrint needs its platform libraries. On macOS:

```bash
brew install pango
```

On Debian or Ubuntu:

```bash
sudo apt-get install libpango-1.0-0 libpangoft2-1.0-0
```

### Mermaid in PDF

Mermaid CLI is an optional system dependency. It is required only when enabled PDF conversion finds a fenced `mermaid` block.

Install the supported package:

```bash
npm install -g @mermaid-js/mermaid-cli
```

Confirm discovery:

```bash
mmdc --version
```

Rendering is fully local; `mdconvert-cli` does not call an external diagram service.

Official reference: [Mermaid CLI](https://github.com/mermaid-js/mermaid-cli#readme)

### DOCX

Pandoc is required for DOCX output. On macOS:

```bash
brew install pandoc
```

On Debian or Ubuntu:

```bash
sudo apt-get install pandoc
```

## Installation

Clone and synchronize a development environment:

```bash
git clone https://github.com/orbruno/mdconvert-cli.git
cd mdconvert-cli
uv sync
```

Install the command globally from a local checkout:

```bash
uv tool install .
```

For an editable development installation:

```bash
uv tool install --force --editable /absolute/path/to/mdconvert-cli
```

## Basic Usage

Auto-detect the output type from its extension:

```bash
mdconvert input.md output.pdf
mdconvert input.md output.docx
```

Choose it explicitly:

```bash
mdconvert input.md -f pdf
mdconvert input.md -f docx
```

Omit the output to reuse the input basename:

```bash
mdconvert input.md
```

The compatible PDF command remains available:

```bash
md2pdf input.md output.pdf -c style.css
```

## Mermaid PDF Rendering

A top-level fenced block whose first language token is `mermaid` is rendered automatically:

````markdown
```mermaid
flowchart LR
    Markdown --> HTML
    HTML --> PDF
```
````

Default SVG rendering:

```bash
md2pdf diagrams.md diagrams.pdf
```

Explicit PNG with a scale factor:

```bash
md2pdf diagrams.md diagrams.pdf --mermaid-format png --mermaid-scale 2
```

Custom Mermaid JSON configuration:

```bash
md2pdf diagrams.md diagrams.pdf --mermaid-config mermaid-config.json
```

Disable preprocessing and keep Mermaid as a regular fenced code block:

```bash
md2pdf diagrams.md diagrams.pdf --no-mermaid
```

Scale is passed to Mermaid CLI and is most relevant to raster PNG output. SVG remains the default because WeasyPrint preserves it as vector content in the PDF.

For SVG, the converter creates an effective temporary copy of the Mermaid JSON configuration and sets global `htmlLabels` to `false`. This keeps flowchart labels visible as vector text in WeasyPrint while preserving all other user settings. The original configuration file is never modified. PNG uses the supplied configuration directly.

### Processing Contract

For PDF only, `mdconvert-cli`:

1. Detects every qualifying Mermaid fence in document order.
2. Locates the local `mmdc` executable only when a diagram is present.
3. Renders each diagram into an isolated temporary directory.
4. Replaces the fences in memory with absolute temporary image references.
5. Converts the result through Python-Markdown and WeasyPrint.
6. Removes all temporary renderer files after success or failure.

The original Markdown file is not modified. Existing relative Markdown images continue resolving from the input document directory.

If Mermaid source is present but `mmdc` is unavailable, the command explains how to install the dependency or bypass rendering. An invalid diagram identifies its ordinal and fails before the requested PDF is written.

## Command-Line Options

Arguments:

- `INPUT_FILE`: Required Markdown input path.
- `OUTPUT_FILE`: Optional output path; defaults to the input basename with the selected extension.

General options:

- `-f, --format [pdf|docx]`: Explicit output format.
- `-c, --css PATH`: Custom PDF stylesheet.

Mermaid options for PDF:

- `--mermaid / --no-mermaid`: Enable or disable automatic rendering; enabled by default.
- `--mermaid-format [svg|png]`: Rendered image format; default is `svg`.
- `--mermaid-config PATH`: Readable Mermaid JSON configuration.
- `--mermaid-scale FLOAT`: Positive Puppeteer scale factor.

Mermaid options do not alter DOCX conversion.

## Examples

```bash
# PDF with default styling and automatic Mermaid
mdconvert report.md report.pdf

# PDF with custom CSS
mdconvert report.md report.pdf --css print.css

# PDF with multiple PNG diagrams
md2pdf architecture.md architecture.pdf --mermaid-format png --mermaid-scale 2

# PDF without Mermaid preprocessing
md2pdf architecture.md architecture-source.pdf --no-mermaid

# DOCX
mdconvert report.md report.docx
```

## Development and Verification

Synchronize all runtime and development dependencies:

```bash
uv sync
```

Run the complete automated suite:

```bash
uv run pytest
```

Inspect the local command:

```bash
uv run md2pdf --help
```

The suite simulates `mmdc` for unit coverage and runs a real local integration test when `mmdc` is discoverable.

## Project Structure

```text
mdconvert-cli/
├── mdconvert_cli/
│   ├── __init__.py
│   ├── mermaid.py
│   ├── converters/
│   │   ├── pdf.py
│   │   └── docx.py
│   └── styles/
│       └── default.css
├── tests/
│   └── integration/
├── _Design/
│   ├── 01_PRD/
│   ├── 02_Research/
│   ├── 03_ADR/
│   └── 04_Specs/
├── _Project-Management/
├── pyproject.toml
└── README.md
```

Design entry point: [_Design/README.md](_Design/README.md)

Project-management entry point: [_Project-Management/README.md](_Project-Management/README.md)

## Troubleshooting

### Mermaid CLI is missing

If the input contains Mermaid, install the official package:

```bash
npm install -g @mermaid-js/mermaid-cli
```

Use `--no-mermaid` when the source fence should remain code or rendering is intentionally unavailable.

### Mermaid diagram is invalid

Run `mmdc` on the reported diagram source or correct the Mermaid syntax. The requested PDF is not replaced when diagram preprocessing fails.

### PDF system libraries are missing

On macOS:

```bash
brew install pango
```

### Pandoc is missing

On macOS:

```bash
brew install pandoc
```

## Version History

- 0.3.0: Automatic local Mermaid rendering for PDF, configuration controls, cleanup guarantees, and automated tests.
- 0.2.0: DOCX support, modular converters, and the `mdconvert` command.
- 0.1.0: Initial `md2pdf` PDF support.
