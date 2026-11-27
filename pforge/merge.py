"""目录合并/更新模块。

以 POT 模板为准更新现有 PO：保留已翻译条目，新增条目留空，
模板中移除的条目标记为 obsolete。确定性输出。
"""

from __future__ import annotations

from typing import Dict

from .model import Catalog, Entry


def merge(template: Catalog, target: Catalog, *, fuzzy_on_change: bool = True) -> Catalog:
    """用 template 更新 target，返回新的 Catalog（不修改输入）。

    Args:
        template: POT 模板（权威原文）。
        target: 现有 PO（提供译文）。
        fuzzy_on_change: 原文变化时把译文标记为 fuzzy。

    Returns:
        合并后的新 Catalog。
    """
    result = Catalog(filename=target.filename)
    existing: Dict[tuple, Entry] = {e.key: e for e in target.entries}

    # 先复制 template 的 header（保留 target 的元数据值）
    tpl_header = template.header
    tgt_header = target.header
    if tpl_header is not None:
        head = Entry(
            msgid=tpl_header.msgid,
            msgstr=tgt_header.msgstr if tgt_header else tpl_header.msgstr,
            translator_comments=list(tpl_header.translator_comments),
            extracted_comments=list(tpl_header.extracted_comments),
            references=list(tpl_header.references),
            flags=list(tpl_header.flags),
        )
        result.add(head)

    matched = set()
    for entry in template.entries:
        if entry.is_header:
            continue
        key = entry.key
        matched.add(key)
        old = existing.get(key)
        new = Entry(
            msgid=entry.msgid,
            msgctxt=entry.msgctxt,
            msgid_plural=entry.msgid_plural,
            msgstr_plural=dict(entry.msgstr_plural),
            translator_comments=list(entry.translator_comments),
            extracted_comments=list(entry.extracted_comments),
            references=list(entry.references),
        )
        if old is not None:
            new.msgstr = old.msgstr
            new.msgstr_plural = dict(old.msgstr_plural)
            if old.msgctxt and old.msgctxt != entry.msgctxt:
                new.previous_msgid = old.msgid
            elif fuzzy_on_change and old.msgid != entry.msgid:
                new.previous_msgid = old.msgid
                if "fuzzy" not in new.flags:
                    new.flags.append("fuzzy")
        result.add(new)

    # target 中存在但 template 已移除的条目 -> obsolete
    for old in target.entries:
        if old.is_header or old.key in matched:
            continue
        obsolete = Entry(
            msgid=old.msgid, msgstr=old.msgstr, msgctxt=old.msgctxt,
            msgid_plural=old.msgid_plural,
            msgstr_plural=dict(old.msgstr_plural),
            translator_comments=list(old.translator_comments),
            extracted_comments=list(old.extracted_comments),
            references=list(old.references),
            flags=list(old.flags),
            obsolete=True,
        )
        result.add(obsolete)

    return result
