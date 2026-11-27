"""POForge 单元测试套件。

覆盖：解析、转义、序列化往返、MO 编译/反编译往返、
审计、覆盖率、合并、CLI 子命令。使用 unittest 标准库，零依赖。
"""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pforge import (  # noqa: E402
    Catalog, Entry, audit, compile_mo, coverage, decompile_mo,
    escape, merge, parse, placeholders, serialize, unescape, __version__,
)
from pforge.cli import main  # noqa: E402

HEADER = (
    'msgid ""\nmsgstr ""\n'
    '"Project-Id-Version: Demo 1.0\\n"\n'
    '"Language: zh_CN\\n"\n'
    '"Content-Type: text/plain; charset=UTF-8\\n"\n\n'
)


class TestParser(unittest.TestCase):
    def test_basic_entry(self):
        cat = parse('msgid "Hello"\nmsgstr "你好"\n')
        self.assertEqual(len(cat.entries), 1)
        self.assertEqual(cat.entries[0].msgid, "Hello")
        self.assertEqual(cat.entries[0].msgstr, "你好")

    def test_header_metadata(self):
        cat = parse(HEADER)
        self.assertEqual(cat.metadata["Language"], "zh_CN")
        self.assertEqual(cat.metadata["Project-Id-Version"], "Demo 1.0")
        self.assertIsNotNone(cat.header)

    def test_comments_and_flags(self):
        text = (
            '# translator note\n#. extracted\n#: a.py:1 b.py:2\n'
            '#, fuzzy, c-format\nmsgid "X"\nmsgstr "Y"\n'
        )
        e = parse(text).entries[0]
        self.assertEqual(e.translator_comments, ["translator note"])
        self.assertEqual(e.extracted_comments, ["extracted"])
        self.assertEqual(e.references, ["a.py:1", "b.py:2"])
        self.assertTrue(e.fuzzy)

    def test_multiline_and_escape(self):
        text = 'msgid "line1\\n"\n"line2\\tend"\nmsgstr "行1\\n行2"\n'
        e = parse(text).entries[0]
        self.assertEqual(e.msgid, "line1\nline2\tend")
        self.assertEqual(e.msgstr, "行1\n行2")

    def test_context_and_plural(self):
        text = (
            'msgctxt "menu"\nmsgid "one file"\nmsgid_plural "%d files"\n'
            'msgstr[0] "一个文件"\nmsgstr[1] "%d 个文件"\n'
        )
        e = parse(text).entries[0]
        self.assertEqual(e.msgctxt, "menu")
        self.assertEqual(e.msgid_plural, "%d files")
        self.assertEqual(e.msgstr_plural[1], "%d 个文件")
        self.assertTrue(e.has_plural)

    def test_obsolete(self):
        text = '#~ msgid "old"\n#~ msgstr "旧"\n'
        e = parse(text).entries[0]
        self.assertTrue(e.obsolete)
        self.assertEqual(e.msgid, "old")

    def test_unescape_octal_hex(self):
        self.assertEqual(unescape("\\101\\x42"), "AB")
        self.assertEqual(escape('a"b\\c\nd'), 'a\\"b\\\\c\\nd')

    def test_invalid_line_raises(self):
        with self.assertRaises(ValueError):
            parse("garbage line\n")


class TestWriter(unittest.TestCase):
    def test_roundtrip(self):
        text = HEADER + (
            '#: app.py:3\nmsgid "Hi %s"\nmsgstr "你好 %s"\n\n'
            'msgid "Bye"\nmsgstr ""\n'
        )
        cat = parse(text)
        out = serialize(cat)
        self.assertEqual(serialize(parse(out)), out)

    def test_deterministic(self):
        text = HEADER + 'msgid "A"\nmsgstr "甲"\n'
        cat = parse(text)
        self.assertEqual(serialize(cat), serialize(cat))

    def test_wrap_width(self):
        text = 'msgid "' + "x" * 200 + '"\nmsgstr "y"\n'
        cat = parse(text)
        out = serialize(cat, width=40)
        self.assertIn("\n\"", out)  # 出现续行
        self.assertEqual(parse(out).entries[0].msgid, "x" * 200)


class TestMO(unittest.TestCase):
    def test_roundtrip(self):
        text = HEADER + (
            'msgid "Hello %s"\nmsgstr "你好 %s"\n\n'
            'msgid "Untranslated"\nmsgstr ""\n\n'
            '#, fuzzy\nmsgid "Fuzzy"\nmsgstr "模糊"\n'
        )
        cat = parse(text)
        mo = compile_mo(cat)
        back = decompile_mo(mo)
        # fuzzy 与未翻译条目不进入 MO
        self.assertEqual(len(back.entries), 2)
        translated = [e for e in back.entries if e.msgid == "Hello %s"]
        self.assertEqual(translated[0].msgstr, "你好 %s")
        self.assertIn("Language", back.metadata)

    def test_plural_roundtrip(self):
        text = (HEADER.replace("Language: zh_CN", "Language: ru")
                + 'msgid "one"\nmsgid_plural "many"\n'
                'msgstr[0] "один"\nmsgstr[1] "много"\nmsgstr[2] "много2"\n')
        cat = parse(text)
        back = decompile_mo(compile_mo(cat))
        e = back.entries[1]
        self.assertEqual(e.msgstr_plural[0], "один")
        self.assertEqual(e.msgstr_plural[2], "много2")

    def test_bad_magic(self):
        with self.assertRaises(ValueError):
            decompile_mo(b"not-a-real-mo-file-at-all!!")


class TestAudit(unittest.TestCase):
    def test_placeholder_missing(self):
        text = HEADER + 'msgid "Hello %s"\nmsgstr "你好"\n'
        rep = audit(parse(text))
        codes = [i.code for i in rep.issues]
        self.assertIn("E_PLACEHOLDER_MISSING", codes)

    def test_placeholder_extra(self):
        text = HEADER + 'msgid "Bye"\nmsgstr "再见 %d"\n'
        rep = audit(parse(text))
        codes = [i.code for i in rep.issues]
        self.assertIn("W_PLACEHOLDER_EXTRA", codes)

    def test_placeholder_ok(self):
        text = HEADER + 'msgid "Hi {name}, %d"\nmsgstr "你好 {name}，%d"\n'
        rep = audit(parse(text))
        self.assertEqual(rep.errors, 0)
        self.assertEqual(rep.warnings, 0)

    def test_fuzzy_and_untranslated(self):
        text = HEADER + (
            '#, fuzzy\nmsgid "A"\nmsgstr "甲"\n\n'
            'msgid "B"\nmsgstr ""\n'
        )
        rep = audit(parse(text))
        codes = [i.code for i in rep.issues]
        self.assertIn("W_FUZZY", codes)
        self.assertIn("E_UNTRANSLATED", codes)

    def test_duplicate(self):
        text = HEADER + 'msgid "A"\nmsgstr "甲"\n\nmsgid "A"\nmsgstr "乙"\n'
        rep = audit(parse(text))
        self.assertIn("E_DUPLICATE", [i.code for i in rep.issues])

    def test_placeholders_fn(self):
        self.assertEqual(
            placeholders("%s %(n)d {x} %1$d"),
            ["%s", "%1$d", "%(n)d", "{x}"],
        )


class TestCoverage(unittest.TestCase):
    def test_coverage(self):
        text = HEADER + (
            'msgid "A"\nmsgstr "甲"\n\n'
            'msgid "B"\nmsgstr ""\n\n'
            '#, fuzzy\nmsgid "C"\nmsgstr "丙"\n'
        )
        cov = coverage(parse(text))
        self.assertEqual(cov.total, 3)
        self.assertEqual(cov.translated, 1)
        self.assertEqual(cov.untranslated, 2)
        self.assertEqual(cov.fuzzy, 1)
        self.assertAlmostEqual(cov.percent, 33.33, places=2)
        self.assertEqual(cov.language, "zh_CN")


class TestMerge(unittest.TestCase):
    def test_merge_keeps_translations(self):
        pot = parse(HEADER + 'msgid "A"\nmsgstr ""\n\nmsgid "B"\nmsgstr ""\n')
        po = parse(HEADER + 'msgid "A"\nmsgstr "甲"\n\nmsgid "OLD"\nmsgstr "旧"\n')
        out = merge(pot, po)
        msgids = [e.msgid for e in out.entries]
        self.assertIn("A", msgids)
        self.assertIn("B", msgids)
        self.assertIn("OLD", msgids)
        a = next(e for e in out.entries if e.msgid == "A")
        self.assertEqual(a.msgstr, "甲")
        old = next(e for e in out.entries if e.msgid == "OLD")
        self.assertTrue(old.obsolete)
        b = next(e for e in out.entries if e.msgid == "B")
        self.assertEqual(b.msgstr, "")


class TestCLI(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.po = os.path.join(self.dir.name, "messages.po")
        with open(self.po, "w", encoding="utf-8") as f:
            f.write(HEADER + 'msgid "Hi %s"\nmsgstr "你好 %s"\n')

    def tearDown(self):
        self.dir.cleanup()

    def test_version(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["version"])
        self.assertEqual(code, 0)
        self.assertIn(__version__, buf.getvalue())

    def test_parse_json(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["parse", self.po])
        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(len(data["entries"]), 2)

    def test_audit_gate(self):
        bad = os.path.join(self.dir.name, "bad.po")
        with open(bad, "w", encoding="utf-8") as f:
            f.write(HEADER + 'msgid "Hi %s"\nmsgstr "缺少占位符"\n')
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["audit", bad, "--fail-on-error", "-f", "json"])
        self.assertEqual(code, 1)
        self.assertIn("E_PLACEHOLDER_MISSING", buf.getvalue())

    def test_compile_decompile(self):
        mo = os.path.join(self.dir.name, "out.mo")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["compile", self.po, "-o", mo])
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(mo))
        with redirect_stdout(buf):
            code = main(["decompile", mo])
        self.assertEqual(code, 0)
        self.assertIn("你好 %s", buf.getvalue())

    def test_coverage_sarif(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["audit", self.po, "-f", "sarif"])
        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["version"], "2.1.0")

    def test_module_entry(self):
        proc = subprocess.run(
            [sys.executable, "-m", "pforge", "version"],
            capture_output=True, text=True,
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn(__version__, proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
