"""PO/POT 确定性序列化器。

将 Catalog 还原为规范化的 PO 文本。输出稳定、可复现，
同一 Catalog 永远得到逐字节一致的文本（便于 diff 与版本控制）。
"""

from __future__ import annotations

from typing import List

from .model import Catalog, Entry

# 需要转义的字符映射
_ESCAPE = {
    "\\": "\\\\", '"': '\\"', "\n": "\\n", "\t": "\\t",
    "\r": "\\r", "\a": "\\a", "\b": "\\b", "\f": "\\f", "\v": "\\v",
}


def escape(text: str) -> str:
    """把 Python 字符串转义为 gettext PO 字面量内容（不含外层引号）。"""
    out: List[str] = []
    for ch in text:
        mapped = _ESCAPE.get(ch)
        if mapped is not None:
            out.append(mapped)
        elif ord(ch) < 32 or ord(ch) == 127:
            out.append("\\x%02x" % ord(ch))
        else:
            out.append(ch)
    return "".join(out)


def _quoted(text: str) -> str:
    return '"%s"' % escape(text)


def serialize(catalog: Catalog, *, width: int = 78) -> str:
    """把 Catalog 序列化为 PO 文本。

    Args:
        catalog: 输入目录。
        width: 单行最大宽度（超过则拆为多行续行）。

    Returns:
        规范化 PO 文本，以换行结尾。
    """
    blocks: List[str] = []
    for entry in catalog.entries:
        blocks.append(_serialize_entry(entry, width=width))
    text = "\n\n".join(blocks)
    return text if text.endswith("\n") else text + "\n"


def _split_lines(text: str, width: int) -> List[str]:
    """按宽度把字符串拆成若干可安全拼接的字面量片段。

    先把转义后的文本切分为「不可分割单元」（普通字符各成单元，
    ``\\n`` / ``\\xNN`` 等转义序列整体作为一个单元），再按宽度装箱，
    保证绝不在转义序列中间切断，拼接后与原文逐字节一致。
    """
    escaped = escape(text)
    if width <= 0 or len(escaped) <= width:
        return [escaped]

    # 词法切分：转义序列作为整体单元
    units: List[str] = []
    i = 0
    while i < len(escaped):
        if escaped[i] == "\\":
            if i + 1 < len(escaped) and escaped[i + 1] == "x":
                # \xNN —— 最多两位十六进制
                j = i + 2
                while j < len(escaped) and j < i + 4 and escaped[j] in "0123456789abcdefABCDEF":
                    j += 1
                units.append(escaped[i:j])
                i = j
            elif i + 1 < len(escaped) and escaped[i + 1] in "01234567":
                j = i + 1
                while j < len(escaped) and j < i + 4 and escaped[j] in "01234567":
                    j += 1
                units.append(escaped[i:j])
                i = j
            elif i + 1 < len(escaped):
                units.append(escaped[i:i + 2])
                i += 2
            else:
                units.append("\\")
                i += 1
        else:
            units.append(escaped[i])
            i += 1

    parts: List[str] = []
    current: List[str] = []
    size = 0
    for unit in units:
        if current and size + len(unit) > width:
            parts.append("".join(current))
            current = []
            size = 0
        current.append(unit)
        size += len(unit)
    if current:
        parts.append("".join(current))
    return parts or [""]


def _emit_field(lines: List[str], keyword: str, text: str, width: int,
                prefix: str = "") -> None:
    """输出一个字段行及其续行。"""
    pieces = _split_lines(text, width)
    for i, piece in enumerate(pieces):
        if i == 0:
            lines.append(f"{prefix}{keyword} \"{piece}\"")
        else:
            lines.append(f"{prefix}\"{piece}\"")


def _serialize_entry(entry: Entry, width: int) -> str:
    lines: List[str] = []
    prefix = "#~ " if entry.obsolete else ""

    for c in entry.translator_comments:
        lines.append(f"{prefix}# {c}")
    for c in entry.extracted_comments:
        lines.append(f"{prefix}#. {c}")
    if entry.references:
        lines.append(f"{prefix}#: " + " ".join(entry.references))
    if entry.flags:
        lines.append(f"{prefix}#, " + ", ".join(sorted(entry.flags)))
    if entry.previous_msgid is not None:
        lines.append(f"{prefix}#| msgid \"{escape(entry.previous_msgid)}\"")

    if entry.msgctxt is not None:
        _emit_field(lines, "msgctxt", entry.msgctxt, width, prefix)
    _emit_field(lines, "msgid", entry.msgid, width, prefix)

    if entry.has_plural:
        _emit_field(lines, "msgid_plural", entry.msgid_plural or "", width, prefix)
        for idx in sorted(entry.msgstr_plural):
            _emit_field(lines, f"msgstr[{idx}]", entry.msgstr_plural[idx], width, prefix)
    else:
        _emit_field(lines, "msgstr", entry.msgstr, width, prefix)

    return "\n".join(lines)
