# Story E1-S1: Render Mermaid in PDF

Epic: [E1 — Automatic Mermaid PDF Rendering](../Epics/E1_Automatic-Mermaid-PDF-Rendering.md)
Story ID: E1-S1
Story points: 8
Priority: High
Status: Done
Owner: Orlando Bruno

## User Story

As a Markdown author, I want `mdconvert` and `md2pdf` to render fenced Mermaid diagrams during PDF conversion so that the final PDF contains the intended diagrams without a manual preprocessing step.

## Description

Add PDF-only Mermaid preprocessing with automatic detection, local `mmdc` execution, SVG default output, optional PNG/configuration/scale controls, safe temporary files, clear errors, and compatibility verification.

## Acceptance Criteria

- [x] One valid Mermaid fence is automatically rendered.
- [x] Multiple Mermaid fences are all rendered in document order.
- [x] A document without Mermaid does not discover or invoke `mmdc`.
- [x] `--no-mermaid` leaves Mermaid as ordinary fenced source.
- [x] SVG is the default and PNG can be selected explicitly.
- [x] Default and custom-config SVG flowcharts retain visible labels in the PDF.
- [x] A readable Mermaid JSON configuration reaches `mmdc`.
- [x] A positive scale value reaches `mmdc`.
- [x] Missing `mmdc` produces a clear dependency error only when needed.
- [x] Invalid Mermaid identifies the diagram ordinal and preserves an existing output.
- [x] Temporary inputs and images disappear on success and failure.
- [x] Existing relative Markdown images resolve.
- [x] Input, output, and configuration paths with spaces work.
- [x] `mdconvert` and `md2pdf` preserve current positional and CSS usage.
- [x] DOCX behavior remains outside and unaffected.
- [x] CLI help and README document the complete interface.
- [x] Unit and conditional integration tests pass.
- [x] Version is 0.3.0 after verification.

## Technical Notes

Implementation contract: [SPEC-001](../../_Design/04_Specs/archive/SPEC-001_Automatic-Mermaid-PDF-Rendering.md)

Affected code:

- `mdconvert_cli/mermaid.py`
- `mdconvert_cli/converters/pdf.py`
- `mdconvert_cli/__init__.py`
- `tests/`
- `README.md`
- `pyproject.toml`

External executable:

- `mmdc`, supplied by Mermaid CLI and required only for enabled Mermaid-bearing PDF input.

## Dependencies

Depends on:

- ADR-001 accepted.
- Existing PDF converter and WeasyPrint dependency.

Blocks:

- E1 completion.
- Version 0.3.0 local installation.

## Definition of Done

- [x] Implementation matches SPEC-001.
- [x] All acceptance criteria are checked with evidence.
- [x] Complete automated suite passes through `uv run`.
- [x] Manual matrix and PDF inspection pass.
- [x] Documentation and metadata are current.
- [x] Global editable command is verified outside the repository.
- [x] No known in-scope defects or temporary artifacts remain.

Created: 2026-07-24
Completed: 2026-07-24
