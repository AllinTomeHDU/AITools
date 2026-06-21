"""
MarkdownUtils — Markdown 语法高亮 + HTML 渲染。

MarkdownHighlighter: 基于 QSyntaxHighlighter 的轻量 MD 语法高亮。
md_to_html:       纯 Python Markdown → HTML 转换器，零外部依赖。
"""

import re

from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat

# ---- 颜色常量 ----------------------------------------------------------
C_HEADER    = "#4a86c8"   # 标题 蓝
C_BOLD      = "#d4a017"   # 粗体 金
C_ITALIC    = "#c06014"   # 斜体 棕
C_CODE      = "#3a7d3a"   # 行内代码 绿
C_CODE_BG   = "#f0f0f0"   # 代码块背景 浅灰
C_LINK      = "#1e90ff"   # 链接 亮蓝
C_LIST      = "#8e44ad"   # 列表标记 紫
C_HR        = "#b0b0b0"   # 水平线 灰
C_QUOTE     = "#888888"   # 引用 灰

# 跨行状态
ST_NORMAL = 0
ST_CODE_BLOCK = 1


# =========================================================================
#  MarkdownHighlighter
# =========================================================================

class MarkdownHighlighter(QSyntaxHighlighter):
    """Markdown 语法高亮器，支持代码块跨行状态机。"""

    # 标题 (行首)
    _RE_HEADER = re.compile(r"^(#{1,6})\s+(.*)$")
    _RE_SETEXT_H1 = re.compile(r"^={3,}$")
    _RE_SETEXT_H2 = re.compile(r"^-{3,}$")

    # 行内样式
    _RE_BOLD = re.compile(r"\*\*(.+?)\*\*")
    _RE_ITALIC = re.compile(r"\*(.+?)\*")
    _RE_BOLD_ALT = re.compile(r"__(.+?)__")
    _RE_ITALIC_ALT = re.compile(r"_(.+?)_")

    # 行内代码
    _RE_INLINE_CODE = re.compile(r"`([^`]+)`")

    # 链接 / 图片
    _RE_LINK = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
    _RE_IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")

    # 列表
    _RE_UL = re.compile(r"^(\s*)([-*+])\s+")
    _RE_OL = re.compile(r"^(\s*)(\d+\.)\s+")

    # 代码块边界
    _RE_CODE_FENCE = re.compile(r"^```")

    # 水平线
    _RE_HR = re.compile(r"^(\s*[-*_]){3,}\s*$")

    # 引用
    _RE_QUOTE = re.compile(r"^(>\s?)+")

    # 分隔线（排除 setext 标题）
    _RE_HR_STRICT = re.compile(r"^(\s*[-*_])\s*\1\s*\1\s*$")

    def __init__(self, parent=None):
        super().__init__(parent)
        self._state = ST_NORMAL
        self._fmt_header = self._mk_fmt(C_HEADER, bold=True)
        self._fmt_header_h1 = self._mk_fmt(C_HEADER, bold=True, size_ratio=1.4)
        self._fmt_header_h2 = self._mk_fmt(C_HEADER, bold=True, size_ratio=1.2)
        self._fmt_bold = self._mk_fmt(C_BOLD, bold=True)
        self._fmt_italic = self._mk_fmt(C_ITALIC, italic=True)
        self._fmt_code = self._mk_fmt(C_CODE, bg=C_CODE_BG)
        self._fmt_code_block = self._mk_fmt("#555", bg="#e8e8e8")
        self._fmt_link = self._mk_fmt(C_LINK)
        self._fmt_list_marker = self._mk_fmt(C_LIST, bold=True)
        self._fmt_hr = self._mk_fmt(C_HR)
        self._fmt_quote = self._mk_fmt(C_QUOTE, italic=True)
        self._fmt_image = self._mk_fmt("#2e8b57")

    @staticmethod
    def _mk_fmt(color: str, bold=False, italic=False, bg=None,
                size_ratio: float = 1.0) -> QTextCharFormat:
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        if bold:
            fmt.setFontWeight(QFont.Bold)
        if italic:
            fmt.setFontItalic(True)
        if bg:
            fmt.setBackground(QColor(bg))
        if size_ratio != 1.0:
            fmt.setFontPointSize(12 * size_ratio)
        return fmt

    def highlightBlock(self, text: str) -> None:
        # 持有前一行的状态
        prev_state = self.previousBlockState()
        if prev_state == ST_CODE_BLOCK:
            self._state = ST_CODE_BLOCK
        else:
            self._state = ST_NORMAL

        # 代码块边界检测
        if self._RE_CODE_FENCE.match(text):
            if self._state == ST_NORMAL:
                self.setCurrentBlockState(ST_CODE_BLOCK)
                self.setFormat(0, len(text), self._fmt_code_block)
                return
            else:
                self.setCurrentBlockState(ST_NORMAL)
                self.setFormat(0, len(text), self._fmt_code_block)
                return

        # 代码块内部
        if self._state == ST_CODE_BLOCK:
            self.setCurrentBlockState(ST_CODE_BLOCK)
            self.setFormat(0, len(text), self._fmt_code_block)
            return

        # 水平线
        if self._RE_HR_STRICT.match(text):
            self.setFormat(0, len(text), self._fmt_hr)
            return

        # Setext 标题
        if self._RE_SETEXT_H1.match(text):
            self.setFormat(0, len(text), self._fmt_header_h1)
            return
        if self._RE_SETEXT_H2.match(text):
            self.setFormat(0, len(text), self._fmt_header_h2)
            return

        # ATX 标题
        m = self._RE_HEADER.match(text)
        if m:
            level = len(m.group(1))
            fmt = self._fmt_header_h1 if level <= 1 else (
                self._fmt_header_h2 if level == 2 else self._fmt_header)
            self.setFormat(0, len(text), fmt)
            return

        # 引用
        m = self._RE_QUOTE.match(text)
        if m:
            self.setFormat(m.start(), m.end() - m.start(), self._fmt_quote)
            # 只高亮 > 前缀，正文普通处理
            text_after = text[m.end():]
        else:
            text_after = text
            m = None

        # 列表
        ul = self._RE_UL.match(text)
        ol = self._RE_OL.match(text)
        list_m = ul or ol
        if list_m:
            self.setFormat(list_m.start(), list_m.end() - list_m.start(),
                          self._fmt_list_marker)

        # 行内样式（仅在高亮区域后应用）
        self._apply_inline(text)

    def _apply_inline(self, text: str) -> None:
        """应用行内正则高亮。后应用的会覆盖先应用的。"""
        # 图片（必须在链接之前）
        for m in self._RE_IMAGE.finditer(text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmt_image)

        # 链接
        for m in self._RE_LINK.finditer(text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmt_link)

        # 行内代码
        for m in self._RE_INLINE_CODE.finditer(text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmt_code)

        # 粗体 **...**
        for m in self._RE_BOLD.finditer(text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmt_bold)

        # 斜体 *...*（在粗体之后，避免被粗体覆盖）
        for m in self._RE_ITALIC.finditer(text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmt_italic)

        # 粗体 __...__
        for m in self._RE_BOLD_ALT.finditer(text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmt_bold)

        # 斜体 _..._（注意避开 __粗体__ 和单词内部的下划线）
        for m in self._RE_ITALIC_ALT.finditer(text):
            self.setFormat(m.start(), m.end() - m.start(), self._fmt_italic)


# =========================================================================
#  Markdown → HTML 转换器
# =========================================================================

def md_to_html(text: str) -> str:
    """将 Markdown 文本转换为 HTML 片段。纯 Python，零依赖。"""
    lines = text.split("\n")
    html: list[str] = []
    in_code_block = False
    code_lines: list[str] = []
    in_list = False
    list_type = ""  # "ul" or "ol"
    in_quote = False
    pending_blank = False

    i = 0
    while i < len(lines):
        line = lines[i]

        # 代码块
        if line.strip().startswith("```"):
            if in_code_block:
                lang = ""
                if code_lines:
                    lang = ' class="language-plaintext"'
                html.append(f"<pre><code{lang}>")
                html.append(_esc("\n".join(code_lines)))
                html.append("</code></pre>")
                code_lines = []
                in_code_block = False
            else:
                in_code_block = True
            i += 1
            continue

        if in_code_block:
            code_lines.append(line)
            i += 1
            continue

        # 空行 → 关闭列表/引用，标记段落间距
        if not line.strip():
            if in_list:
                html.append(f"</{list_type}>")
                in_list = False
                list_type = ""
            if in_quote:
                html.append("</blockquote>")
                in_quote = False
            pending_blank = True
            i += 1
            continue

        # 水平线
        if re.match(r"^(\s*[-*_]){3,}\s*$", line):
            if in_list:
                html.append(f"</{list_type}>")
                in_list = False
                list_type = ""
            html.append("<hr>")
            i += 1
            continue

        # 引用
        qm = re.match(r"^(>\s?)+", line)
        if qm:
            if not in_quote:
                in_quote = True
                html.append("<blockquote>")
            content = line[qm.end():]
            html.append(f"<p>{_inline_md(content)}</p>")
            i += 1
            continue

        # 无序列表
        ul = re.match(r"^(\s*)[-*+]\s+(.*)", line)
        if ul:
            if not in_list or list_type != "ul":
                if in_list:
                    html.append(f"</{list_type}>")
                html.append("<ul>")
                in_list = True
                list_type = "ul"
            html.append(f"<li>{_inline_md(ul.group(2))}</li>")
            i += 1
            continue

        # 有序列表
        ol = re.match(r"^(\s*)\d+\.\s+(.*)", line)
        if ol:
            if not in_list or list_type != "ol":
                if in_list:
                    html.append(f"</{list_type}>")
                html.append("<ol>")
                in_list = True
                list_type = "ol"
            html.append(f"<li>{_inline_md(ol.group(2))}</li>")
            i += 1
            continue

        # 标题
        h = re.match(r"^(#{1,6})\s+(.*)", line)
        if h:
            if in_list:
                html.append(f"</{list_type}>")
                in_list = False
                list_type = ""
            level = len(h.group(1))
            html.append(f"<h{level}>{_inline_md(h.group(2))}</h{level}>")
            i += 1
            continue

        # Setext H1（下一行是 ===）
        if i + 1 < len(lines) and re.match(r"^={3,}\s*$", lines[i + 1]):
            html.append(f"<h1>{_inline_md(line)}</h1>")
            i += 2
            continue

        # Setext H2（下一行是 ---，但要排除水平线）
        if i + 1 < len(lines) and re.match(r"^-{3,}\s*$", lines[i + 1]) and line.strip():
            html.append(f"<h2>{_inline_md(line)}</h2>")
            i += 2
            continue

        # 普通段落
        if pending_blank or not html:
            html.append(f"<p>{_inline_md(line)}</p>")
        else:
            # 续前段
            last = html.pop()
            if last.endswith("</p>"):
                last = last[:-4] + "<br>" + _inline_md(line) + "</p>"
            html.append(last)
        pending_blank = False
        i += 1

    # 收尾
    if in_code_block and code_lines:
        html.append(f"<pre><code>{_esc('\n'.join(code_lines))}</code></pre>")
    if in_list:
        html.append(f"</{list_type}>")
    if in_quote:
        html.append("</blockquote>")

    return "\n".join(html)


def _inline_md(text: str) -> str:
    """行内 Markdown → HTML。"""
    # 图片（在链接之前）
    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img src="\2" alt="\1">', text)
    # 链接
    text = re.sub(r"\[([^\]]*)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    # 行内代码
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    # 粗体
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"__(.+?)__", r"<strong>\1</strong>", text)
    # 斜体
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    text = re.sub(r"_(.+?)_", r"<em>\1</em>", text)
    return text


def _esc(text: str) -> str:
    """HTML 转义。"""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
