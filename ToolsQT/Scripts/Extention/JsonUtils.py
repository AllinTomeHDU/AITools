"""
JsonUtils — JSON 格式检测修复 + 语法高亮。
"""

import json
import os
import re
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QSyntaxHighlighter,
    QTextCharFormat,
)

# ---- 高亮配色 ----------------------------------------------------------
C_KEY   = "#569CD6"   # key 蓝色
C_VAL   = "#CE9178"   # value 棕褐色
C_STR   = "#CE9178"   # 字符串（同 value）
C_NUM   = "#B5CEA8"   # 数字
C_NULL  = "#C586C0"   # null / true / false

# 花括号/中括号按嵌套深度配色（最多 6 层）
_BRACE_COLORS = [
    QColor("#c0c0c0"), QColor("#f0c040"), QColor("#40c0f0"),
    QColor("#c040f0"), QColor("#40f0c0"), QColor("#f04080"),
]


# ===========================================================================
#  JSON 修复
# ===========================================================================

def repair_file(path: str) -> bool:
    if not os.path.isfile(path):
        return False
    try:
        with open(path, "r", encoding="utf-8") as f:
            original = f.read()
    except (OSError, UnicodeDecodeError):
        return False
    repaired = repair_text(original)
    if repaired is None:
        return False
    if repaired == original:
        return True
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(repaired)
        return True
    except OSError:
        return False


def repair_text(text: str) -> Optional[str]:
    if not text or not text.strip():
        return None
    try:
        json.loads(text)
        return text
    except json.JSONDecodeError:
        pass
    repaired = text
    repaired = _fix_unescaped_quotes(repaired)
    repaired = _fix_trailing_commas(repaired)
    repaired = _fix_missing_commas(repaired)
    try:
        json.loads(repaired)
        return repaired
    except json.JSONDecodeError:
        pass
    return None


def _fix_unescaped_quotes(text: str) -> str:
    result: list[str] = []
    i, n = 0, len(text)
    stack: list[str] = ["object"]
    in_string, is_value, escape_next = False, False, False

    def _expect_key() -> bool:
        return stack[-1] == "object"

    while i < n:
        ch = text[i]
        if escape_next:
            result.append(ch); escape_next = False; i += 1; continue
        if ch == '\\' and in_string:
            result.append(ch); escape_next = True; i += 1; continue
        if ch == '"':
            if not in_string:
                in_string = True; is_value = not _expect_key()
                result.append(ch); i += 1; continue
            else:
                nxt = _peek_non_ws(text, i + 1)
                if nxt in {'', ',', ':', '}', ']'}:
                    in_string = False; result.append(ch)
                    if nxt in ('}', ']') and stack:
                        stack.pop()
                    i += 1; continue
                elif is_value:
                    result.append('\\"'); i += 1; continue
                else:
                    result.append('\\"'); i += 1; continue
        if not in_string:
            if ch == '{': stack.append("object")
            elif ch == '[': stack.append("array")
            elif ch == '}':
                if stack and stack[-1] == "object": stack.pop()
            elif ch == ']':
                if stack and stack[-1] == "array": stack.pop()
        result.append(ch); i += 1
    return ''.join(result)


def _peek_non_ws(text: str, start: int) -> str:
    i = start
    while i < len(text):
        if text[i] not in (' ', '\t', '\n', '\r'): return text[i]
        i += 1
    return ''


def _fix_trailing_commas(text: str) -> str:
    return re.sub(r",(\s*)([}\]])", r"\1\2", text)


def _fix_missing_commas(text: str) -> str:
    text = re.sub(r'("|null|true|false|\d)(\s*\n\s*)(")', r'\1,\2\3', text)
    text = re.sub(r'([}\]])(\s*\n\s*)(")', r'\1,\2\3', text)
    return text


# ===========================================================================
#  原子化 JSON 写入
# ===========================================================================

def atomic_write_json(path: str, data, indent: int = 2) -> bool:
    """原子化写入 JSON：先写临时文件，成功后再 os.replace（原子操作）。

    防止进程崩溃/断电导致 JSON 文件被截断或损坏。
    返回 True 表示写入成功。
    """
    import tempfile
    dirname = os.path.dirname(path) or "."
    os.makedirs(dirname, exist_ok=True)
    try:
        fd, tmp = tempfile.mkstemp(suffix=".json", dir=dirname, prefix=".tmp_")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)
        os.replace(tmp, path)  # Windows / POSIX 均为原子操作
        return True
    except (OSError, TypeError):
        return False


# ===========================================================================
#  JSON 语法高亮器
# ===========================================================================

class JsonHighlighter(QSyntaxHighlighter):
    """JSON 语法高亮：按深度着色括号，key 蓝色，value 棕褐色。"""

    def __init__(self, parent):
        super().__init__(parent)

        self._fmt_key = QTextCharFormat()
        self._fmt_key.setForeground(QColor(C_KEY))
        self._fmt_key.setFontWeight(QFont.Bold)

        self._fmt_val = QTextCharFormat()
        self._fmt_val.setForeground(QColor(C_VAL))

        self._fmt_str = QTextCharFormat()
        self._fmt_str.setForeground(QColor(C_STR))

        self._fmt_num = QTextCharFormat()
        self._fmt_num.setForeground(QColor(C_NUM))

        self._fmt_null = QTextCharFormat()
        self._fmt_null.setForeground(QColor(C_NULL))
        self._fmt_null.setFontWeight(QFont.Bold)

        self._brace_fmts = []
        for c in _BRACE_COLORS:
            fmt = QTextCharFormat()
            fmt.setForeground(c)
            fmt.setFontWeight(QFont.Bold)
            self._brace_fmts.append(fmt)

    def highlightBlock(self, text: str) -> None:
        # 1) 字符串（包括 key 和 value 的字符串）
        self._highlight_strings(text)
        # 2) key 名称（紧贴 ":" 前的字符串 → 蓝色）
        self._highlight_keys(text)
        # 3) 数字
        for m in re.finditer(r'\b-?\d+\.?\d*(?:[eE][+-]?\d+)?\b', text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmt_num)
        # 4) null / true / false
        for m in re.finditer(r'\b(null|true|false)\b', text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmt_null)
        # 5) 花括号/中括号按嵌套深度着色
        self._highlight_braces(text)

    def _highlight_strings(self, text: str) -> None:
        for m in re.finditer(r'"(?:[^"\\]|\\.)*"', text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmt_str)

    def _highlight_keys(self, text: str) -> None:
        # key: "xxx" 后面紧跟冒号
        for m in re.finditer(r'"(?:[^"\\]|\\.)*"\s*:', text):
            key_part = m.group()
            # 去掉末尾的空白和冒号
            key_end = m.start() + len(key_part.rstrip(':').rstrip())
            self.setFormat(m.start(), key_end - m.start(), self._fmt_key)

    def _highlight_braces(self, text: str) -> None:
        # 基于上一行的嵌套深度
        prev_state = self.previousBlockState()
        depth = max(prev_state, 0) if prev_state >= 0 else 0
        for i, ch in enumerate(text):
            if ch in '{[':
                c = depth % len(self._brace_fmts)
                self.setFormat(i, 1, self._brace_fmts[c])
                depth += 1
            elif ch in '}]':
                depth = max(depth - 1, 0)
                c = depth % len(self._brace_fmts)
                self.setFormat(i, 1, self._brace_fmts[c])
        self.setCurrentBlockState(depth)
