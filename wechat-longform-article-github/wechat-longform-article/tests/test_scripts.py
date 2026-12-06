"""既有三个脚本的离线回归：保持统计API、扫描退出语义与十套主题。"""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
QA = Path(os.environ.get("WECHAT_SKILL_QA_DIR", Path.cwd() / "qa/skill-maintenance/local-core"))
FIX = QA / "regression-fixtures"
COMMANDS = []


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


word, scan, theme = map(load, ["word_count", "scan_ai_traces", "apply_theme"])


def fixture(name, text):
    FIX.mkdir(parents=True, exist_ok=True)
    path = FIX / name
    path.write_text(text, encoding="utf-8")
    return path


def cli(name, *args):
    command = [sys.executable, "-B", str(ROOT / "scripts" / (name + ".py")), *map(str, args)]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1"))
    COMMANDS.append({"command": subprocess.list2cmdline(command), "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr})
    return result


class ExistingScripts(unittest.TestCase):
    def test_count_api_and_html_stripping(self):
        self.assertEqual(word.count_words("中文测试 Hello can't 12 3.14"), (4, 2, 2))
        self.assertEqual(word.count_words(word.strip_html('<!--忽略--><script>忽略</script><style>忽略</style><p>正文<br>下一段 &amp;</p>')), (5, 0, 0))
        self.assertEqual(word.count_words("API v2 2026-12-06 0.25"), (0, 2, 5))

    def test_default_inclusive_boundaries(self):
        for count, code in [(0, 1), (1999, 1), (2000, 0), (30000, 0), (30001, 1), (45000, 1)]:
            with self.subTest(count=count):
                result = cli("word_count", fixture(f"new-count-{count}.html", "<p>" + "文" * count + "</p>"))
                self.assertEqual(result.returncode, code)
                self.assertIn("目标区间：2000 – 30000", result.stdout)

    def test_user_bounds_override_both_defaults(self):
        path = fixture("custom-count.html", "文" * 120)
        self.assertEqual(cli("word_count", path, "--min", 120, "--max", 120).returncode, 0)
        self.assertEqual(cli("word_count", path, "--min", 121, "--max", 200).returncode, 1)
        self.assertEqual(cli("word_count", path, "--min", 0, "--max", 119).returncode, 1)

    def test_scope_fields_and_net_body_limitation(self):
        complete = fixture("whole-count.html", "<title>标题</title><p>正文 Hello 12</p><figcaption>图注</figcaption>")
        result = cli("word_count", complete, "--min", 0)
        self.assertEqual(result.returncode, 0)
        for field in ["中文字符：6", "英文单词：1", "数字串  ：1", "总字数  ：8", "判定"]:
            self.assertIn(field, result.stdout)
        body = fixture("net-body-count.html", "<p>正文 Hello 12</p>")
        self.assertIn("总字数  ：4", cli("word_count", body, "--min", 0).stdout)
        self.assertIn("不会自动识别图注/来源", (ROOT / "scripts/word_count.py").read_text(encoding="utf-8"))

    def test_word_errors_and_help(self):
        for args in [(), (FIX / "missing",), ("x", "--min", "abc")]:
            self.assertEqual(cli("word_count", *args).returncode, 2)
        result = cli("word_count", "--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("默认2000", result.stdout)
        self.assertIn("默认30000", result.stdout)

    def test_scan_normal_and_invisible_notes(self):
        for index, text in enumerate(["", "AI、人工智能、大模型和ChatGPT是讨论对象。AICost提供API。", '<!--本文由AI生成--><script>本文由AI生成</script><style>本文由AI生成</style><p>正文</p>']):
            self.assertEqual(cli("scan_ai_traces", fixture(f"scan-normal-{index}.html", text)).returncode, 0)

    def test_scan_hard_identity_claims(self):
        for index, text in enumerate(["本文由AI生成。", "作为AI助手，我无法访问互联网。", "我是一个语言模型。"]):
            result = cli("scan_ai_traces", fixture(f"scan-hard-{index}.html", text))
            self.assertEqual(result.returncode, 1)
            self.assertIn("[严重]", result.stdout)

    def test_scan_warning_exit_semantics(self):
        for index, text, label in [(0, "综上所述，数据显示变化。", "[提示]"), (1, "TODO 待补充", "[警告]")]:
            result = cli("scan_ai_traces", fixture(f"scan-warning-{index}.html", text))
            self.assertEqual(result.returncode, 0)
            self.assertIn(label, result.stdout)

    def test_scan_api_and_errors(self):
        hits = scan.find_hits("todo TODO", ["TODO"])
        self.assertEqual(len(hits), 2)
        self.assertEqual(len(scan.dedup([hits[0], hits[0]])), 1)
        self.assertEqual(cli("scan_ai_traces").returncode, 2)
        self.assertEqual(cli("scan_ai_traces", FIX / "missing").returncode, 2)

    def test_theme_all_palettes_and_functional_colors(self):
        source = " ".join(theme.DEFAULTS).upper() + " #faf7f0 #3a3a3a #c9b879"
        self.assertEqual(len(theme.PALETTES), 10)
        for name, colors in theme.PALETTES.items():
            output, count = theme.apply_theme(source, name)
            self.assertEqual(count, 0 if name == "bamboo" else 5)
            if name == "bamboo":
                self.assertEqual(output, source)
            else:
                for color in colors:
                    self.assertIn(color, output)
            for color in ["#faf7f0", "#3a3a3a", "#c9b879"]:
                self.assertIn(color, output)
        with self.assertRaises(ValueError):
            theme.apply_theme(source, "unknown")

    def test_theme_list(self):
        result = cli("apply_theme", "--list")
        self.assertEqual(result.returncode, 0)
        for name in theme.PALETTES:
            self.assertIn(name, result.stdout)

    def test_theme_separate_output(self):
        path = fixture("theme-source.html", "#2d5f4f #eef4f1")
        before = path.read_bytes()
        output = FIX / "theme-separate.html"
        self.assertEqual(cli("apply_theme", path, "tech-blue", output).returncode, 0)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(output.read_text(encoding="utf-8"), "#1f6fb5 #e9f2fb")

    def test_theme_in_place_and_no_match(self):
        path = fixture("theme-in-place.html", "#2d5f4f")
        self.assertEqual(cli("apply_theme", path, "rose").returncode, 0)
        self.assertEqual(path.read_text(encoding="utf-8"), "#be4977")
        result = cli("apply_theme", fixture("theme-no-match.html", "正文"), "rose")
        self.assertEqual(result.returncode, 0)
        self.assertIn("未替换到任何颜色", result.stdout)

    def test_theme_error_and_help_paths(self):
        source = fixture("theme-error-source.html", "#2d5f4f")
        for args in [(source,), (FIX / "missing", "rose"), (source, "unknown"), (source, "rose", FIX / "missing-dir/out.html")]:
            self.assertEqual(cli("apply_theme", *args).returncode, 2)
        self.assertEqual(cli("apply_theme").returncode, 0)
        self.assertEqual(cli("apply_theme", "--help").returncode, 0)


if __name__ == "__main__":
    unittest.main()
