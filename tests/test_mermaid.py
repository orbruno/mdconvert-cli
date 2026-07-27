"""Tests for local Mermaid preprocessing."""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlparse

import pytest

import mdconvert_cli.mermaid as mermaid
from mdconvert_cli.mermaid import MermaidRenderError, render_mermaid_blocks


def _image_paths(markdown_text: str) -> list[Path]:
    paths: list[Path] = []
    for line in markdown_text.splitlines():
        if not line.lstrip().startswith("![Mermaid diagram "):
            continue
        uri = line.rsplit("(", maxsplit=1)[1].removesuffix(")")
        paths.append(Path(unquote(urlparse(uri).path)))
    return paths


def _fake_renderer(
    calls: list[tuple[list[str], dict[str, object]]],
    bodies: list[str],
    *,
    fail_on: int | None = None,
    create_output: bool = True,
):
    def run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append((command, kwargs))
        input_path = Path(command[command.index("--input") + 1])
        output_path = Path(command[command.index("--output") + 1])
        bodies.append(input_path.read_text(encoding="utf-8"))

        if fail_on == len(calls):
            raise subprocess.CalledProcessError(
                1,
                command,
                output="",
                stderr=(
                    "Parse error near diagram source\n"
                    "    at Renderer.render (renderer.js:1:1)"
                ),
            )

        if create_output:
            if output_path.suffix == ".svg":
                output_path.write_text(
                    '<svg xmlns="http://www.w3.org/2000/svg">'
                    '<text x="0" y="12">Rendered</text></svg>',
                    encoding="utf-8",
                )
            else:
                output_path.write_bytes(b"PNG")

        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    return run


def _unexpected_call(*args: object, **kwargs: object) -> None:
    del args, kwargs
    pytest.fail("The Mermaid renderer path must not be used")


@pytest.mark.parametrize(
    "markdown_text",
    [
        "# Plain document\n\nNo diagrams.\n",
        "# Windows lines\r\n\r\nNo diagrams.\r\n",
        "````markdown\n```mermaid\ngraph TD\n```\n````\n",
        "```python\nprint('mermaid')\n",
    ],
)
def test_no_mermaid_is_exact_noop_without_discovery_or_tempdir(
    monkeypatch: pytest.MonkeyPatch,
    markdown_text: str,
) -> None:
    monkeypatch.setattr(mermaid.shutil, "which", _unexpected_call)
    monkeypatch.setattr(mermaid, "TemporaryDirectory", _unexpected_call)
    monkeypatch.setattr(mermaid.subprocess, "run", _unexpected_call)

    with render_mermaid_blocks(markdown_text) as processed:
        assert processed == markdown_text


def test_disabled_mermaid_is_exact_noop(monkeypatch: pytest.MonkeyPatch) -> None:
    markdown_text = "```mermaid\ngraph TD\n  A-->B\n```\n"
    monkeypatch.setattr(mermaid.shutil, "which", _unexpected_call)
    monkeypatch.setattr(mermaid, "TemporaryDirectory", _unexpected_call)
    monkeypatch.setattr(mermaid.subprocess, "run", _unexpected_call)

    with render_mermaid_blocks(markdown_text, enabled=False) as processed:
        assert processed == markdown_text


def test_multiple_mixed_fences_render_in_order_and_skip_literal_example(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    markdown_text = """# Diagrams

````markdown
```mermaid
graph TD
  Ignored-->Literal
```
````

```mermaid title
graph TD
  A-->B
```

~~~MERMAID
sequenceDiagram
  Alpha->>Beta: Hello
~~~
"""
    calls: list[tuple[list[str], dict[str, object]]] = []
    bodies: list[str] = []
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/opt/tools/mmdc")
    monkeypatch.setattr(
        mermaid.subprocess,
        "run",
        _fake_renderer(calls, bodies),
    )

    with render_mermaid_blocks(markdown_text) as processed:
        generated_paths = _image_paths(processed)
        assert len(generated_paths) == 2
        assert all(path.is_file() for path in generated_paths)
        assert "Ignored-->Literal" in processed
        assert "A-->B" not in processed
        assert "Alpha->>Beta" not in processed
        assert [path.name for path in generated_paths] == [
            "diagram-1.svg",
            "diagram-2.svg",
        ]

    assert bodies == [
        "graph TD\n  A-->B\n",
        "sequenceDiagram\n  Alpha->>Beta: Hello\n",
    ]
    assert len(calls) == 2
    assert all(not path.exists() for path in generated_paths)


def test_indented_fence_deindents_content_like_commonmark(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    markdown_text = "  ```mermaid\n  graph TD\n    A-->B\n  ```\n"
    calls: list[tuple[list[str], dict[str, object]]] = []
    bodies: list[str] = []
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(
        mermaid.subprocess,
        "run",
        _fake_renderer(calls, bodies),
    )

    with render_mermaid_blocks(markdown_text):
        pass

    assert bodies == ["graph TD\n  A-->B\n"]


def test_long_fence_ignores_short_or_wrong_closers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    markdown_text = """````mermaid
graph TD
```
~~~
```` trailing
A-->B
  ````` \t
"""
    calls: list[tuple[list[str], dict[str, object]]] = []
    bodies: list[str] = []
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(
        mermaid.subprocess,
        "run",
        _fake_renderer(calls, bodies),
    )

    with render_mermaid_blocks(markdown_text):
        pass

    assert bodies == ["graph TD\n```\n~~~\n```` trailing\nA-->B\n"]


def test_unclosed_non_mermaid_fence_consumes_to_eof(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    markdown_text = """```text
literal example
```mermaid
graph TD
  A-->B
```
"""
    monkeypatch.setattr(mermaid.shutil, "which", _unexpected_call)
    monkeypatch.setattr(mermaid, "TemporaryDirectory", _unexpected_call)

    with render_mermaid_blocks(markdown_text) as processed:
        assert processed == markdown_text


def test_invalid_backtick_info_does_not_hide_later_mermaid(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    markdown_text = """```bad`info
not a valid opening fence
```mermaid
graph TD
  A-->B
```
"""
    calls: list[tuple[list[str], dict[str, object]]] = []
    bodies: list[str] = []
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(
        mermaid.subprocess,
        "run",
        _fake_renderer(calls, bodies),
    )

    with render_mermaid_blocks(markdown_text):
        pass

    assert bodies == ["graph TD\n  A-->B\n"]


def test_crlf_fence_is_detected_without_carriage_return_leakage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    markdown_text = "Before\r\n```mermaid\r\ngraph TD\r\n  A-->B\r\n```\r\nAfter\r\n"
    calls: list[tuple[list[str], dict[str, object]]] = []
    bodies: list[str] = []
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(
        mermaid.subprocess,
        "run",
        _fake_renderer(calls, bodies),
    )

    with render_mermaid_blocks(markdown_text) as processed:
        assert processed.startswith("Before\r\n")
        assert processed.endswith("After\r\n")
        assert "\r\n\r\n" in processed

    assert bodies == ["graph TD\n  A-->B\n"]


def test_replacement_is_a_standalone_markdown_image(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    markdown_text = "Before\n```mermaid\ngraph TD\n  A-->B\n```\nAfter\n"
    calls: list[tuple[list[str], dict[str, object]]] = []
    bodies: list[str] = []
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(
        mermaid.subprocess,
        "run",
        _fake_renderer(calls, bodies),
    )

    with render_mermaid_blocks(markdown_text) as processed:
        assert processed.startswith("Before\n\n![Mermaid diagram 1]")
        assert processed.endswith("\n\nAfter\n")


def test_png_config_scale_and_space_paths_are_separate_arguments(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    spaced_root = tmp_path / "temporary root with spaces"
    spaced_root.mkdir()
    config_path = tmp_path / "config with spaces.json"
    config_path.write_text('{"theme": "neutral"}', encoding="utf-8")
    executable = "/opt/tools with spaces/mmdc"
    calls: list[tuple[list[str], dict[str, object]]] = []
    bodies: list[str] = []

    monkeypatch.setattr(mermaid.shutil, "which", lambda name: executable)
    monkeypatch.setattr(
        mermaid,
        "TemporaryDirectory",
        lambda *, prefix: tempfile.TemporaryDirectory(
            prefix=prefix,
            dir=spaced_root,
        ),
    )
    monkeypatch.setattr(
        mermaid.subprocess,
        "run",
        _fake_renderer(calls, bodies),
    )

    with render_mermaid_blocks(
        "```mermaid\ngraph TD\n  A-->B\n```\n",
        output_format="png",
        config_file=config_path,
        scale=2.5,
    ) as processed:
        image_path = _image_paths(processed)[0]
        assert image_path.suffix == ".png"
        assert " " in str(image_path)

    command, kwargs = calls[0]
    assert command[0] == executable
    assert command[command.index("--configFile") + 1] == str(config_path.resolve())
    assert command[command.index("--scale") + 1] == "2.5"
    assert command[command.index("--outputFormat") + 1] == "png"
    assert all(not (argument.startswith('"') or argument.endswith('"')) for argument in command)
    assert kwargs == {
        "check": True,
        "capture_output": True,
        "text": True,
        "shell": False,
    }


def test_svg_merges_user_config_and_forces_vector_compatible_labels(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    user_config = tmp_path / "user-config.json"
    user_config.write_text(
        '{"theme": "dark", "htmlLabels": true, "flowchart": {"curve": "basis"}}',
        encoding="utf-8",
    )
    observed_configs: list[dict[str, object]] = []
    effective_paths: list[Path] = []

    def render(
        command: list[str],
        **kwargs: object,
    ) -> subprocess.CompletedProcess[str]:
        del kwargs
        config_path = Path(command[command.index("--configFile") + 1])
        effective_paths.append(config_path)
        observed_configs.append(
            json.loads(config_path.read_text(encoding="utf-8"))
        )
        output_path = Path(command[command.index("--output") + 1])
        output_path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg"/>',
            encoding="utf-8",
        )
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(mermaid.subprocess, "run", render)

    with render_mermaid_blocks(
        "```mermaid\ngraph TD\n  A-->B\n```\n",
        config_file=user_config,
    ):
        assert effective_paths[0].is_file()
        assert effective_paths[0] != user_config

    assert observed_configs == [
        {
            "theme": "dark",
            "htmlLabels": False,
            "flowchart": {"curve": "basis"},
        }
    ]
    assert json.loads(user_config.read_text(encoding="utf-8"))["htmlLabels"] is True
    assert not effective_paths[0].exists()


def test_svg_uses_compatibility_config_without_user_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed_configs: list[dict[str, object]] = []

    def render(
        command: list[str],
        **kwargs: object,
    ) -> subprocess.CompletedProcess[str]:
        del kwargs
        config_path = Path(command[command.index("--configFile") + 1])
        observed_configs.append(
            json.loads(config_path.read_text(encoding="utf-8"))
        )
        output_path = Path(command[command.index("--output") + 1])
        output_path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg"/>',
            encoding="utf-8",
        )
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(mermaid.subprocess, "run", render)

    with render_mermaid_blocks("```mermaid\ngraph TD\n  A-->B\n```\n"):
        pass

    assert observed_configs == [{"htmlLabels": False}]


def test_missing_mmdc_reports_dependency_without_creating_tempdir(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: None)
    monkeypatch.setattr(mermaid, "TemporaryDirectory", _unexpected_call)
    monkeypatch.setattr(mermaid.subprocess, "run", _unexpected_call)

    with pytest.raises(
        MermaidRenderError,
        match=r"mmdc.*@mermaid-js/mermaid-cli",
    ):
        with render_mermaid_blocks("```mermaid\ngraph TD\n```\n"):
            pass


def test_second_diagram_failure_reports_ordinal_and_cleans_tempdir(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    markdown_text = """```mermaid
graph TD
  A-->B
```
```mermaid
this is invalid
```
```mermaid
graph TD
  C-->D
```
"""
    calls: list[tuple[list[str], dict[str, object]]] = []
    bodies: list[str] = []
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(
        mermaid.subprocess,
        "run",
        _fake_renderer(calls, bodies, fail_on=2),
    )

    with pytest.raises(
        MermaidRenderError,
        match=r"diagram 2.*Parse error",
    ) as error:
        with render_mermaid_blocks(markdown_text):
            pytest.fail("The context must not yield after a renderer failure")

    assert "Renderer.render" not in str(error.value)
    temporary_directories = {
        Path(command[command.index("--input") + 1]).parent
        for command, _ in calls
    }
    assert len(calls) == 2
    assert all(not path.exists() for path in temporary_directories)


def test_success_without_output_is_failure_and_cleans_tempdir(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[list[str], dict[str, object]]] = []
    bodies: list[str] = []
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(
        mermaid.subprocess,
        "run",
        _fake_renderer(calls, bodies, create_output=False),
    )

    with pytest.raises(MermaidRenderError, match="produced no image output"):
        with render_mermaid_blocks("```mermaid\ngraph TD\n```\n"):
            pass

    temporary_directory = Path(
        calls[0][0][calls[0][0].index("--input") + 1]
    ).parent
    assert not temporary_directory.exists()


def test_spawn_oserror_identifies_diagram(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")

    def deny_process(command: list[str], **kwargs: object) -> None:
        del command, kwargs
        raise PermissionError("permission denied")

    monkeypatch.setattr(mermaid.subprocess, "run", deny_process)

    with pytest.raises(
        MermaidRenderError,
        match=r"diagram 1.*could not start mmdc.*permission denied",
    ):
        with render_mermaid_blocks("```mermaid\ngraph TD\n```\n"):
            pass


def test_temp_assets_are_removed_when_context_body_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[list[str], dict[str, object]]] = []
    bodies: list[str] = []
    monkeypatch.setattr(mermaid.shutil, "which", lambda name: "/usr/bin/mmdc")
    monkeypatch.setattr(
        mermaid.subprocess,
        "run",
        _fake_renderer(calls, bodies),
    )

    generated_path: Path | None = None
    with pytest.raises(RuntimeError, match="downstream failure"):
        with render_mermaid_blocks(
            "```mermaid\ngraph TD\n  A-->B\n```\n"
        ) as processed:
            generated_path = _image_paths(processed)[0]
            assert generated_path.exists()
            raise RuntimeError("downstream failure")

    assert generated_path is not None
    assert not generated_path.exists()


@pytest.mark.parametrize("scale", [0, -1.0, math.nan, math.inf, -math.inf])
def test_scale_must_be_positive(
    monkeypatch: pytest.MonkeyPatch,
    scale: float,
) -> None:
    monkeypatch.setattr(mermaid.shutil, "which", _unexpected_call)

    with pytest.raises(MermaidRenderError, match="finite number greater than zero"):
        with render_mermaid_blocks(
            "```mermaid\ngraph TD\n```\n",
            scale=scale,
        ):
            pass
