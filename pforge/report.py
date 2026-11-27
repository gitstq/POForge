"""报告渲染模块。

把审计与覆盖率结果渲染为 text / json / sarif 三种格式。
SARIF 2.1.0 输出便于 CI 系统集成与代码扫描面板展示。
"""

from __future__ import annotations

import json
from typing import Dict, List

from .audit import AuditReport
from .coverage import Coverage

_LEVEL = {"error": "error", "warning": "warning", "info": "note"}


def render_audit(report: AuditReport, fmt: str = "text") -> str:
    """渲染审计报告。"""
    if fmt == "json":
        return _audit_json(report)
    if fmt == "sarif":
        return _audit_sarif(report)
    return _audit_text(report)


def _audit_text(report: AuditReport) -> str:
    lines: List[str] = []
    lines.append("=== POForge Audit Report ===")
    lines.append(
        f"total={report.stats.get('total', 0)}  "
        f"untranslated={report.stats.get('untranslated', 0)}  "
        f"fuzzy={report.stats.get('fuzzy', 0)}  "
        f"errors={report.errors}  warnings={report.warnings}"
    )
    for issue in report.issues:
        lines.append(
            f"[{issue.severity.upper():7}] {issue.code} @#{issue.entry_index} "
            f"{issue.msgid!r}: {issue.message}"
        )
    if not report.issues:
        lines.append("No issues found.")
    return "\n".join(lines)


def _audit_json(report: AuditReport) -> str:
    data = {
        "stats": report.stats,
        "errors": report.errors,
        "warnings": report.warnings,
        "issues": [vars(i) for i in report.issues],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def _audit_sarif(report: AuditReport) -> str:
    rules_seen: Dict[str, Dict[str, str]] = {}
    results: List[Dict[str, object]] = []
    for issue in report.issues:
        if issue.code not in rules_seen:
            rules_seen[issue.code] = {
                "id": issue.code,
                "shortDescription": {"text": issue.code},
            }
        results.append({
            "ruleId": issue.code,
            "level": _LEVEL.get(issue.severity, "note"),
            "message": {"text": issue.message},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": issue.msgid or "catalog.po"},
                }
            }],
        })
    sarif = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {
                "driver": {
                    "name": "POForge",
                    "rules": list(rules_seen.values()),
                }
            },
            "results": results,
        }],
    }
    return json.dumps(sarif, ensure_ascii=False, indent=2)


def render_coverage(cov: Coverage, fmt: str = "text") -> str:
    """渲染覆盖率报告。"""
    if fmt == "json":
        return json.dumps(cov.as_dict(), ensure_ascii=False, indent=2)
    lines = [
        "=== POForge Coverage ===",
        f"language     : {cov.language or '(unspecified)'}",
        f"total        : {cov.total}",
        f"translated   : {cov.translated}",
        f"untranslated : {cov.untranslated}",
        f"fuzzy        : {cov.fuzzy}",
        f"obsolete     : {cov.obsolete}",
        f"coverage     : {cov.percent:.2f}%",
    ]
    return "\n".join(lines)
