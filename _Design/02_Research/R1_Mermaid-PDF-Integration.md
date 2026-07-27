# R1: Mermaid PDF Integration

Status: Complete
Author: Orlando Bruno
Researched: 2026-07-24

## Research Question

What is the smallest local integration that can turn multiple fenced Mermaid blocks into SVG or PNG images for the existing Python-Markdown and WeasyPrint PDF pipeline while preserving relative source assets and guaranteeing cleanup?

## Method and Scope

The review used official Mermaid CLI, WeasyPrint, Python, and CommonMark documentation. It compared integration boundaries rather than alternative external rendering services, because network rendering is outside product scope.

Local baseline observation: `mmdc` 11.12.0 is installed and exposes input, output, SVG/PNG format, JSON configuration, scale, and quiet options.

## Primary-Source Findings

### Mermaid CLI

The official Mermaid CLI accepts a Mermaid definition and generates SVG, PNG, or PDF. It can also transform an entire Markdown file and create numbered SVG references. The supported installation is the `@mermaid-js/mermaid-cli` package, which provides `mmdc`.

Source: [Mermaid CLI README](https://github.com/mermaid-js/mermaid-cli#readme)

Relevant command contract:

- `--input`: Mermaid source file.
- `--output`: rendered file.
- `--outputFormat`: output format, including SVG and PNG.
- `--configFile`: Mermaid JSON configuration.
- `--scale`: Puppeteer scale factor.

The project’s Node API is explicitly not covered by semantic-versioning compatibility, making the executable a more stable integration boundary for this Python CLI.

Source: [Mermaid CLI source](https://github.com/mermaid-js/mermaid-cli/blob/master/src/index.js)

Mermaid exposes a global `htmlLabels` Boolean that determines whether labels use HTML. The older flowchart-specific setting is deprecated in favor of this global option.

Source: [Mermaid configuration schema: `htmlLabels`](https://mermaid.js.org/config/schema-docs/config.html#htmllabels)

### WeasyPrint

WeasyPrint supports PNG and SVG in image elements. SVG is rendered as vectors in the PDF instead of being rasterized.

When HTML is constructed from a string, `base_url` resolves relative URLs such as existing Markdown images.

Sources:

- [WeasyPrint API: supported images](https://doc.courtbouillon.org/weasyprint/stable/api_reference.html#supported-html-tags)
- [WeasyPrint API: `base_url`](https://doc.courtbouillon.org/weasyprint/stable/api_reference.html#weasyprint.HTML)

WeasyPrint does not execute JavaScript.

Source: [WeasyPrint architecture](https://doc.courtbouillon.org/weasyprint/stable/going_further.html#why-weasyprint)

### Python Process and Temporary-File APIs

`TemporaryDirectory` is a context manager that removes its directory and contents on exit.

`shutil.which()` returns the executable path or `None`. Passing the resolved path and the remaining arguments as a sequence to `subprocess.run()` delegates path quoting, including spaces, without a shell.

Sources:

- [Python `tempfile.TemporaryDirectory`](https://docs.python.org/3/library/tempfile.html#tempfile.TemporaryDirectory)
- [Python `shutil.which`](https://docs.python.org/3/library/shutil.html#shutil.which)
- [Python `subprocess.run`](https://docs.python.org/3/library/subprocess.html#subprocess.run)

### Fenced Blocks

CommonMark fenced blocks use at least three matching backticks or tildes and a closing fence of the same character with at least the opening length. A line scanner can respect enclosing longer fences and avoid treating an example nested inside another code fence as executable Mermaid.

Source: [CommonMark fenced code blocks](https://spec.commonmark.org/0.31.2/#fenced-code-blocks)

## Local Verification Finding

With Mermaid CLI 11.12.0 and WeasyPrint 66.0, a default Mermaid flowchart SVG reached the PDF as vector geometry but its HTML-backed node labels were blank. Rendering the same diagram with global `htmlLabels: false` produced visible vector text. PNG was unaffected because the browser rasterized its labels before WeasyPrint consumed it.

## Options Considered

### Option A: Invoke `mmdc` once per diagram

Benefits:

- Maps failures to a stable diagram ordinal.
- Keeps replacement names deterministic.
- Is straightforward to simulate in unit tests.
- Preserves control over fence detection and absolute image references.

Costs:

- Starts the browser-backed renderer once per diagram.
- May be slower for documents with many diagrams.

### Option B: Give the complete Markdown file to `mmdc`

Benefits:

- Uses Mermaid CLI’s existing multi-diagram transformation.
- May reuse one browser process for all diagrams.

Costs:

- Delegates fence grammar, naming, and Markdown rewriting to a versioned external tool.
- Makes it harder to preserve the source directory as WeasyPrint’s `base_url`.
- Makes per-diagram errors and simulated unit tests less controlled.

### Option C: Use the Mermaid CLI Node API

Benefits:

- Could support a persistent browser and lower multi-diagram overhead.

Costs:

- Introduces a language boundary and a direct package API dependency.
- The official project does not promise semantic-versioning compatibility for this API.

### Option D: Render Mermaid in WeasyPrint

Rejected because WeasyPrint does not execute the JavaScript needed to render Mermaid.

## Inferences and Decision Inputs

- SVG should be the default because WeasyPrint preserves it as vector content.
- PNG remains useful for explicit raster output. Scale has its clearest practical effect on PNG because it controls the browser capture density.
- Embedding Mermaid source for client-side rendering is not viable because WeasyPrint does not execute JavaScript.
- Changing `base_url` to a renderer temporary directory would break the current resolution of source-relative images.
- Absolute `file:` URIs for generated images allow the original Markdown directory to remain the `base_url`.
- The temporary context must remain open until `HTML.write_pdf()` finishes because WeasyPrint consumes image references during rendering.
- SVG rendering needs an effective temporary Mermaid configuration with global `htmlLabels: false`; a user configuration can be copied and merged so its other properties remain intact.
- All diagrams should render successfully before WeasyPrint is allowed to write the requested output.
- A small local fence scanner plus per-diagram `mmdc` calls is the most controllable first implementation.

## Unknowns and Limits

- Browser startup cost may become noticeable for documents with many diagrams; no performance target is currently specified.
- Mermaid and WeasyPrint can change rendering details across major versions, so representative local integration tests remain necessary.
- The initial scanner does not need to broaden support beyond fenced blocks whose language token is `mermaid`.

## Decision Input

Adopt Option A for version 0.3.0, with SVG by default, PNG on request, an SVG-only effective configuration that forces text labels, original-source `base_url`, absolute temporary image URIs, and a `TemporaryDirectory` context spanning the full PDF render.

See [ADR-001](../03_ADR/ADR-001_Local-Mermaid-Rendering.md).
