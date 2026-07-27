# PRD-001: mdconvert-cli

Status: Approved
Author: Orlando Bruno
Created: 2026-07-24
Last updated: 2026-07-24
Product baseline: 0.2.0

## Problem

`mdconvert-cli` converts Markdown to PDF through Python-Markdown and WeasyPrint, and to DOCX through Pandoc. Its PDF path currently treats fenced `mermaid` blocks as source code, so a document that uses Mermaid does not produce the intended diagram in its PDF.

The enhancement must preserve established commands, CSS handling, relative Markdown images, and the DOCX path while adding fully local diagram rendering to PDF.

## Target Users and Context

The target users are people who already use `mdconvert` or `md2pdf` to turn local Markdown documents into PDF or DOCX. Mermaid support applies when those documents contain top-level fenced blocks whose language is `mermaid`, matching the current Python-Markdown fenced-code pipeline.

## Goals

- Detect and render one or more Mermaid fences automatically during PDF conversion.
- Keep the current no-Mermaid PDF path behaviorally unchanged.
- Preserve the existing `mdconvert` and `md2pdf` interfaces.
- Produce clear, non-destructive failures when rendering cannot proceed.
- Leave no Mermaid rendering artifacts in the repository or source directory.

## Success Measures

- A PDF generated from valid Mermaid source contains rendered diagrams and not the diagram source text.
- Documents with multiple diagrams render every diagram.
- Documents without Mermaid do not look up or invoke `mmdc`.
- Existing relative Markdown images still resolve.
- Invalid Mermaid and missing `mmdc` return actionable errors without replacing an existing output.
- The complete automated suite and the declared manual verification matrix pass.

## Non-Goals

- Mermaid processing for DOCX.
- Network rendering or an external diagram service.
- Installing or managing Node.js, Chromium, or Mermaid CLI from Python.
- Exposing every Mermaid CLI option.
- Changing the existing Markdown extension set or PDF styling model.
- Modifying the Turri.cr project.

## User Stories

### Automatic rendering

As a Markdown author, I want Mermaid fences rendered automatically in PDF output so that the PDF contains diagrams instead of diagram source.

Acceptance criteria:

- One or more Mermaid fences are replaced with rendered images.
- SVG is used unless PNG is explicitly requested.
- Temporary sources and images are removed after success or failure.

### Controlled rendering

As a command-line user, I want to disable or configure Mermaid rendering so that I can preserve source fences or apply an existing Mermaid configuration.

Acceptance criteria:

- `--no-mermaid` bypasses the renderer.
- `--mermaid-format` accepts `svg` and `png`.
- `--mermaid-config` passes a readable local configuration file to `mmdc`.
- `--mermaid-scale` passes a positive scale value when supplied.

### Actionable failure

As a command-line user, I want rendering failures to identify the problem so that I can correct the dependency or diagram without losing an existing PDF.

Acceptance criteria:

- Mermaid content with no discoverable `mmdc` produces a dependency error.
- An invalid diagram identifies its ordinal and includes useful renderer detail.
- Rendering failure happens before WeasyPrint writes the requested output.

## Functional Requirements

- FR-01: Mermaid processing is enabled by default for PDF output.
- FR-02: Detection supports multiple fenced blocks and preserves their document order.
- FR-03: The renderer is not discovered or invoked when no Mermaid block exists.
- FR-04: Each detected diagram is rendered through a locally discoverable `mmdc` executable.
- FR-05: Rendered images temporarily replace only the matching Mermaid fences.
- FR-06: WeasyPrint receives HTML containing image references while retaining the source Markdown directory as `base_url`.
- FR-07: All renderer inputs and outputs live under a temporary directory with automatic cleanup.
- FR-08: `--no-mermaid`, `--mermaid-format`, `--mermaid-config`, and `--mermaid-scale` are available on both command entry points.
- FR-09: Mermaid options affect only PDF conversion.
- FR-10: Existing PDF and DOCX routing remains compatible.

## Non-Functional Requirements

- NFR-01: Use `shutil.which()` for discovery.
- NFR-02: Use `subprocess` with an argument sequence and without `shell=True`.
- NFR-03: Use `tempfile.TemporaryDirectory`.
- NFR-04: Paths containing spaces must remain single process arguments and valid image references.
- NFR-05: SVG is the default to preserve vector output in PDF.
- NFR-06: The Mermaid implementation lives outside `converters/pdf.py`.
- NFR-07: Unit tests simulate renderer execution; local integration tests skip only when `mmdc` is unavailable.

## Assumptions, Constraints, and Dependencies

- Python requirement remains 3.11 or newer.
- WeasyPrint remains the PDF renderer.
- `mmdc` is an optional system executable required only when enabled PDF processing finds Mermaid content.
- Mermaid configuration is supplied as a local readable path.
- The current directory of the source Markdown remains the resolution base for its existing relative assets.

## Outputs

- Product requirements: `_Design/01_PRD/PRD-001_Mdconvert-CLI.md`
- Research: `_Design/02_Research/R1_Mermaid-PDF-Integration.md`
- Architecture decision: `_Design/03_ADR/ADR-001_Local-Mermaid-Rendering.md`
- Implementation contract: `_Design/04_Specs/archive/SPEC-001_Automatic-Mermaid-PDF-Rendering.md`
- Implementation: `mdconvert_cli/mermaid.py`, `mdconvert_cli/converters/pdf.py`, and `mdconvert_cli/__init__.py`.
- Verification code: `tests/test_mermaid.py`, `tests/test_cli.py`, `tests/test_pdf.py`, and `tests/integration/test_mermaid_pdf.py`.
- Verification evidence: `_Design/04_Specs/archive/SPEC-001_Automatic-Mermaid-PDF-Rendering.md`
- User documentation: `README.md`

## Related Work

- [ADR-001](../03_ADR/ADR-001_Local-Mermaid-Rendering.md)
- [SPEC-001](../04_Specs/archive/SPEC-001_Automatic-Mermaid-PDF-Rendering.md)
- [Epic E1](../../_Project-Management/Epics/E1_Automatic-Mermaid-PDF-Rendering.md)
