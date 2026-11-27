"""GNU gettext PO/POT 解析器。

纯标准库实现，支持：多行字符串、转义序列、上下文、复数形式、
五类注释、fuzzy 标志、obsolete（#~）条目与 header 元数据。
"""

from __future__ import annotations

import re
from typing import List, Optional

from .model import Catalog, Entry

# 字段行：msgctxt / msgid / msgid_plural / msgstr / msgstr[n]
_FIELD_RE = re.compile(
    r'^(msgctxt|msgid_plural|msgid|msgstr(?:\[(\d+)\])?)\s+"(.*)"\s*$'
)
# 续行：以引号开头（可能带 obsolete 前缀，前缀在预处理时已剥离）
_QUOTED_RE = re.compile(r'^"(.*)"\s*$')


def unescape(raw: str) -> str:
    """解析 gettext 字符串中的转义序列。

    支持 ``\\n \\t \\r \\a \\b \\f \\v \\" \\\\``、八进制 ``\\NNN``
    与十六进制 ``\\xHH``。未知转义按字面保留，以保证无损解析。
    """
    simple = {
        "n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b",
        "f": "\f", "v": "\v", '"': '"', "\\": "\\",
    }
    out: List[str] = []
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch != "\\":
            out.append(ch)
            i += 1
            continue
        i += 1
        if i >= n:
            out.append("\\")
            break
        nxt = raw[i]
        if nxt in simple:
            out.append(simple[nxt])
            i += 1
        elif nxt in "01234567":
            j = i
            while j < n and j < i + 3 and raw[j] in "01234567":
                j += 1
            out.append(chr(int(raw[i:j], 8)))
            i = j
        elif nxt == "x":
            j = i + 1
            while j < n and raw[j] in "0123456789abcdefABCDEF":
                j += 1
            if j > i + 1:
                out.append(chr(int(raw[i + 1:j], 16)))
                i = j
            else:
                out.append("\\x")
                i += 1
        else:
            # 未知转义：保留反斜杠与字符本身
            out.append("\\")
            out.append(nxt)
            i += 1
    return "".join(out)


def parse(text: str, filename: Optional[str] = None) -> Catalog:
    """解析 PO/POT 文本为 Catalog。

    Args:
        text: 文件全文。
        filename: 可选来源文件名，仅用于记录。

    Returns:
        解析后的 Catalog。

    Raises:
        ValueError: 遇到无法识别的指令行时抛出，附带行号便于定位。
    """
    catalog = Catalog(filename=filename)
    current: Optional[Entry] = None      # 当前正在累积的条目
    field: Optional[str] = None          # 当前字段：msgid/msgstr/msgstr[n]/...
    plural_index: int = 0                # 当前复数下标
    has_msgid: bool = False              # 当前条目是否已写入 msgid

    def flush() -> None:
        nonlocal current, field, has_msgid
        if current is not None:
            catalog.add(current)
            current = None
        field = None
        has_msgid = False

    def ensure(obsolete: bool = False) -> Entry:
        nonlocal current
        if current is None:
            current = Entry(obsolete=obsolete)
        return current

    for lineno, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.strip()
        if not line:
            flush()
            continue

        obsolete = False
        work = line
        # 剥离 obsolete 前缀（#~ / #~|），连续剥离以防 "#~ #~"
        while work.startswith("#~"):
            obsolete = True
            rest = work[2:]
            if rest.startswith("|"):
                rest = rest[1:]
            work = rest.lstrip()

        if not work:
            # 纯 "#~" 行：仅标记当前条目废弃
            if current is not None:
                current.obsolete = True
            continue

        # ---- 注释行 ----
        if work.startswith("#"):
            if obsolete and current is not None:
                current.obsolete = True
            if work.startswith("#."):
                ensure(obsolete).extracted_comments.append(work[2:].strip())
            elif work.startswith("#:"):
                ensure(obsolete).references.extend(work[2:].split())
            elif work.startswith("#,"):
                flags = [f.strip() for f in work[2:].split(",") if f.strip()]
                ensure(obsolete).flags.extend(flags)
            elif work.startswith("#|"):
                prev = work[2:].strip()
                m = re.match(r'^msgid\s+"(.*)"$', prev)
                ensure(obsolete).previous_msgid = (
                    unescape(m.group(1)) if m else prev
                )
            else:
                # 普通翻译者注释（去掉单个 '#'）
                ensure(obsolete).translator_comments.append(work[1:].strip())
            field = None
            continue

        # ---- 字符串续行 ----
        if work.startswith('"'):
            if current is None or field is None:
                flush()
                raise ValueError(f"第 {lineno} 行：孤立的字符串续行")
            m = _QUOTED_RE.match(work)
            if not m:
                raise ValueError(f"第 {lineno} 行：非法续行 '{work}'")
            piece = unescape(m.group(1))
            if obsolete:
                current.obsolete = True
            _append_piece(current, field, plural_index, piece)
            continue

        # ---- 字段行 ----
        m = _FIELD_RE.match(work)
        if not m:
            raise ValueError(f"第 {lineno} 行：无法识别的指令 '{work}'")

        keyword = m.group(1)
        idx_group = m.group(2)
        # msgstr[n] 整体被 group(1) 捕获，规范化为 msgstr
        if keyword.startswith("msgstr["):
            keyword = "msgstr"
            if idx_group is None:
                inner = m.group(1)[7:-1]
                idx_group = inner
        payload = unescape(m.group(3))

        if keyword == "msgid" and idx_group is None:
            # 仅当当前条目已有 msgid 时，新的 msgid 才意味着新条目开始；
            # 否则说明注释行在 msgid 之前，应并入同一条目。
            if has_msgid:
                flush()
            entry = ensure(obsolete)
            entry.msgid = payload
            field = "msgid"
            has_msgid = True
        elif keyword == "msgctxt":
            entry = ensure(obsolete)
            entry.msgctxt = payload
            field = "msgctxt"
        elif keyword == "msgid_plural":
            entry = ensure(obsolete)
            entry.msgid_plural = payload
            field = "msgid_plural"
        elif keyword == "msgstr" and idx_group is None:
            entry = ensure(obsolete)
            entry.msgstr = payload
            field = "msgstr"
        elif keyword == "msgstr":
            entry = ensure(obsolete)
            plural_index = int(idx_group)
            entry.msgstr_plural[plural_index] = payload
            field = "msgstr_plural"
        else:
            raise ValueError(f"第 {lineno} 行：不支持的字段 '{keyword}'")

    flush()
    return catalog


def _append_piece(entry: Entry, field: str, plural_index: int, piece: str) -> None:
    """把续行字符串片段拼接到指定字段。"""
    if field == "msgid":
        entry.msgid += piece
    elif field == "msgctxt":
        entry.msgctxt = (entry.msgctxt or "") + piece
    elif field == "msgid_plural":
        entry.msgid_plural = (entry.msgid_plural or "") + piece
    elif field == "msgstr":
        entry.msgstr += piece
    elif field == "msgstr_plural":
        entry.msgstr_plural[plural_index] = (
            entry.msgstr_plural.get(plural_index, "") + piece
        )
