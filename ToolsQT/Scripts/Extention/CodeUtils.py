"""
CodeHighlighter — 基于文件扩展名的语法高亮器。
支持跨行注释（docstring、块注释）的状态机，逐行高亮。
"""

import re

from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat


# ===========================================================================
#  颜色 & 状态常量
# ===========================================================================
C_KEYWORD   = "#569CD6"   # 关键字蓝
C_STRING    = "#CE9178"   # 字符串橙
C_COMMENT   = "#6A9955"   # 注释绿
C_NUMBER    = "#B5CEA8"   # 数字浅绿
C_PREPROC   = "#C586C0"   # 预处理紫
C_DECORATOR = "#DCDCAA"   # 装饰器黄

# 跨行状态
ST_NORMAL   = 0
ST_DOCSTRING_DQ = 1   # """ ... """
ST_DOCSTRING_SQ = 2   # ''' ... '''
ST_BLOCK_COMMENT = 3  # /* ... */


# ===========================================================================
#  单行高亮规则
# ===========================================================================

class _Rule:
    """一条单行高亮规则。"""
    def __init__(self, pattern: str, fg: str, bold=False, italic=False):
        self.pattern = re.compile(pattern)
        self.fmt = QTextCharFormat()
        self.fmt.setForeground(QColor(fg))
        if bold:   self.fmt.setFontWeight(QFont.Bold)
        if italic: self.fmt.setFontItalic(True)


def _kw_rule(words: list[str], fg=C_KEYWORD) -> _Rule:
    return _Rule(r"\b(" + "|".join(words) + r")\b", fg, bold=True)


# ===========================================================================
#  每语言单行规则
# ===========================================================================

_SINGLE_LINE_RULES: dict[str, list[_Rule]] = {}

_SINGLE_LINE_RULES[".py"] = [
    _kw_rule(["False","None","True","and","as","assert","async","await",
              "break","class","continue","def","del","elif","else","except",
              "finally","for","from","global","if","import","in","is","lambda",
              "nonlocal","not","or","pass","raise","return","try","while","with","yield"]),
    _Rule(r"#.*$", C_COMMENT, italic=True),
    _Rule(r"'(?:[^'\\]|\\.)*'", C_STRING),          # 单引号字符串（单行）
    _Rule(r'"(?:[^"\\]|\\.)*"', C_STRING),           # 双引号字符串（单行）
    _Rule(r"\b\d+\.?\d*(?:[eE][+-]?\d+)?\b", C_NUMBER),
    _Rule(r"@\w+", C_DECORATOR),
]

_C_FAMILY_KEYWORDS = [
    "alignas","alignof","auto","bool","break","case","catch","char","class",
    "const","constexpr","continue","decltype","default","delete","do","double",
    "else","enum","explicit","export","extern","false","float","for","friend",
    "goto","if","inline","int","long","mutable","namespace","new","noexcept",
    "nullptr","operator","override","private","protected","public","register",
    "return","short","signed","sizeof","static","struct","switch","template",
    "this","throw","true","try","typedef","typeid","typename","union","unsigned",
    "using","virtual","void","volatile","while",
]

_SINGLE_LINE_RULES[".cpp"] = [
    _kw_rule(_C_FAMILY_KEYWORDS),
    _Rule(r"//.*$", C_COMMENT, italic=True),
    _Rule(r"'(?:[^'\\]|\\.)*'", C_STRING),
    _Rule(r'"(?:[^"\\]|\\.)*"', C_STRING),
    _Rule(r"\b\d+\.?\d*(?:[eE][+-]?\d+)?\b", C_NUMBER),
    _Rule(r"^#\s*\w+.*$", C_PREPROC),
]

for _ext in (".c", ".h", ".hpp"):
    _SINGLE_LINE_RULES[_ext] = _SINGLE_LINE_RULES[".cpp"]

_SINGLE_LINE_RULES[".js"] = [
    _kw_rule(["async","await","break","case","catch","class","const","continue",
              "debugger","default","delete","do","else","export","extends","false",
              "finally","for","function","if","import","in","instanceof","let",
              "new","null","return","super","switch","this","throw","true","try",
              "typeof","undefined","var","void","while","with","yield"]),
    _Rule(r"//.*$", C_COMMENT, italic=True),
    _Rule(r"'(?:[^'\\]|\\.)*'", C_STRING),
    _Rule(r'"(?:[^"\\]|\\.)*"', C_STRING),
    _Rule(r"\b\d+\.?\d*(?:[eE][+-]?\d+)?\b", C_NUMBER),
]

_SINGLE_LINE_RULES[".ts"] = [
    _kw_rule(["as","async","await","break","case","catch","class","const",
              "continue","debugger","default","delete","do","else","enum",
              "export","extends","false","finally","for","function","if",
              "implements","import","in","instanceof","interface","let","new",
              "null","return","super","switch","this","throw","true","try",
              "type","typeof","undefined","var","void","while","with","yield"]),
    _Rule(r"//.*$", C_COMMENT, italic=True),
    _Rule(r"'(?:[^'\\]|\\.)*'", C_STRING),
    _Rule(r'"(?:[^"\\]|\\.)*"', C_STRING),
    _Rule(r"\b\d+\.?\d*(?:[eE][+-]?\d+)?\b", C_NUMBER),
]

_SINGLE_LINE_RULES[".sh"] = [
    _kw_rule(["if","then","else","elif","fi","for","while","do","done","case",
              "esac","function","return","exit","export","local","source","echo","read"]),
    _Rule(r"#.*$", C_COMMENT, italic=True),
    _Rule(r"'(?:[^'\\]|\\.)*'", C_STRING),
    _Rule(r'"(?:[^"\\]|\\.)*"', C_STRING),
    _Rule(r"\b\d+\.?\d*(?:[eE][+-]?\d+)?\b", C_NUMBER),
]

_SINGLE_LINE_RULES[".xml"] = [
    _Rule(r'"[^"]*"', C_STRING),
    _Rule(r"</?[\w:\-]+[^>]*>", C_KEYWORD),
]

_SINGLE_LINE_RULES[".html"] = _SINGLE_LINE_RULES[".xml"]

_SINGLE_LINE_RULES[".java"] = [
    _kw_rule(["abstract","assert","boolean","break","byte","case","catch",
              "char","class","const","continue","default","do","double",
              "else","enum","extends","false","final","finally","float",
              "for","goto","if","implements","import","instanceof","int",
              "interface","long","native","new","null","package","private",
              "protected","public","return","short","static","strictfp",
              "super","switch","synchronized","this","throw","throws",
              "transient","true","try","void","volatile","while"]),
    _Rule(r"//.*$", C_COMMENT, italic=True),
    _Rule(r"'(?:[^'\\]|\\.)*'", C_STRING),
    _Rule(r'"(?:[^"\\]|\\.)*"', C_STRING),
    _Rule(r"\b\d+\.?\d*(?:[eE][+-]?\d+)?\b", C_NUMBER),
]

_DEFAULT_RULES = _SINGLE_LINE_RULES[".cpp"]


# ===========================================================================
#  跨行格式（docstring / 块注释）
# ===========================================================================

_FMT_DOCSTRING = QTextCharFormat()
_FMT_DOCSTRING.setForeground(QColor(C_COMMENT))
_FMT_DOCSTRING.setFontItalic(True)

_FMT_BLOCK_COMMENT = QTextCharFormat()
_FMT_BLOCK_COMMENT.setForeground(QColor(C_COMMENT))
_FMT_BLOCK_COMMENT.setFontItalic(True)


# ===========================================================================
#  工具
# ===========================================================================

CODE_EXTENSIONS = set(_SINGLE_LINE_RULES.keys()) | {
    ".pyw", ".cc", ".cxx", ".hxx", ".jsx", ".tsx", ".m", ".mm"}

TEXT_EXTENSIONS = {".txt", ".md", ".ini", ".cfg", ".log", ".yml", ".yaml",
                   ".toml", ".csv", ".rst", ".tex", ".markdown"}

MEDIA_EXTENSIONS = {".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv",
                    ".mp3", ".wav", ".flac", ".ogg", ".aac", ".wma"}

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".svg", ".ico"}


def is_code_file(ext: str) -> bool:
    return ext.lower() in CODE_EXTENSIONS


def is_media_file(ext: str) -> bool:
    return ext.lower() in MEDIA_EXTENSIONS or ext.lower() in IMAGE_EXTENSIONS


# ===========================================================================
#  高亮器（支持跨行状态机）
# ===========================================================================

class CodeHighlighter(QSyntaxHighlighter):
    """逐行语法高亮器，通过 previousBlockState/currentBlockState 支持跨行构造。"""

    def __init__(self, parent, ext: str = ""):
        super().__init__(parent)
        self._rules = _SINGLE_LINE_RULES.get(ext.lower(), _DEFAULT_RULES)
        self._ext = ext.lower()
        # 是否需要处理跨行
        self._has_docstrings = self._ext in (".py",)
        self._has_block_comment = self._ext in (
            ".cpp", ".c", ".h", ".hpp", ".js", ".ts", ".java")

    def highlightBlock(self, text: str) -> None:
        # 1) 单行规则
        self._apply_rules(text)

        # 2) 跨行状态机
        if self._has_docstrings or self._has_block_comment:
            self._handle_multiline(text)

    # ------------------------------------------------------------------
    #  单行规则
    # ------------------------------------------------------------------

    def _apply_rules(self, text: str) -> None:
        for rule in self._rules:
            for m in rule.pattern.finditer(text):
                start, end = m.span()
                if end > start:
                    self.setFormat(start, end - start, rule.fmt)

    # ------------------------------------------------------------------
    #  跨行状态机
    # ------------------------------------------------------------------

    def _handle_multiline(self, text: str) -> None:
        prev = self.previousBlockState()

        # ----- Python docstring ------------------------------------------
        if self._has_docstrings:
            if prev == ST_DOCSTRING_DQ:
                self._close_multiline(text, '"""', ST_DOCSTRING_DQ, _FMT_DOCSTRING)
                return
            if prev == ST_DOCSTRING_SQ:
                self._close_multiline(text, "'''", ST_DOCSTRING_SQ, _FMT_DOCSTRING)
                return
            # 非跨行状态：查找新的 docstring 开始
            opened = self._open_docstring(text, '"""', ST_DOCSTRING_DQ)
            if not opened:
                opened = self._open_docstring(text, "'''", ST_DOCSTRING_SQ)
            if not opened:
                self.setCurrentBlockState(ST_NORMAL)

        # ----- C 风格块注释 ----------------------------------------------
        if self._has_block_comment:
            if prev == ST_BLOCK_COMMENT:
                self._close_multiline(text, "*/", ST_BLOCK_COMMENT, _FMT_BLOCK_COMMENT)
                return
            if not self._open_block_comment(text):
                self.setCurrentBlockState(ST_NORMAL)

    # ------------------------------------------------------------------
    #  跨行辅助
    # ------------------------------------------------------------------

    def _open_docstring(self, text: str, marker: str, state: int) -> bool:
        """在当前行查找 marker 开头，标记跨行状态。返回是否匹配到。"""
        start = text.find(marker)
        if start < 0:
            return False
        rest_start = start + len(marker)
        end = text.find(marker, rest_start)
        if end >= 0:
            self.setFormat(start, end - start + len(marker), _FMT_DOCSTRING)
            return True  # 同行闭合，不进入跨行状态
        else:
            self.setFormat(start, len(text) - start, _FMT_DOCSTRING)
            self.setCurrentBlockState(state)
            return True

    def _open_block_comment(self, text: str) -> bool:
        start = text.find("/*")
        if start < 0:
            return False
        end = text.find("*/", start + 2)
        if end >= 0:
            self.setFormat(start, end - start + 2, _FMT_BLOCK_COMMENT)
            return True
        else:
            self.setFormat(start, len(text) - start, _FMT_BLOCK_COMMENT)
            self.setCurrentBlockState(ST_BLOCK_COMMENT)
            return True

    def _close_multiline(self, text: str, marker: str, state: int,
                         fmt: QTextCharFormat) -> None:
        """当前块处于跨行状态，查找闭合 marker。"""
        end = text.find(marker)
        if end >= 0:
            self.setFormat(0, end + len(marker), fmt)
            self.setCurrentBlockState(ST_NORMAL)
        else:
            self.setFormat(0, len(text), fmt)
            self.setCurrentBlockState(state)
