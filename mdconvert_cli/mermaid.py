"""Local Mermaid preprocessing for PDF conversion."""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal


MermaidFormat = Literal["svg", "png"]
TEMP_DIRECTORY_PREFIX = "mdconvert-mermaid-"

_OPENING_FENCE = re.compile(
    r"^(?P<indent> {0,3})(?P<fence>`{3,}|~{3,})(?P<info>[^\r\n]*)$"
)


class MermaidRenderError(RuntimeError):
    """Raised when Mermaid preprocessing cannot render a diagram."""


@dataclass(frozen=True)
class MermaidBlock:
    """A Mermaid fence and its location in the source Markdown."""

    start: int
    end: int
    source: str
    indent: str


def _is_closing_fence(line: str, character: str, minimum_length: int) -> bool:
    """Return whether a line closes the current fenced block."""
    content = line.rstrip("\r\n")
    leading_spaces = len(content) - len(content.lstrip(" "))
    if leading_spaces > 3:
        return False

    candidate = content[leading_spaces:]
    fence_length = len(candidate) - len(candidate.lstrip(character))
    if fence_length < minimum_length:
        return False

    return not candidate[fence_length:].strip(" \t")


def _language_from_info(info: str) -> str | None:
    """Extract the first info-string token."""
    tokens = info.strip().split(maxsplit=1)
    return tokens[0].casefold() if tokens else None


def _deindent_fence_content(lines: list[str], indentation: int) -> str:
    """Remove up to the opening indentation from each content line."""
    if indentation == 0:
        return "".join(lines)

    deindented: list[str] = []
    for line in lines:
        leading_spaces = len(line) - len(line.lstrip(" "))
        deindented.append(line[min(leading_spaces, indentation) :])
    return "".join(deindented)


def _find_mermaid_blocks(markdown_text: str) -> list[MermaidBlock]:
    """Find Mermaid fences while skipping complete non-Mermaid fences."""
    lines = markdown_text.splitlines(keepends=True)
    offsets: list[int] = []
    offset = 0
    for line in lines:
        offsets.append(offset)
        offset += len(line)

    blocks: list[MermaidBlock] = []
    line_index = 0

    while line_index < len(lines):
        opening = _OPENING_FENCE.match(lines[line_index].rstrip("\r\n"))
        if opening is None:
            line_index += 1
            continue

        fence = opening.group("fence")
        fence_character = fence[0]
        info = opening.group("info")
        if fence_character == "`" and "`" in info:
            line_index += 1
            continue
        language = _language_from_info(info)

        closing_index: int | None = None
        search_index = line_index + 1
        while search_index < len(lines):
            if _is_closing_fence(
                lines[search_index], fence_character, minimum_length=len(fence)
            ):
                closing_index = search_index
                break
            search_index += 1

        block_end_line = closing_index + 1 if closing_index is not None else len(lines)
        if language == "mermaid":
            content_end_line = closing_index if closing_index is not None else len(lines)
            indentation = len(opening.group("indent"))
            blocks.append(
                MermaidBlock(
                    start=offsets[line_index],
                    end=(
                        offsets[block_end_line]
                        if block_end_line < len(offsets)
                        else len(markdown_text)
                    ),
                    source=_deindent_fence_content(
                        lines[line_index + 1 : content_end_line],
                        indentation,
                    ),
                    indent=opening.group("indent"),
                )
            )

        line_index = block_end_line

    return blocks


def _renderer_error_detail(error: subprocess.CalledProcessError) -> str:
    """Return the most useful captured renderer error text."""
    stderr = error.stderr.strip() if isinstance(error.stderr, str) else ""
    stdout = error.stdout.strip() if isinstance(error.stdout, str) else ""
    detail = stderr or stdout
    if not detail:
        return f"mmdc exited with status {error.returncode}"

    useful_lines: list[str] = []
    stack_entry = re.compile(r"^[A-Za-z_$][\w.$#]*\s+\(")
    for line in detail.splitlines():
        stripped = line.strip()
        if useful_lines and (
            stripped.startswith("at ") or stack_entry.match(stripped)
        ):
            break
        useful_lines.append(line)

    concise_detail = "\n".join(useful_lines).strip()
    if len(concise_detail) > 4_000:
        return f"{concise_detail[:4_000].rstrip()}\n[renderer output truncated]"
    return concise_detail


def _create_svg_config(
    *,
    source_config: Path | None,
    temporary_directory: Path,
) -> Path:
    """Create an SVG configuration compatible with WeasyPrint."""
    configuration: dict[str, object] = {}

    if source_config is not None:
        try:
            loaded = json.loads(source_config.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise MermaidRenderError(
                f"Failed to read Mermaid configuration '{source_config}': {error}"
            ) from error
        if not isinstance(loaded, dict):
            raise MermaidRenderError(
                f"Mermaid configuration must be a JSON object: {source_config}"
            )
        configuration.update(loaded)

    # WeasyPrint does not render HTML embedded in Mermaid SVG labels.
    configuration["htmlLabels"] = False
    effective_config = temporary_directory / "mermaid-config.json"
    effective_config.write_text(
        json.dumps(configuration),
        encoding="utf-8",
    )
    return effective_config


def _render_diagram(
    *,
    executable: str,
    diagram_number: int,
    source: str,
    temporary_directory: Path,
    output_format: MermaidFormat,
    config_file: Path | None,
    scale: float | None,
) -> Path:
    """Render one diagram and return its temporary image path."""
    input_path = temporary_directory / f"diagram-{diagram_number}.mmd"
    output_path = temporary_directory / f"diagram-{diagram_number}.{output_format}"
    input_path.write_text(source, encoding="utf-8")

    command = [
        executable,
        "--input",
        str(input_path),
        "--output",
        str(output_path),
        "--outputFormat",
        output_format,
        "--quiet",
    ]
    if config_file is not None:
        command.extend(["--configFile", str(config_file)])
    if scale is not None:
        command.extend(["--scale", str(scale)])

    try:
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
            shell=False,
        )
    except FileNotFoundError as error:
        raise MermaidRenderError(
            "Mermaid diagrams were found, but 'mmdc' became unavailable "
            "before rendering. Install @mermaid-js/mermaid-cli or rerun "
            "with --no-mermaid."
        ) from error
    except subprocess.CalledProcessError as error:
        detail = _renderer_error_detail(error)
        raise MermaidRenderError(
            f"Mermaid diagram {diagram_number} failed to render: {detail}"
        ) from error
    except OSError as error:
        raise MermaidRenderError(
            f"Mermaid diagram {diagram_number} could not start mmdc: {error}"
        ) from error

    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise MermaidRenderError(
            f"Mermaid diagram {diagram_number} failed to render: "
            "mmdc produced no image output."
        )

    return output_path


@contextmanager
def render_mermaid_blocks(
    markdown_text: str,
    *,
    enabled: bool = True,
    output_format: MermaidFormat = "svg",
    config_file: str | Path | None = None,
    scale: float | None = None,
) -> Iterator[str]:
    """Yield Markdown with Mermaid fences replaced by temporary images.

    The context must remain open until the PDF renderer has consumed the
    generated image references.
    """
    if not enabled:
        yield markdown_text
        return

    blocks = _find_mermaid_blocks(markdown_text)
    if not blocks:
        yield markdown_text
        return

    if output_format not in {"svg", "png"}:
        raise MermaidRenderError(
            f"Unsupported Mermaid image format '{output_format}'. Use svg or png."
        )
    if scale is not None and (not math.isfinite(scale) or scale <= 0):
        raise MermaidRenderError(
            "Mermaid scale must be a finite number greater than zero."
        )

    resolved_config: Path | None = None
    if config_file is not None:
        resolved_config = Path(config_file).resolve()
        if not resolved_config.is_file():
            raise MermaidRenderError(
                f"Mermaid configuration file does not exist: {resolved_config}"
            )

    executable = shutil.which("mmdc")
    if executable is None:
        raise MermaidRenderError(
            "Mermaid diagrams were found, but 'mmdc' is not available on PATH. "
            "Install @mermaid-js/mermaid-cli or rerun with --no-mermaid."
        )

    line_ending = "\r\n" if "\r\n" in markdown_text else "\n"

    with TemporaryDirectory(prefix=TEMP_DIRECTORY_PREFIX) as temporary_name:
        temporary_directory = Path(temporary_name)
        replacements: list[str] = []
        renderer_config = resolved_config
        if output_format == "svg":
            renderer_config = _create_svg_config(
                source_config=resolved_config,
                temporary_directory=temporary_directory,
            )

        for diagram_number, block in enumerate(blocks, start=1):
            image_path = _render_diagram(
                executable=executable,
                diagram_number=diagram_number,
                source=block.source,
                temporary_directory=temporary_directory,
                output_format=output_format,
                config_file=renderer_config,
                scale=scale,
            )
            replacements.append(
                f"{line_ending}{block.indent}![Mermaid diagram {diagram_number}]"
                f"({image_path.resolve().as_uri()}){line_ending}{line_ending}"
            )

        parts: list[str] = []
        source_offset = 0
        for block, replacement in zip(blocks, replacements, strict=True):
            parts.append(markdown_text[source_offset : block.start])
            parts.append(replacement)
            source_offset = block.end
        parts.append(markdown_text[source_offset:])

        yield "".join(parts)
