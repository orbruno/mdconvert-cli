# Project Charter - mdconvert-cli

Status: Complete
Author and owner: Orlando Bruno
Created: 2026-07-24
Calendar duration: Not specified

## Vision and Goal

Problem: Local Markdown-to-PDF conversion does not render fenced Mermaid diagrams.

Solution: Extend the existing PDF path with automatic local `mmdc` preprocessing while retaining established CLI, CSS, image-resolution, and DOCX behavior.

Success: Version 0.3.0 passes the specification’s automated and manual verification, is installed locally as an editable global tool, and renders Mermaid from outside the repository.

## People and Users

Owner and maintainer: Orlando Bruno

Target users: Existing `mdconvert` and `md2pdf` users who convert local Markdown documents.

No additional named stakeholder or client has been specified.

## Deliverables

- Lightweight canonical design tree with PRD, research, ADR, and specification.
- Canonical PM tree with backlog, epic, story, and Sprint 01.
- Separate Mermaid preprocessing module and PDF integration.
- Compatible CLI options and updated user documentation.
- Simulated unit tests and conditional local integration coverage.
- Verified editable global installation.

## Milestone Sequence

1. Baseline inspected and implementation contract recorded.
2. Mermaid preprocessing and CLI integration implemented.
3. Automated and manual verification completed.
4. Version 0.3.0 installed and verified outside the repository.

No milestone dates have been assigned.

## Constraints

- Python package and commands use `uv`.
- Rendering is local; external services are prohibited.
- Mermaid support is initially PDF-only.
- Both `mdconvert` and `md2pdf` remain compatible.
- Existing user-owned or ignored files are preserved.
- Turri.cr is not modified in this project.
- Tracked artifacts use Orlando Bruno as author and contain no tool attribution.

## Assumptions and Dependencies

Assumptions:

- A local `mmdc` executable is an acceptable optional dependency for Mermaid-bearing PDFs.
- WeasyPrint continues to support SVG and PNG image inputs.
- The existing source-directory `base_url` remains the correct behavior for relative Markdown assets.

Dependencies:

- Python 3.11 or newer.
- WeasyPrint and its system libraries.
- Mermaid CLI only for enabled PDF inputs that contain Mermaid.

## Risks and Mitigation

Renderer unavailable:

- Impact: Mermaid-bearing PDF conversion cannot proceed.
- Mitigation: Detect only when required and return a precise installation-oriented error.

Invalid diagram:

- Impact: Conversion fails.
- Mitigation: Render all diagrams before writing the requested PDF, report the diagram ordinal, and clean partial artifacts.

Relative image regression:

- Impact: Existing documents lose images.
- Mitigation: Preserve the source Markdown parent as WeasyPrint `base_url` and test a relative image.

Path quoting:

- Impact: Documents or configuration under spaced paths fail.
- Mitigation: Use path objects, absolute file URIs, and argument sequences without a shell.

Temporary artifact leakage:

- Impact: Repository or source directories accumulate files.
- Mitigation: Confine renderer inputs and outputs to `TemporaryDirectory` and test cleanup in both success and failure paths.

## Project-Level Definition of Done

- [x] PRD, research, ADR, specification, epic, story, and sprint records are consistent and linked.
- [x] All acceptance criteria in SPEC-001 pass.
- [x] Complete automated tests pass through `uv run`.
- [x] The full local scenario matrix passes.
- [x] `README.md` and CLI help document the feature and optional dependency.
- [x] Package version is 0.3.0.
- [x] The editable global installation succeeds after explicit execution approval.
- [x] A global conversion succeeds from outside the repository.
- [x] No renderer temporary artifacts remain.
- [x] Open limitations and future Turri.cr simplification are documented.

Last updated: 2026-07-24 by Orlando Bruno
