# SPEC-001: Automatic Mermaid PDF Rendering

Status: Implemented
Author: Orlando Bruno
Created: 2026-07-24
Last updated: 2026-07-24
Approval basis: The 2026-07-24 implementation request explicitly authorized the documented scope through verification and local installation.

## 1. Requirements

### Problem and Scope

The PDF path must render fenced Mermaid blocks locally before Python-Markdown and WeasyPrint process the document. The DOCX path is outside this change.

### Functional Requirements

- R-01: Enabled PDF conversion detects every qualifying top-level fenced block whose first language token is `mermaid`, matching the existing Python-Markdown fenced-code scope.
- R-02: Documents without Mermaid remain byte-for-byte unchanged at the preprocessor boundary and do not call `shutil.which()` or `subprocess`.
- R-03: Mermaid processing is enabled by default and disabled by `--no-mermaid`.
- R-04: The default render format is SVG; `--mermaid-format png` selects PNG.
- R-05: `--mermaid-config PATH` passes a readable local configuration to `mmdc`.
- R-06: `--mermaid-scale FLOAT` accepts only positive values and passes the value to `mmdc`.
- R-07: Multiple diagrams render in document order and receive unique temporary input and output paths.
- R-08: All Mermaid renderer files are removed after success or any exception.
- R-09: Missing `mmdc` is reported only when enabled processing finds Mermaid.
- R-10: Invalid diagrams identify their one-based ordinal and do not replace an existing output PDF.
- R-11: Existing relative Markdown images continue resolving from the input Markdown directory.
- R-12: Input, output, configuration, and temporary paths containing spaces work without shell quoting.
- R-13: `mdconvert` and `md2pdf` retain their positional and CSS-compatible interfaces.
- R-14: Mermaid options are documented in `--help` and `README.md`.
- R-15: DOCX conversion does not preprocess Mermaid.
- R-16: Default and custom-config SVG flowcharts retain visible labels in WeasyPrint output.

### Non-Functional Requirements

- NFR-01: Mermaid logic is isolated in `mdconvert_cli/mermaid.py`.
- NFR-02: Executable discovery uses `shutil.which()`.
- NFR-03: Process invocation uses `subprocess.run()` with a list, captured output, `check=True`, and no `shell=True`.
- NFR-04: Temporary storage uses `tempfile.TemporaryDirectory`.
- NFR-05: The temporary directory remains alive through `HTML.write_pdf()`.
- NFR-06: Unit tests simulate `mmdc`; a local integration test skips only when `mmdc` is unavailable.
- NFR-07: Python environment and commands use `uv`.

### Acceptance Criteria

- AC-01: A valid single Mermaid fence becomes a rendered image in PDF.
- AC-02: Multiple valid fences all become rendered images.
- AC-03: Extracted PDF text contains surrounding content and no Mermaid source.
- AC-04: A no-Mermaid PDF succeeds without renderer discovery.
- AC-05: Custom Mermaid configuration, explicit PNG, positive scale, and `--no-mermaid` work.
- AC-06: Missing executable and invalid diagram errors are clear and non-destructive.
- AC-07: Relative Markdown images and paths with spaces work.
- AC-08: Both command entry points remain compatible.
- AC-09: Complete automated tests pass through `uv run`.
- AC-10: The repository contains no renderer temporary artifacts after all checks.

### Constraints and Dependencies

- Python: 3.11 or newer.
- PDF engine: WeasyPrint.
- Diagram engine: optional local `mmdc`.
- Network rendering: prohibited.
- Existing ignored output files are user-owned and must not be overwritten or removed.

## 2. Design

### Components and Responsibilities

`mdconvert_cli/mermaid.py`:

- Scan fenced blocks while respecting fence character and opening length.
- Return the original text immediately when disabled or when no Mermaid exists.
- Discover `mmdc` only after detection.
- Manage the temporary directory.
- Build an SVG-only effective JSON configuration that preserves user settings and forces global `htmlLabels: false`.
- Render each diagram and build image replacements.
- Translate process and output failures into `MermaidRenderError`.
- Yield transformed Markdown while temporary images remain available.

`mdconvert_cli/converters/pdf.py`:

- Read the original Markdown.
- Enter the Mermaid preprocessing context.
- Convert the yielded Markdown to HTML.
- Keep the existing source-directory `base_url`.
- Write the PDF before leaving the context.
- Translate a renderer error to a command-facing exception.

`mdconvert_cli/__init__.py`:

- Define the four Mermaid options.
- Validate format and positive scale through Click.
- Pass options by keyword only to the PDF converter.

### Preprocessing Flow

```mermaid
flowchart LR
    A[Read Markdown] --> B{Mermaid enabled<br/>and fences found?}
    B -- No --> C[Original Markdown]
    B -- Yes --> D[Locate local mmdc]
    D --> E[Create temporary directory]
    E --> F[Render every diagram]
    F --> G[Replace fences with file URIs]
    C --> H[Python-Markdown]
    G --> H
    H --> I[WeasyPrint with source base_url]
    I --> J[Close context and clean temporary files]
```

### Fence Scanner

- Accept zero to three leading spaces.
- Accept at least three matching backticks or tildes.
- Treat the first whitespace-delimited info token case-insensitively as the language.
- Find a closing fence with the same character and at least the opening length.
- Skip complete non-Mermaid fences so examples inside longer fences do not trigger rendering.
- Treat an unclosed Mermaid fence as extending to end of document, consistent with fenced-block behavior.

### Renderer Interface

```python
@contextmanager
def render_mermaid_blocks(
    markdown_text: str,
    *,
    enabled: bool = True,
    output_format: Literal["svg", "png"] = "svg",
    config_file: str | Path | None = None,
    scale: float | None = None,
) -> Iterator[str]:
    ...
```

PDF converter compatibility:

```python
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
    ...
```

The first three positional parameters remain unchanged.

### Process Contract

Each command is an argument list containing the resolved executable, input, output, output format, quiet mode, and any supplied configuration or scale. For SVG, the supplied configuration path refers to an effective temporary JSON copy with global `htmlLabels: false`; for PNG, it remains the original user path. The process runs with captured text output and `check=True`. The generated file must exist and contain data.

### Image and Path Handling

Generated image references use `Path.resolve().as_uri()`, which percent-encodes spaces. WeasyPrint’s `base_url` remains the absolute parent of the input Markdown, preserving existing relative image behavior.

### Failure Modes and Safeguards

No Mermaid:

- Yield original text without temporary storage or executable discovery.

Missing executable:

- Raise an error that names `mmdc` and gives the official package name.

Invalid diagram or renderer process failure:

- Include the diagram ordinal and useful standard error.
- Exit the temporary context and remove partial files.
- Do not call WeasyPrint, leaving any existing target unchanged.

Successful process without output:

- Treat as rendering failure and clean up.

WeasyPrint failure:

- Propagate as the existing PDF command error after temporary cleanup.

### Verification Approach

Automated:

- Fence detection and no-op behavior.
- Multiple replacements and unique names.
- Renderer arguments for SVG, PNG, config, scale, and spaces.
- SVG effective configuration preserves user settings, forces vector-compatible labels, and is cleaned up.
- Missing executable, invalid diagram, empty output, and cleanup.
- CLI help and option forwarding.
- PDF converter preserves `base_url` and context lifetime.
- Real PDF integration when `mmdc` is installed.

Manual/local:

- Execute every scenario in the verification matrix.
- Use PDF text extraction to prove Mermaid source is absent.
- Render PDF pages to images for visual inspection.
- Inspect the repository and system temporary prefix after completion.

### Approaches Not Selected

- Complete Markdown transformation by `mmdc`.
- Direct Node API integration.
- JavaScript rendering inside WeasyPrint.
- External rendering services.

## 3. Tasks

- [x] T-01: Inspect current documentation, code, Git state, history, tool availability, and no-Mermaid baseline.
- [x] T-02: Record PRD, primary-source research, ADR, PM epic, story, and Sprint 01.
- [x] T-03: Implement `mdconvert_cli/mermaid.py`.
- [x] T-04: Integrate preprocessing into `converters/pdf.py`.
- [x] T-05: Add and document CLI options in `mdconvert_cli/__init__.py`.
- [x] T-06: Add simulated unit tests and conditional local integration tests under `tests/`.
- [x] T-07: Update `README.md`, project metadata, and version to 0.3.0.
- [x] T-08: Run dependency sync and the complete automated suite.
- [x] T-09: Run the full manual verification matrix and inspect generated PDFs.
- [x] T-10: Reinstall the editable global tool with approval and verify it outside the repository.
- [x] T-11: Record evidence, reconcile PM status, and archive this specification after all criteria pass.

### File Scope

Create:

- `mdconvert_cli/mermaid.py`
- `tests/test_mermaid.py`
- `tests/test_cli.py`
- `tests/test_pdf.py`
- `tests/integration/test_mermaid_pdf.py`

Modify:

- `mdconvert_cli/__init__.py`
- `mdconvert_cli/converters/pdf.py`
- `README.md`
- `DEVELOPMENT-PROCESS.md` only to normalize its existing author attribution
- `pyproject.toml`
- `uv.lock` only if the synchronized project metadata changes it
- Linked SDD and PM records

Linked records updated during closure:

- `_Design/README.md`
- `_Design/04_Specs/active/README.md`
- `_Design/04_Specs/archive/README.md`
- `_Project-Management/README.md`
- `_Project-Management/project-charter.md`
- `_Project-Management/Backlog/Product-Backlog.md`
- `_Project-Management/Epics/E1_Automatic-Mermaid-PDF-Rendering.md`
- `_Project-Management/Stories/E1-S1_Render-Mermaid-in-PDF.md`
- `_Project-Management/Sprints/Sprint-01/README.md`
- `_Project-Management/Sprints/Sprint-01/sprint-backlog.md`

### Dependencies and Approval Points

- The user has approved implementation within this specification.
- Replacing the global editable installation requires an execution approval before `uv tool install --force --editable`.

### Validation Commands

- `uv sync`
- `uv run pytest`
- `uv run md2pdf --help`
- Local `uv run md2pdf` conversions for every acceptance scenario.
- Global `md2pdf --help` and a conversion from outside the repository after installation.

### Explicitly Out of Scope

- DOCX Mermaid rendering.
- Turri.cr changes.
- Network services.
- Renderer installation automation.
- A persistent browser process or Mermaid Node API.

## Verification Record

Status: Passed
Verified: 2026-07-24

### Automated Verification

Dependency and lock state:

- `uv sync`: Passed after the 0.3.0 version update.
- `uv lock --check`: Passed; 24 packages resolved and the lock records `mdconvert-cli` 0.3.0.

Complete suite:

- Command: `uv run pytest -q`
- Result: 40 passed in 3.66 seconds on the final run.
- Real integration: Executed because local `mmdc` 11.12.0 was available; it exercised two diagrams, a relative image, spaced paths, SVG labels, surrounding text, and source-text absence.

Static repository checks:

- `git diff --check`: Passed.
- Local Markdown links and folder orientation checks: Passed after excluding mechanical caches.
- Prohibited attribution scan: No tracked match.

### CLI and Manual Matrix

Help:

- `uv run md2pdf --help`: Passed.
- The output documents `--no-mermaid`, `--mermaid-format [svg|png]`, `--mermaid-config PATH`, and `--mermaid-scale FLOAT`, with SVG and automatic processing as defaults.

No Mermaid:

- Ran the local command with `PATH=/usr/bin:/bin`, proving `mmdc` was unavailable.
- Conversion still succeeded with a custom CSS path containing spaces.
- Extracted PDF text retained the no-regression marker.

Single and multiple Mermaid diagrams:

- Default SVG conversion succeeded for one flowchart and for a document containing a flowchart plus a sequence diagram.
- Visual page renders showed each diagram and its labels.
- Extracted PDF text included visible diagram labels and surrounding content.
- `flowchart LR`, `flowchart TD`, and `sequenceDiagram` source directives were absent.

Custom configuration:

- A configuration path containing spaces was accepted.
- The user JSON requested the dark theme and `htmlLabels: true`.
- The effective temporary SVG copy retained the theme and forced `htmlLabels: false`; the original JSON remained unchanged.
- Visual inspection confirmed dark-theme output with visible labels.

Explicit PNG and scale:

- `--mermaid-format png --mermaid-scale 2` succeeded.
- `pdfimages -list` reported a 1170 × 140 raster image embedded in the PDF.
- Visual inspection confirmed all node labels.

Disabled processing:

- `--no-mermaid` succeeded with `mmdc` absent from `PATH`.
- Extracted PDF text intentionally contained the Mermaid source.

Missing renderer:

- Mermaid input with `mmdc` absent exited with status 1 and named both `mmdc` and the official package.
- The pre-existing target retained SHA-256 `4dec78ef93eff4fb7d56ce7673ce1728356dde427b6ab11d037e2ac39fc05a6e`.

Invalid diagram:

- A real parse error exited with status 1, identified diagram 1, and returned concise renderer detail.
- The pre-existing target retained the same SHA-256 before and after.

Existing relative image:

- A Markdown reference to `assets/existing-image.svg` rendered successfully.
- Extracted text and visual inspection confirmed the asset and completion marker.

Paths with spaces:

- Input directory, input files, output directory, output files, CSS, and Mermaid configuration all contained spaces and passed.

### Global Installation

- Approved command: `uv tool install --force --editable /Users/orlandobruno/Documents/Areas/Software-Dev/CLI-Tools/mdconvert-cli`
- Result: Installed `mdconvert-cli` 0.3.0 and both `md2pdf` and `mdconvert`.
- Symlink check: `/Users/orlandobruno/.local/bin/md2pdf` resolves to the `mdconvert-cli` tool environment.
- `md2pdf --help`: Passed globally.
- A fixture outside the repository converted through the global `md2pdf` command after approved execution outside the Chromium-restricted sandbox.
- The resulting one-page PDF used WeasyPrint 69.0, contained all flowchart labels, omitted Mermaid source directives, and passed visual inspection.

### Cleanup

- No `mdconvert-mermaid-*` directory remained in the system temporary root.
- No `diagram-*.mmd`, generated Mermaid SVG, or generated Mermaid PNG remained in the repository.
- Verification and baseline directories under `/private/tmp` were removed.
- Project and test caches outside `.venv` were removed.
- Pre-existing ignored `README.pdf` and Word temporary output were preserved.

### Acceptance Result

AC-01 through AC-10: Passed.

### Residual Limits

- Detection intentionally matches the existing Python-Markdown fenced-code scope: top-level fences with zero to three leading spaces, not fences nested inside blockquotes or complex list items.
- Each diagram starts a separate `mmdc` process; performance optimization requires measured evidence.
- No explicit renderer timeout is configured in 0.3.0.

### Future Downstream Simplification

In a separate Turri.cr session, its PDF generator can evaluate removing project-specific Mermaid detection, `mmdc` execution, temporary-image substitution, and cleanup. After compatibility verification, it should be able to pass the original Markdown and relevant Mermaid options directly to the global `md2pdf` command. No Turri.cr file was changed in this work.

## Related Artifacts

- [PRD-001](../../01_PRD/PRD-001_Mdconvert-CLI.md)
- [Research R1](../../02_Research/R1_Mermaid-PDF-Integration.md)
- [ADR-001](../../03_ADR/ADR-001_Local-Mermaid-Rendering.md)
- [Epic E1](../../../_Project-Management/Epics/E1_Automatic-Mermaid-PDF-Rendering.md)
- [Story E1-S1](../../../_Project-Management/Stories/E1-S1_Render-Mermaid-in-PDF.md)

## Change Log

- 2026-07-24: Initial approved implementation contract created from PRD-001, Research R1, ADR-001, and the authorized feature request.
- 2026-07-24: Visual verification found blank HTML-backed labels in SVG flowcharts; Research R1, ADR-001, the design, implementation, and tests were updated to use an SVG-only effective configuration with `htmlLabels: false`.
- 2026-07-24: All acceptance criteria passed; version 0.3.0 was installed globally, verified outside the repository, and the specification was archived as Implemented.
