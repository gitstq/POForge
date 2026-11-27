# POForge

> Zero-dependency · Offline-first · Deterministic GNU gettext toolkit

[简体中文](README.md) · [繁體中文](README_zh-TW.md)

---

## 🎉 Introduction

**POForge** is a GNU gettext toolkit built purely on the Python standard library. It parses, validates, measures, merges and compiles `.po` / `.pot` / `.mo` catalogs. It was born from a real pain point: translation catalogs often sit neglected in the corners of CI pipelines, with no tool that is **dependency-free, offline-capable, and deterministic** enough to guard their quality.

Compared with similar libraries, POForge is positioned as an **executable guard for translation quality** — it does more than read and write files: it proactively catches placeholder mismatches, leftover fuzzy entries, untranslated strings and other issues that cause production incidents, and reports them in a CI-friendly way (exit codes + SARIF).

- 🧩 **Zero dependencies**: standard library only; copy and run, no network, no pip install.
- 🔒 **Offline-first**: everything runs locally; no translation content is ever uploaded.
- 🎯 **Deterministic**: identical input always yields byte-identical output, safe for version control.

## ✨ Features

- 📖 **Full parsing**: multi-line strings, escapes, context (`msgctxt`), plurals, `#~` obsolete entries and header metadata.
- 🧪 **Quality auditing**: 8 rule types covering missing/extra placeholders, leftover fuzzy flags, duplicate `msgid`, missing plural forms.
- 📊 **Coverage stats**: precise translation rate, separating untranslated from fuzzy, with language label.
- 🔀 **Smart merge**: update a PO from a POT template, preserving existing translations and auto-obsoleting removed entries.
- ⚙️ **MO compile/decompile**: pure `struct` implementation of the GNU MO binary format, little/big endian and plurals supported.
- 🤖 **CI-native**: `--fail-on-error` gate + SARIF 2.1.0 reports that plug into code-scanning dashboards.
- 🌐 **Trilingual docs**: Simplified Chinese / Traditional Chinese / English in native-quality prose.

## 🚀 Quick Start

**Requirements**: Python 3.8+ (no third-party packages)

```bash
# Clone the repo (or just copy the pforge/ directory)
git clone https://github.com/gitstq/POForge.git
cd POForge

# Check version
python3.11 -m pforge version

# Audit translation quality
python3.11 -m pforge audit locale/zh_CN/LC_MESSAGES/messages.po

# Show coverage
python3.11 -m pforge coverage locale/zh_CN/LC_MESSAGES/messages.po
```

No installation needed: every command works via `python3.11 -m pforge`.

## 📖 Usage Guide

### Command line

```bash
# Parse into a JSON manifest
python3.11 -m pforge parse messages.po -o manifest.json

# Audit to SARIF (for CI)
python3.11 -m pforge audit messages.po -f sarif -o report.sarif

# CI gate: exit code 1 when error-level issues exist
python3.11 -m pforge audit messages.po --fail-on-error

# Compile to MO binary
python3.11 -m pforge compile messages.po -o messages.mo

# Decompile MO back to PO
python3.11 -m pforge decompile messages.mo -o restored.po

# Update a PO from a POT template
python3.11 -m pforge merge messages.pot messages.po -o updated.po

# Normalize formatting
python3.11 -m pforge format messages.po -o formatted.po --width 78
```

### Python library

```python
from pforge import parse, audit, coverage, compile_mo

with open("messages.po", encoding="utf-8") as f:
    catalog = parse(f.read())

cov = coverage(catalog)
print(f"Coverage: {cov.percent:.2f}%")

report = audit(catalog)
for issue in report.issues:
    print(f"[{issue.severity}] {issue.code}: {issue.message}")

with open("messages.mo", "wb") as f:
    f.write(compile_mo(catalog))
```

### Audit rules

| Code | Severity | Meaning |
|------|----------|---------|
| `E_DUPLICATE` | error | Duplicate `msgid` |
| `E_UNTRANSLATED` | error | Empty or missing translation |
| `E_PLURAL` | error | Too few plural forms |
| `E_PLACEHOLDER_MISSING` | error | Placeholder missing in translation |
| `W_PLACEHOLDER_EXTRA` | warning | Extra placeholder in translation |
| `W_FUZZY` | warning | Leftover fuzzy flag |

## 💡 Design & Iteration

This project strictly references the **product logic** of the community classic `polib` (PO/POT/MO support), but the code is written from scratch with the following differentiators:

1. **Performance**: single linear-scan parser; placeholder auditing uses multiset comparison at O(n).
2. **Features**: adds placeholder consistency auditing, SARIF output, CI exit-code gate and deterministic serialization — capabilities a pure read/write library lacks.
3. **Compatibility**: Python 3.8+, little/big-endian MO, plurals, context and obsolete entries covered.
4. **Usability**: dual library + CLI form; `python -m pforge` runs with zero install.
5. **Quality**: fixes common pitfalls in similar tools — comment lines misread as standalone entries, lost plural forms on MO decompile — with 28 unit tests covering everything.

> Self-test standard: all 28 unit tests pass, covering parser edges, serialization round-trips, MO round-trips, audit rules, coverage, merge and every CLI subcommand.

## 📦 Packaging & Deployment

POForge is a **library project** — no Release needed; integrate it directly as a Python package:

```bash
python3.11 -m unittest discover -s tests -v   # run tests
pip install .                                  # local install (optional)
python3.11 -m pip install build && python3.11 -m build   # build distributions
```

**Integration example**: copy the `pforge/` directory into your project, or `pip install git+https://github.com/gitstq/POForge.git`, then add to CI:

```yaml
- name: Audit translations
  run: python -m pforge audit locale/zh_CN/LC_MESSAGES/messages.po --fail-on-error
```

## 🤝 Contributing

Contributions are welcome — please read [CONTRIBUTING.md](CONTRIBUTING.md) first. We follow the Angular commit convention (`feat` / `fix` / `docs` / `refactor` / `test`) and require unit tests for all changes. Keep it dependency-free, deterministic and keep all three READMEs in sync.

## 📄 License

Released under the [MIT License](LICENSE). Copyright © 2026 gitstq.
