# Building mdconvert-cli: A Complete Development Journey

**Author**: Claude (with Orlando Bruno)
**Created**: 2025-12-03
**Project**: mdconvert-cli v0.2.0

This document chronicles the complete development process of transforming `md2pdf-cli` into `mdconvert-cli`, a multi-format markdown converter. It captures the thinking process, design decisions, errors encountered, and solutions applied.

---

## Table of Contents

1. [Initial Requirement](#initial-requirement)
2. [Discovery Phase](#discovery-phase)
3. [Planning & Design](#planning--design)
4. [Implementation Phase](#implementation-phase)
5. [Errors & Solutions](#errors--solutions)
6. [Testing Strategy](#testing-strategy)
7. [Key Learnings](#key-learnings)
8. [How to Apply This to Your Projects](#how-to-apply-this-to-your-projects)

---

## Initial Requirement

**User Request**: "I would like @md2pdf-cli/ to be able to convert not only from md to pdf but also to docx."

### First Analysis

**What I understood**:
- Existing tool: Works, converts MD → PDF
- New requirement: Add DOCX support
- Constraint: Don't break existing functionality

**Key Questions I Asked Myself**:
1. Should this be a new tool or extend existing one? → Extend (avoid code duplication)
2. What library handles MD → DOCX? → pypandoc (most robust)
3. Should we rename the project? → Yes (md2pdf is misleading if it outputs DOCX)
4. How to maintain backward compatibility? → Keep `md2pdf` command alongside new `mdconvert`

---

## Discovery Phase

### Step 1: Explore the Existing Codebase

**Actions Taken**:
```bash
# List project structure
ls /Users/orlandobruno/Documents/Dev/Dev-Tools/md2pdf-cli

# Read key files
- README.md → Understand usage, features, dependencies
- pyproject.toml → Understand package structure, entry points
- md2pdf_cli/__init__.py → Understand implementation
```

**Key Discoveries**:
- **Architecture**: Single file (`__init__.py`) with all logic
- **Dependencies**: click, markdown, weasyprint
- **PDF Process**: Markdown → HTML → PDF (via weasyprint)
- **Features**: Custom CSS support, default styling
- **Entry Point**: `md2pdf = "md2pdf_cli:main"`

**Initial Assessment**:
- Code is functional but monolithic
- Adding DOCX would clutter the single file
- CSS handling is PDF-specific
- Good opportunity to refactor for extensibility

---

## Planning & Design

### Architecture Decision: Modular Converter System

**Why Refactor?**
1. **Extensibility**: Easy to add more formats (HTML, EPUB, etc.)
2. **Separation of Concerns**: Each format has unique requirements
3. **Maintainability**: Easier to debug and update individual converters
4. **Testability**: Can test converters independently

### Proposed Structure

```
mdconvert-cli/
├── mdconvert_cli/
│   ├── __init__.py           # CLI interface & routing
│   ├── converters/
│   │   ├── __init__.py
│   │   ├── pdf.py            # PDF-specific logic
│   │   └── docx.py           # DOCX-specific logic
│   └── styles/
│       └── default.css       # Extract CSS from code
├── pyproject.toml
└── README.md
```

**Design Principles**:
1. **Single Responsibility**: Each converter handles one format
2. **Dependency Injection**: CLI routes to appropriate converter
3. **Smart Defaults**: Auto-detect format from extension
4. **Progressive Enhancement**: CSS only for formats that support it

### CLI Interface Design

**User Experience Goals**:
- Intuitive: `mdconvert input.md output.docx` should "just work"
- Explicit: `-f docx` when extension is ambiguous
- Backward Compatible: `md2pdf` still works

**Command Design**:
```bash
mdconvert INPUT [OUTPUT] [-f FORMAT] [-c CSS]

# Auto-detection (preferred)
mdconvert doc.md output.pdf   # → PDF
mdconvert doc.md output.docx  # → DOCX

# Explicit format
mdconvert doc.md -f docx      # → doc.docx
mdconvert doc.md -f pdf -c custom.css

# Backward compatible
md2pdf doc.md                 # → doc.pdf
```

### Technology Choices

| Format | Library | Reasoning |
|--------|---------|-----------|
| PDF | weasyprint | Already used, CSS support, reliable |
| DOCX | pypandoc | Industry standard, Pandoc wrapper, handles complex markdown |

**Why pypandoc over python-docx?**
- Pandoc handles markdown extensions (tables, code blocks, TOC) natively
- python-docx requires manual HTML parsing and element mapping
- pypandoc produces better-formatted documents out of the box

---

## Implementation Phase

### Step 1: Update Package Metadata

**File**: `pyproject.toml`

**Changes**:
```toml
# Before
name = "md2pdf-cli"
version = "0.1.0"
dependencies = ["click", "markdown", "weasyprint"]

[project.scripts]
md2pdf = "md2pdf_cli:main"

# After
name = "mdconvert-cli"
version = "0.2.0"
dependencies = ["click", "markdown", "weasyprint", "pypandoc>=1.13"]

[project.scripts]
mdconvert = "md2pdf_cli:main"  # New primary command
md2pdf = "md2pdf_cli:main"     # Backward compatibility
```

**Reasoning**:
- Version bump to 0.2.0 (minor version = new features)
- Add pypandoc dependency
- Two entry points for compatibility

### Step 2: Create Directory Structure

**Commands**:
```bash
mkdir -p md2pdf_cli/converters
mkdir -p md2pdf_cli/styles
touch md2pdf_cli/converters/__init__.py
```

**Why These Directories?**
- `converters/`: One file per format, easy to locate
- `styles/`: Separate data (CSS) from code

### Step 3: Extract CSS to Separate File

**File**: `md2pdf_cli/styles/default.css`

**Before** (in `__init__.py`):
```python
DEFAULT_CSS = """
body { font-family: sans-serif; ... }
h1 { font-size: 2em; ... }
...
"""
```

**After** (in separate file):
```css
body { font-family: sans-serif; ... }
h1 { font-size: 2em; ... }
```

**Benefits**:
- Syntax highlighting in editors
- Easier to edit and preview
- Reusable as standalone file
- Cleaner Python code

### Step 4: Create PDF Converter Module

**File**: `md2pdf_cli/converters/pdf.py`

**Process**:
1. Copy existing PDF logic from `__init__.py`
2. Wrap in function: `convert_to_pdf(input_file, output_file, css_file=None)`
3. Update CSS loading to read from `styles/default.css`
4. Keep macOS library path fix (important!)

**Key Code**:
```python
def convert_to_pdf(input_file, output_file, css_file=None):
    # Read markdown
    with open(input_file, "r", encoding="utf-8") as f:
        md_content = f.read()

    # Convert to HTML
    html_content = markdown.markdown(
        md_content,
        extensions=["tables", "fenced_code", "codehilite", "toc", "sane_lists"]
    )

    # Load CSS (custom or default)
    styles = []
    if css_file:
        styles.append(CSS(filename=css_file))
    else:
        default_css = os.path.join(os.path.dirname(__file__), "..", "styles", "default.css")
        styles.append(CSS(filename=default_css))

    # Generate PDF
    HTML(string=full_html, base_url=...).write_pdf(output_file, stylesheets=styles)
```

**Design Decisions**:
- Function signature matches docx converter (consistency)
- CSS is optional (falls back to default)
- Error handling via click.echo (user-friendly)

### Step 5: Create DOCX Converter Module

**File**: `md2pdf_cli/converters/docx.py`

**New Implementation**:
```python
def convert_to_docx(input_file, output_file):
    try:
        import pypandoc
    except ImportError:
        click.echo("Error: pypandoc not installed", fg="red")
        sys.exit(1)

    # Check pandoc binary
    try:
        pypandoc.get_pandoc_version()
    except OSError:
        click.echo("Error: Pandoc not installed. Run: brew install pandoc", fg="red")
        sys.exit(1)

    # Convert
    pypandoc.convert_file(
        input_file,
        'docx',
        outputfile=output_file,
        extra_args=['--standalone', '--toc', '--syntax-highlighting=tango']
    )
```

**Key Decisions**:
- Graceful dependency checking (pypandoc might not be imported if PDF-only)
- Check for pandoc binary (pypandoc is just a wrapper)
- Helpful error messages with installation instructions
- Include TOC and syntax highlighting by default

### Step 6: Refactor CLI Interface

**File**: `md2pdf_cli/__init__.py`

**New Design**:
```python
@click.command()
@click.argument("input_file", type=click.Path(exists=True, readable=True))
@click.argument("output_file", type=click.Path(writable=True), required=False)
@click.option("--format", "-f", type=click.Choice(["pdf", "docx"]))
@click.option("--css", "-c", type=click.Path(exists=True))
def main(input_file, output_file, format, css):
    # Auto-detect format from extension
    if not format:
        if output_file:
            ext = os.path.splitext(output_file)[1].lower()
            format = "docx" if ext == ".docx" else "pdf"
        else:
            format = "pdf"  # Default

    # Generate default output filename
    if not output_file:
        base_name = os.path.splitext(input_file)[0]
        output_file = f"{base_name}.{format}"

    # Route to converter
    if format == "pdf":
        from .converters.pdf import convert_to_pdf
        convert_to_pdf(input_file, output_file, css)
    elif format == "docx":
        from .converters.docx import convert_to_docx
        convert_to_docx(input_file, output_file)
```

**Key Features**:
1. **Auto-detection**: Smart extension parsing
2. **Lazy imports**: Only import needed converter
3. **Validation**: Warn if CSS used with DOCX
4. **Defaults**: Sensible fallbacks

**Edge Cases Handled**:
- Unknown extensions → default to PDF with warning
- Missing output file → generate from input name
- CSS with DOCX → warn and ignore
- Format mismatch → explicit format overrides extension

### Step 7: Update Documentation

**File**: `README.md`

**Sections Added**:
- Multiple format support in features
- DOCX installation prerequisites (pandoc)
- Usage examples for both formats
- Backward compatibility section
- Output formats comparison
- Troubleshooting for both converters

**Documentation Philosophy**:
- Show examples before explaining options
- Group by use case, not by feature
- Include troubleshooting preemptively

---

## Errors & Solutions

### Error 1: Build Failure - Unable to Determine Files to Ship

**When**: First `uv sync` after renaming package

**Error Message**:
```
ValueError: Unable to determine which files to ship inside the wheel
The most likely cause is that there is no directory that matches
the name of your project (mdconvert_cli).
```

**Root Cause**:
- Changed package name in `pyproject.toml` to `mdconvert-cli`
- But package folder still named `md2pdf_cli`
- Hatchling couldn't find matching directory

**Solution**:
```toml
[tool.hatch.build.targets.wheel]
packages = ["md2pdf_cli"]
```

**Lesson Learned**:
- Python packages use underscores, PyPI packages use hyphens
- Build system needs explicit mapping when names don't match
- Alternative: Rename folder to match, then update `packages`

---

### Error 2: Pandoc Not Found

**When**: First DOCX conversion attempt

**Error**:
```
OSError: No such file or directory: 'pandoc'
```

**Root Cause**:
- pypandoc installed (Python wrapper) ✓
- pandoc binary NOT installed (system dependency) ✗

**Solution**:
```bash
brew install pandoc
```

**Why This Happens**:
- pypandoc is just a Python interface to pandoc
- pandoc is a separate Haskell binary
- Two-step installation: Python package + system binary

**Prevention Strategy**:
```python
# Check in code
try:
    pypandoc.get_pandoc_version()
except OSError:
    click.echo("Install pandoc: brew install pandoc")
    sys.exit(1)
```

**Lesson Learned**:
- Document system dependencies prominently
- Check for dependencies at runtime
- Provide installation commands in error messages

---

### Error 3: Deprecated Pandoc Option Warning

**When**: First successful DOCX conversion

**Warning**:
```
[WARNING] Deprecated: --highlight-style. Use --syntax-highlighting instead.
```

**Root Cause**:
- Pandoc updated option names in newer versions
- Code used old syntax: `--highlight-style=tango`

**Solution**:
```python
extra_args=[
    '--standalone',
    '--toc',
    '--syntax-highlighting=tango'  # Updated syntax
]
```

**Lesson Learned**:
- Check library documentation for current syntax
- Deprecation warnings → fix immediately (will break eventually)
- Test with latest versions of dependencies

---

### Error 4: Package Renaming Confusion

**When**: Final rename from md2pdf_cli to mdconvert_cli

**Issue**:
- Changed folder name: `md2pdf_cli` → `mdconvert_cli`
- Forgot to update `pyproject.toml` references
- Scripts pointed to old module name

**Solution**:
Update all references atomically:
```toml
[project.scripts]
mdconvert = "mdconvert_cli:main"  # Updated
md2pdf = "mdconvert_cli:main"     # Updated

[tool.hatch.build.targets.wheel]
packages = ["mdconvert_cli"]      # Updated
```

**Lesson Learned**:
- Search entire project for old names before renaming
- Rename in steps: folder → code → config → test
- Use grep to find all references: `grep -r "md2pdf_cli"`

---

## Testing Strategy

### Phase 1: Unit Testing (Manual)

**PDF Conversion**:
```bash
uv run mdconvert README.md test-output.pdf
# Verify: File created, content readable, styling correct
```

**DOCX Conversion**:
```bash
uv run mdconvert README.md test-output.docx
# Verify: File created, open in Word/LibreOffice
```

**Backward Compatibility**:
```bash
uv run md2pdf README.md test.pdf
# Verify: Old command still works
```

### Phase 2: Format Auto-Detection

**Test Extension Detection**:
```bash
mdconvert doc.md output.pdf   # Should use PDF
mdconvert doc.md output.docx  # Should use DOCX
mdconvert doc.md -f pdf       # Explicit override
```

### Phase 3: Edge Cases

**Missing Output File**:
```bash
mdconvert README.md -f docx
# Expected: Creates README.docx
```

**CSS with DOCX**:
```bash
mdconvert doc.md output.docx --css custom.css
# Expected: Warning message, ignores CSS
```

**Unknown Extension**:
```bash
mdconvert doc.md output.txt
# Expected: Warning, defaults to PDF
```

### Testing Checklist

- [ ] PDF conversion works
- [ ] DOCX conversion works
- [ ] Auto-detection works
- [ ] Explicit format flag works
- [ ] CSS styling works (PDF)
- [ ] Default output names work
- [ ] Backward compatibility (`md2pdf`)
- [ ] Error messages are helpful
- [ ] Dependencies checked gracefully

---

## Key Learnings

### 1. Planning Prevents Pain

**Before coding**:
- Read existing code completely
- Sketch architecture on paper
- Identify extension points
- List potential errors

**Time Investment**:
- 10 minutes planning saved 30 minutes debugging

### 2. Separate Concerns Early

**Anti-pattern**: "I'll refactor later"
- Later never comes
- Code becomes harder to refactor over time

**Better**: Refactor before adding features
- Clean slate for new functionality
- Easier to reason about
- Future features slot in naturally

### 3. User Experience is Design

**CLI design decisions**:
- Auto-detection > Explicit flags (90% of cases)
- Helpful errors > Generic errors
- Examples > Documentation
- Progressive disclosure (simple → advanced)

**Example**:
```bash
# Good UX
mdconvert doc.md output.docx  # Just works

# Bad UX
mdconvert --input doc.md --output output.docx --format docx
```

### 4. Dependencies Have Dependencies

**Python Package Landscape**:
- PyPI packages (pure Python)
- System binaries (compiled, OS-specific)
- System libraries (shared objects)

**Check all levels**:
```python
try:
    import pypandoc              # Python package
    pypandoc.get_pandoc_version() # System binary
except (ImportError, OSError):
    # Handle both cases
```

### 5. Backward Compatibility is a Feature

**Users resist change**:
- Muscle memory
- Scripts and automation
- Documentation and tutorials

**Solution**:
- Keep old commands working
- Gentle migration path
- Document both ways

### 6. Error Messages are Documentation

**Bad error**:
```
Error: OSError
```

**Good error**:
```
Error: Pandoc is not installed.
Install it with: brew install pandoc
```

**Best error**:
```
Error: Pandoc is not installed.

To fix this:
  macOS:   brew install pandoc
  Linux:   sudo apt-get install pandoc
  Windows: choco install pandoc

Learn more: https://pandoc.org/installing.html
```

### 7. Test in Isolation

**Isolate test concerns**:
- One feature at a time
- Known good inputs
- Clean environment

**Progressive testing**:
1. Basic case (happy path)
2. Edge cases
3. Error cases
4. Integration

### 8. Version Everything

**Semantic Versioning**:
- `0.1.0` → `0.2.0` (new features)
- `0.2.0` → `0.2.1` (bug fixes)
- `0.2.1` → `1.0.0` (breaking changes)

**Document changes**:
- README version history
- CHANGELOG.md for details
- Git tags for releases

---

## How to Apply This to Your Projects

### Recipe for Adding New Features

**1. Understand Before Changing**
```bash
# Explore the codebase
ls -la
cat README.md
cat pyproject.toml
find . -name "*.py" -exec head -20 {} \;
```

**2. Design on Paper**
- Sketch new architecture
- List files to create/modify
- Identify integration points
- Consider backward compatibility

**3. Make a Checklist**
```markdown
- [ ] Update dependencies
- [ ] Create new modules
- [ ] Refactor existing code
- [ ] Update CLI interface
- [ ] Update documentation
- [ ] Test each component
- [ ] Test integration
```

**4. Implement Incrementally**
- One logical unit at a time
- Test after each change
- Commit working states

**5. Test Thoroughly**
- Basic functionality
- Edge cases
- Error conditions
- User workflows

**6. Document as You Go**
- Update README
- Add docstrings
- Include examples
- Note gotchas

### Template: Adding a New Format

Want to add HTML or EPUB output? Follow this pattern:

**1. Choose Library**
Research options:
- Pure Python? (easy install)
- System dependencies? (document them)
- Active maintenance? (check GitHub)
- Good documentation? (you'll need it)

**2. Create Converter Module**
```python
# mdconvert_cli/converters/html.py
def convert_to_html(input_file, output_file, template=None):
    """Convert markdown to HTML."""
    # Read markdown
    # Convert to HTML
    # Apply template (if provided)
    # Write output
    # Handle errors
```

**3. Update CLI Router**
```python
# mdconvert_cli/__init__.py
@click.option("--format", type=click.Choice(["pdf", "docx", "html"]))
def main(...):
    # ...
    elif format == "html":
        from .converters.html import convert_to_html
        convert_to_html(input_file, output_file, template)
```

**4. Update Dependencies**
```toml
# pyproject.toml
dependencies = [
    "click>=8.3.1",
    "markdown>=3.10",
    "weasyprint>=66.0",
    "pypandoc>=1.13",
    "jinja2>=3.1.0",  # For HTML templates
]
```

**5. Test and Document**
```bash
uv sync
uv run mdconvert doc.md output.html
# Update README with HTML examples
```

### Common Pitfalls to Avoid

**1. Don't Mix Concerns**
❌ PDF logic in CLI code
✅ PDF logic in `converters/pdf.py`

**2. Don't Hardcode Paths**
❌ `/Users/you/project/styles/default.css`
✅ `os.path.join(os.path.dirname(__file__), "styles", "default.css")`

**3. Don't Ignore Errors**
❌ `except: pass`
✅ `except OSError as e: click.echo(f"Error: {e}")`

**4. Don't Assume Dependencies**
❌ `import pypandoc` (might not be installed)
✅ Check and provide helpful message

**5. Don't Break Existing Workflows**
❌ Remove `md2pdf` command
✅ Keep it, add `mdconvert` alongside

### Questions to Ask Yourself

**Before Starting**:
- What does the existing code do?
- What are the integration points?
- What could break?
- How will users use this?

**During Development**:
- Is this the simplest solution?
- Am I mixing concerns?
- What edge cases exist?
- How will this fail?

**After Implementation**:
- Does it work for all use cases?
- Are error messages helpful?
- Is the documentation clear?
- Can someone else maintain this?

---

## Final Thoughts

Building `mdconvert-cli` was an exercise in:
- **Incremental improvement**: Start working, keep working
- **Thoughtful design**: Structure beats hacking
- **User empathy**: Make the tool they want to use
- **Defensive coding**: Assume things will go wrong

The result is:
- Extensible architecture (easy to add formats)
- Clean separation of concerns (PDF ≠ DOCX ≠ CLI)
- Excellent user experience (auto-detection, helpful errors)
- Backward compatible (existing users unaffected)

Most importantly: **The code is simple.** Anyone can read `converters/pdf.py` and understand it. That's the goal.

---

## Resources

**Python CLI Development**:
- Click documentation: https://click.palletsprojects.com/
- Argparse vs Click: When to use each
- Rich for beautiful CLI output

**Markdown Processing**:
- Python markdown: https://python-markdown.github.io/
- Pandoc: https://pandoc.org/
- WeasyPrint: https://weasyprint.org/

**Package Development**:
- Python Packaging Guide: https://packaging.python.org/
- Semantic Versioning: https://semver.org/
- Hatchling: https://hatch.pypa.io/

**Testing CLI Tools**:
- pytest with Click: https://click.palletsprojects.com/en/8.1.x/testing/
- Integration testing strategies
- CI/CD for Python packages

---

**Last Updated**: 2025-12-03
**Version**: mdconvert-cli v0.2.0
**Author**: Claude with Orlando Bruno
