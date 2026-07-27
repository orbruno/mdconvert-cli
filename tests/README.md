# Tests

This folder contains the automated verification suite for `mdconvert-cli`.

- `test_mermaid.py`: Fence scanning, renderer process contract, and cleanup.
- `test_cli.py`: Command options, forwarding, validation, and compatibility.
- `test_pdf.py`: PDF integration boundary, source-relative assets, and failure safety.
- [integration/](integration/README.md): Conditional tests using local system executables.

Run the complete suite with:

```bash
uv run pytest
```

Author: Orlando Bruno
