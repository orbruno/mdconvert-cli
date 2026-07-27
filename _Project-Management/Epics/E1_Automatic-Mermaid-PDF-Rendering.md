# Epic E1: Automatic Mermaid PDF Rendering

Epic ID: E1
Status: Complete
Priority: High
Story points: 8
Owner: Orlando Bruno

## Epic Description

As a Markdown author, I need fenced Mermaid diagrams to render automatically in PDF so that local document conversion produces complete visual output without a separate preprocessing workflow.

## Goals

1. Render one or more Mermaid fences locally and automatically on the PDF path.
2. Preserve no-Mermaid PDF behavior, relative assets, CLI compatibility, and DOCX behavior.
3. Deliver clear failures, cleanup guarantees, tests, documentation, and a verified local installation.

## Success Criteria

- [x] Valid Mermaid diagrams appear in PDF as SVG by default or PNG on request.
- [x] Mermaid source text is absent from processed PDFs.
- [x] Missing renderer and invalid diagrams fail clearly without replacing an existing target.
- [x] Existing relative images and spaced paths work.
- [x] Both CLI entry points and their help remain compatible.
- [x] Automated and local verification pass.

## User Stories

E1-S1 — Render Mermaid in PDF:

- Points: 8
- Priority: High
- Status: Done
- Link: [E1-S1_Render-Mermaid-in-PDF.md](../Stories/E1-S1_Render-Mermaid-in-PDF.md)

Total: 8 story points

## Technical Approach

- A separate `mdconvert_cli/mermaid.py` context manager detects and renders diagrams.
- `mmdc` is discovered only when needed and invoked without a shell.
- Temporary image URIs feed Python-Markdown and WeasyPrint while the source `base_url` remains unchanged.
- CLI options configure or bypass preprocessing.
- Tests simulate the renderer and exercise a real local integration when available.

## Dependencies

Depends on:

- Existing `mdconvert-cli` 0.2.0 PDF pipeline.
- Optional local Mermaid CLI for Mermaid-bearing PDF input.

Blocks:

- Package version 0.3.0 completion.
- Future removal of project-specific Mermaid preprocessing from downstream PDF generators.

## Risks and Mitigation

Multiple browser starts:

- Impact: Potential slowdown for many diagrams.
- Mitigation: Accept for the controlled initial design; revisit only with measured evidence.

Asset resolution regression:

- Impact: Existing images break.
- Mitigation: Preserve `base_url` and include relative-image coverage.

Partial output:

- Impact: An invalid later diagram could leave a target changed.
- Mitigation: Finish all Mermaid renders before WeasyPrint starts.

## Related Documentation

- [PRD-001](../../_Design/01_PRD/PRD-001_Mdconvert-CLI.md)
- [Research R1](../../_Design/02_Research/R1_Mermaid-PDF-Integration.md)
- [ADR-001](../../_Design/03_ADR/ADR-001_Local-Mermaid-Rendering.md)
- [SPEC-001](../../_Design/04_Specs/archive/SPEC-001_Automatic-Mermaid-PDF-Rendering.md)

Created: 2026-07-24
Last updated: 2026-07-24
