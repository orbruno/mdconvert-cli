# ADR-001: Local Mermaid Rendering for PDF

Status: Accepted
Author: Orlando Bruno
Decision date: 2026-07-24

## Context

The PDF converter turns Markdown into HTML and then uses WeasyPrint. Mermaid fences currently become code blocks because WeasyPrint cannot execute the JavaScript required to render them. The new behavior must be local, optional, compatible with both CLI entry points, safe for paths with spaces, and invisible to documents without Mermaid.

## Decision

`mdconvert-cli` will preprocess fenced Mermaid blocks only on the PDF path.

The implementation will:

- live in `mdconvert_cli/mermaid.py`, separate from `converters/pdf.py`;
- detect all qualifying fences before renderer discovery;
- use `shutil.which("mmdc")` only when at least one diagram requires rendering;
- invoke the resolved local executable once per diagram through `subprocess.run()` with an argument sequence and no shell;
- render SVG by default and PNG when requested;
- pass an optional Mermaid configuration path and positive scale value;
- for SVG, copy the optional JSON configuration into the temporary directory and force global `htmlLabels: false` so WeasyPrint renders labels as vector text;
- keep source `.mmd` files and generated images inside `tempfile.TemporaryDirectory`;
- replace fences with absolute `file:` image references;
- keep the temporary context open until WeasyPrint finishes the PDF;
- keep WeasyPrint’s `base_url` at the original Markdown directory;
- render every diagram successfully before starting output generation.

## Rationale

SVG is the default because WeasyPrint supports it directly and preserves vector output. Mermaid’s default HTML-backed flowchart labels are not reproduced by the verified WeasyPrint SVG path, so the temporary effective configuration disables HTML labels without changing the user’s source configuration. Per-diagram execution provides deterministic replacement and specific error reporting. Temporary files isolate renderer artifacts and provide cleanup on both normal and exceptional exits.

## Alternatives Considered

Complete Markdown transformation by `mmdc`:

- Rejected initially because it gives fence detection, output naming, and document rewriting to the external tool and complicates source-relative asset resolution.

Mermaid CLI Node API:

- Rejected because it adds a language boundary and its compatibility is not covered by the package’s semantic versioning.

Client-side Mermaid in generated HTML:

- Rejected because WeasyPrint does not execute JavaScript.

External rendering service:

- Rejected by product scope and the local-processing requirement.

PNG as the default:

- Rejected because it loses SVG’s vector quality and makes resolution dependent on raster scale.

## Consequences

Positive:

- Existing commands gain automatic local diagrams without a network dependency.
- SVG flowchart labels remain visible as vector text in the PDF.
- No-Mermaid documents avoid renderer discovery and process overhead.
- Failures identify a diagram and occur before the requested PDF is touched.
- Original relative Markdown images keep their current resolution base.

Negative:

- Users need the separate `mmdc` executable whenever enabled PDF conversion contains Mermaid.
- Multiple diagrams start `mmdc` multiple times.
- Rendering details depend on the installed Mermaid CLI and browser runtime.
- SVG rendering overrides `htmlLabels` to `false` in an effective temporary copy even if a user configuration requests HTML labels.

## Compatibility and Migration

- `mdconvert` and `md2pdf` remain available with their current positional arguments and `--css` option.
- Automatic Mermaid processing is additive and can be disabled with `--no-mermaid`.
- DOCX conversion remains unchanged.
- No existing file format or stored data requires migration.
- Version advances from 0.2.0 to 0.3.0 only after the specification verifies successfully.

## Safeguards

- An invalid diagram or unavailable executable raises a clear command error.
- Generated files must exist and be non-empty before replacement.
- SVG tests verify that the effective configuration preserves user properties and forces compatible labels.
- Temporary cleanup is owned by the context manager.
- Tests simulate process execution and cover cleanup on success and failure.

## Related Artifacts

- [PRD-001](../01_PRD/PRD-001_Mdconvert-CLI.md)
- [Research R1](../02_Research/R1_Mermaid-PDF-Integration.md)
- [SPEC-001](../04_Specs/archive/SPEC-001_Automatic-Mermaid-PDF-Rendering.md)
