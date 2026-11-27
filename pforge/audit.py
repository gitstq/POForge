"""翻译质量审计引擎（POForge 差异化核心）。

检测：占位符不一致、fuzzy 残留、未翻译条目、重复 msgid、
可疑空译文、复数形式缺失。全部为确定性规则，零依赖。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

from .model import Catalog, Entry

# 占位符模式：printf(%s/%d/%1$s)、Python 命名({name})、百分号命名(%(name)s)
_PLACEHOLDERS = [
    re.compile(r"%\d*\$?[a-zA-Z]"),        # %s, %1$s, %d
    re.compile(r"%\([^)]+\)[a-zA-Z]"),     # %(name)s
    re.compile(r"\{[^{}]+\}"),             # {name}, {0}
]


@dataclass
class Issue:
    """单条审计问题。"""

    code: str                 # 规则代码
    severity: str             # error / warning / info
    message: str              # 描述
    entry_index: int          # 条目序号
    msgid: str                # 原文（截断）
    context: Optional[str] = None


@dataclass
class AuditReport:
    """审计结果集合。"""

    issues: List[Issue] = field(default_factory=list)
    stats: Dict[str, int] = field(default_factory=dict)

    @property
    def errors(self) -> int:
        return sum(1 for i in self.issues if i.severity == "error")

    @property
    def warnings(self) -> int:
        return sum(1 for i in self.issues if i.severity == "warning")


def placeholders(text: str) -> List[str]:
    """提取文本中的占位符列表（保留出现顺序与重复）。"""
    found: List[str] = []
    for pattern in _PLACEHOLDERS:
        found.extend(pattern.findall(text))
    return found


def _multiset(items: List[str]) -> Dict[str, int]:
    result: Dict[str, int] = {}
    for item in items:
        result[item] = result.get(item, 0) + 1
    return result


def audit(catalog: Catalog, *, check_placeholders: bool = True,
          check_fuzzy: bool = True, check_untranslated: bool = True,
          check_duplicates: bool = True) -> AuditReport:
    """执行审计。

    Args:
        catalog: 输入目录。
        check_placeholders: 检查占位符一致性。
        check_fuzzy: 报告 fuzzy 残留。
        check_untranslated: 报告未翻译条目。
        check_duplicates: 报告重复 msgid。

    Returns:
        AuditReport，含问题列表与统计。
    """
    report = AuditReport()
    entries = catalog.translatable
    seen: Dict[tuple, int] = {}
    untranslated = 0
    fuzzy_count = 0
    plural_missing = 0

    for idx, entry in enumerate(entries):
        snippet = entry.msgid[:60].replace("\n", "\\n")

        if check_duplicates:
            if entry.key in seen:
                report.issues.append(Issue(
                    "E_DUPLICATE", "error",
                    f"重复条目（首次出现在第 {seen[entry.key]} 条）",
                    idx, snippet, entry.msgctxt,
                ))
            else:
                seen[entry.key] = idx

        if entry.fuzzy:
            fuzzy_count += 1
            if check_fuzzy:
                report.issues.append(Issue(
                    "W_FUZZY", "warning",
                    "fuzzy 标记未清除，译文不会被运行时使用",
                    idx, snippet, entry.msgctxt,
                ))

        if not entry.translated:
            untranslated += 1
            if check_untranslated:
                reason = "fuzzy 条目视为未翻译" if entry.fuzzy else "译文为空或缺失"
                if entry.fuzzy and not check_fuzzy:
                    continue  # 已由 fuzzy 规则单独报告，避免重复
                report.issues.append(Issue(
                    "E_UNTRANSLATED", "error", reason,
                    idx, snippet, entry.msgctxt,
                ))

        if entry.has_plural and len(entry.msgstr_plural) < 2:
            plural_missing += 1
            report.issues.append(Issue(
                "E_PLURAL", "error",
                f"复数形式仅 {len(entry.msgstr_plural)} 个（至少 2 个）",
                idx, snippet, entry.msgctxt,
            ))

        if check_placeholders and entry.translated:
            _check_placeholders(report, idx, entry, snippet)

    report.stats = {
        "total": len(entries),
        "untranslated": untranslated,
        "fuzzy": fuzzy_count,
        "plural_missing": plural_missing,
    }
    return report


def _check_placeholders(report: AuditReport, idx: int, entry: Entry,
                        snippet: str) -> None:
    """比较原文与译文的占位符多重集合。"""
    sources = placeholders(entry.msgid)
    if entry.has_plural:
        sources += placeholders(entry.msgid_plural or "")
        targets: List[str] = []
        for form in entry.msgstr_plural.values():
            targets += placeholders(form)
    else:
        targets = placeholders(entry.msgstr)

    src = _multiset(sources)
    tgt = _multiset(targets)

    missing = {k: v for k, v in src.items() if tgt.get(k, 0) < v}
    extra = {k: v for k, v in tgt.items() if src.get(k, 0) < v}

    if missing:
        report.issues.append(Issue(
            "E_PLACEHOLDER_MISSING", "error",
            "译文缺少占位符: " + ", ".join(f"{k}×{v}" for k, v in sorted(missing.items())),
            idx, snippet, entry.msgctxt,
        ))
    if extra:
        report.issues.append(Issue(
            "W_PLACEHOLDER_EXTRA", "warning",
            "译文多出占位符: " + ", ".join(f"{k}×{v}" for k, v in sorted(extra.items())),
            idx, snippet, entry.msgctxt,
        ))
