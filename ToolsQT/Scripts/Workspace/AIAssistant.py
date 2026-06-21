"""
AIAssistant - 自包含的 AI 聊天 Widget，支持多 Session 并发。

通过 QProcess 调用本地 Claude Code (claude -p) 实现 AI 交互。
每个 Session 对应一个独立的 Claude 子进程。
主 Session 忙碌时自动创建临时 Session 执行新任务，完成后自动销毁。
"""

import json
import os
import shutil
import sys
import time
import uuid
from dataclasses import dataclass, field
from typing import Callable

from PySide6.QtCore import Qt, QProcess, QTimer, Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QComboBox, QWidget

from UI.Optional.Ui_AIAssistant import Ui_AIAssistant


# ---------------------------------------------------------------------------
# 配色常量
# ---------------------------------------------------------------------------
COLOR_USER = "#2b579a"
COLOR_CLAUDE = "#333333"
COLOR_SYSTEM = "#888888"
COLOR_ERROR = "#c0392b"


# ---------------------------------------------------------------------------
# 定位 claude CLI
# ---------------------------------------------------------------------------

def _resolve_claude_path() -> str:
    found = shutil.which("claude")
    if found:
        return found
    if sys.platform == "win32":
        for base in (os.environ.get("APPDATA", ""),
                     os.environ.get("LOCALAPPDATA", ""),
                     os.path.expanduser("~\\AppData\\Roaming"),
                     os.path.expanduser("~\\AppData\\Local")):
            if not base:
                continue
            for ext in (".cmd", ".ps1", ".bat", ".exe", ""):
                candidate = os.path.join(base, "npm", f"claude{ext}")
                if os.path.isfile(candidate):
                    return candidate
    for candidate in (
        "/usr/local/bin/claude",
        os.path.expanduser("~/.npm-global/bin/claude"),
    ):
        if os.path.isfile(candidate):
            return candidate
    return "claude"


CLAUDE_EXE: str = _resolve_claude_path()


# ===========================================================================
#  SessionData — 每个 Claude 会话的完整状态
# ===========================================================================

@dataclass
class SessionData:
    session_id: str
    process: QProcess | None = None
    chat_html: str = ""
    busy: bool = False
    working_dir: str = ""
    auto_save_path: str = ""
    started: bool = False
    warming_up: bool = False             # Session 预热进行中（锁定 UI + 丢弃 stdout）
    is_temp: bool = False
    label: str = ""                      # 下拉框显示名
    on_done: Callable[[str], None] | None = None  # 临时 Session 完成回调
    completed_at: float = 0.0            # 临时 Session 完成时间戳（>0 表示已完成）

    # 流式输出状态
    stream_text: str = ""
    stream_partial: str = ""
    stream_start_pos: int = 0


# ===========================================================================
#  AIAssistant Widget
# ===========================================================================

class AIAssistant(QWidget, Ui_AIAssistant):
    """AI 聊天面板：支持多 Session 并发。

    下拉框切换 Session 查看聊天记录。
    主 Session 忙碌时，一键AI配音等任务自动走临时 Session。
    """

    status_message = Signal(str, int)
    response_received = Signal(str)

    def __init__(self, parent: QWidget | None = None,
                 session_id: str | None = None) -> None:
        super().__init__(parent)
        self.setupUi(self)

        # ----- Session 下拉框（插入到 replyTextEdit 上方）-------------------
        self.sessionCombo = QComboBox()
        self.sessionCombo.setStyleSheet(
            "QComboBox { font-size: 12px; padding: 2px 4px; }")
        self.sessionCombo.currentIndexChanged.connect(self._on_session_changed)
        self.verticalLayout.insertWidget(0, self.sessionCombo)

        # ----- 会话管理 ----------------------------------------------------
        self._sessions: dict[str, SessionData] = {}
        self._current_sid: str = ""

        main_id = session_id or str(uuid.uuid4())
        self._add_session(main_id, label="项目 Session", is_temp=False)
        self._current_sid = main_id

        # ----- 滚动条 ----------------------------------------------------
        self.replyTextEdit.setStyleSheet(
            "QTextEdit { font-size: 14px; padding: 8px; }"
            "QScrollBar:vertical { width: 14px; }"
            "QScrollBar::handle:vertical {"
            "  min-height: 40px; background: #c0c0c0;"
            "  border-radius: 5px; border: 2px solid transparent; }"
            "QScrollBar::handle:vertical:hover { background: #a0a0a0; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
        )

        # ----- 思考计时器 --------------------------------------------------
        self._busy_start: float = 0.0
        self._elapsed_timer = QTimer(self)
        self._elapsed_timer.setInterval(200)         # 高频触发，用 int() 归一化到秒
        self._elapsed_timer.setTimerType(Qt.PreciseTimer)
        self._elapsed_timer.timeout.connect(self._update_elapsed)

        # ----- 信号连接 ----------------------------------------------------
        self.sendButton.clicked.connect(self._on_send)
        self.inputLineEdit.returnPressed.connect(self._on_send)

    # =======================================================================
    #  公共 API
    # =======================================================================

    @property
    def session_id(self) -> str:
        return self._current_sid

    @property
    def current_session(self) -> SessionData:
        return self._sessions[self._current_sid]

    def ask(self, prompt: str) -> None:
        self.inputLineEdit.setText(prompt)
        self._on_send()

    # ===================================================================
    #  Session 管理
    # ===================================================================

    def _add_session(self, sid: str, label: str = "",
                     is_temp: bool = False) -> SessionData:
        s = SessionData(session_id=sid, label=label, is_temp=is_temp)
        self._sessions[sid] = s
        self.sessionCombo.blockSignals(True)
        self.sessionCombo.addItem(label, sid)
        self.sessionCombo.blockSignals(False)
        return s

    def _remove_session(self, sid: str) -> None:
        if sid not in self._sessions:
            return
        s = self._sessions[sid]
        if s.process is not None:
            s.process.close()
            s.process.deleteLater()
        # 从下拉框移除
        for i in range(self.sessionCombo.count()):
            if self.sessionCombo.itemData(i) == sid:
                self.sessionCombo.removeItem(i)
                break
        del self._sessions[sid]

    def _switch_to_session(self, sid: str) -> None:
        if sid == self._current_sid:
            return
        # 保存当前会话的聊天内容
        if self._current_sid and self._current_sid in self._sessions:
            self._sessions[self._current_sid].chat_html = (
                self.replyTextEdit.toHtml())
        # 切换到新会话
        self._current_sid = sid
        s = self._sessions[sid]
        self.replyTextEdit.setHtml(s.chat_html)
        self._set_busy(s.busy)

        # 将选中 Session 置顶到下拉框最上方
        self.sessionCombo.blockSignals(True)
        for i in range(self.sessionCombo.count()):
            if self.sessionCombo.itemData(i) == sid:
                text = self.sessionCombo.itemText(i)
                data = self.sessionCombo.itemData(i)
                self.sessionCombo.removeItem(i)
                self.sessionCombo.insertItem(0, text, data)
                self.sessionCombo.setCurrentIndex(0)
                break
        self.sessionCombo.blockSignals(False)

    def _on_session_changed(self, index: int) -> None:
        if index < 0:
            return
        sid = self.sessionCombo.itemData(index)
        if sid and sid != self._current_sid:
            # 离开的旧 Session 如果是已完成的临时 Session，启动冷却
            old = self._sessions.get(self._current_sid)
            if old and old.is_temp and old.completed_at > 0:
                self._start_temp_cooldown(old)
            self._switch_to_session(sid)

    # ===================================================================
    #  临时 Session（主 Session 忙碌时自动创建）
    # ===================================================================

    def request_temp_session(self, prompt: str, working_dir: str,
                             on_done: Callable[[str], None],
                             label: str = "临时任务") -> str | None:
        """主 Session 忙碌时创建临时 Session 执行 prompt。

        完成后自动调用 on_done(response_text) 并销毁临时 Session。
        返回 session_id，如果主 Session 空闲则返回 None（应在主 Session 执行）。
        """
        main_sessions = [s for s in self._sessions.values() if not s.is_temp]
        main_sid = main_sessions[0].session_id if main_sessions else ""
        main = self._sessions.get(main_sid)

        if main and not main.busy:
            return None  # 主 Session 空闲，调用方应直接走主 Session

        # 创建临时 Session
        temp_sid = str(uuid.uuid4())
        s = self._add_session(temp_sid, label=label, is_temp=True)
        s.working_dir = working_dir
        s.on_done = on_done
        s.busy = True
        self._switch_to_session(temp_sid)

        self._append_user(prompt, label="[🤖 临时任务]")
        self._do_send(prompt, s)
        return temp_sid

    def _on_temp_done(self, s: SessionData, response: str) -> None:
        """临时 Session 完成：执行回调，标记完成，等待用户离开后冷却 3 分钟再关闭。"""
        if s.on_done:
            s.on_done(response)
        s.completed_at = time.time()
        # 更新下拉框标签
        for i in range(self.sessionCombo.count()):
            if self.sessionCombo.itemData(i) == s.session_id:
                self.sessionCombo.setItemText(i, f"{s.label} ✅")
                break
        # 如果用户当前不在这个临时 Session，立即启动冷却
        if self._current_sid != s.session_id:
            self._start_temp_cooldown(s)

    def _start_temp_cooldown(self, s: SessionData) -> None:
        """3 分钟冷却后清理临时 Session。"""
        from PySide6.QtCore import QTimer
        def _cleanup():
            if (self._current_sid != s.session_id
                    and s.session_id in self._sessions
                    and time.time() - s.completed_at >= 180):
                self._remove_session(s.session_id)
        QTimer.singleShot(180_000, _cleanup)

    # ===================================================================
    #  Session 切换 & 历史存取
    # ===================================================================

    def switch_session(self, session_id: str, working_dir: str = "") -> None:
        """切换到指定项目专属的 Claude 会话。"""
        # 移除旧的主 Session（如果存在且不同）
        old_main = next((sid for sid, sd in self._sessions.items()
                         if not sd.is_temp and sid != session_id), None)
        if old_main:
            self._remove_session(old_main)

        # 新主 Session
        if session_id not in self._sessions:
            self._add_session(session_id, label="项目 Session", is_temp=False)
        self._switch_to_session(session_id)

        s = self._sessions[session_id]
        s.started = False
        s.working_dir = working_dir
        s.auto_save_path = ""
        self.replyTextEdit.clear()
        self._append_system(f"已切换至项目 Session: {session_id}")
        if working_dir:
            self._append_system(f"工作目录: {working_dir}")
        self._warmup_session()

    def load_chat(self, file_path: str) -> None:
        if not os.path.isfile(file_path):
            return
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                html = f.read()
            self.replyTextEdit.setHtml(html)
            self.current_session.chat_html = html
        except (OSError, UnicodeDecodeError):
            pass

    def save_chat(self, file_path: str) -> None:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(self.replyTextEdit.toHtml())
        except OSError:
            pass

    def set_auto_save_path(self, path: str) -> None:
        self.current_session.auto_save_path = path

    def _warmup_session(self) -> None:
        """预热 Claude session：直接复用 _do_send 通路发送隐藏消息。"""
        s = self.current_session
        s.warming_up = True
        self._set_busy(False)  # 按钮显示「启动中…」

        def _start_warmup() -> None:
            # 确保 session 未被切换 / 销毁
            if s.warming_up and s.session_id in self._sessions:
                self._do_send("ok", s, silent=True)

        # 延迟 50ms 确保 UI 先渲染「启动中…」
        defer = QTimer(self)
        defer.setSingleShot(True)
        defer.timeout.connect(_start_warmup)
        defer.start(50)

    # =======================================================================
    #  显示事件
    # =======================================================================

    def showEvent(self, event) -> None:
        super().showEvent(event)
        scrollbar = self.replyTextEdit.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    # =======================================================================
    #  Claude 交互
    # =======================================================================

    def _on_send(self) -> None:
        s = self.current_session
        if s.warming_up:
            self.status_message.emit("Claude Session 正在启动中，请稍候…", 3000)
            return
        if s.busy:
            self._cancel_current()
            return
        text = self.inputLineEdit.text().strip()
        if not text:
            return
        self._append_user(text)
        self.inputLineEdit.clear()
        self._do_send(text, s)

    def _cancel_current(self) -> None:
        """取消当前 Session 正在执行的 Claude 进程。"""
        s = self.current_session
        if s.process and s.process.state() != QProcess.NotRunning:
            # 断开 errorOccurred，防止 kill 触发"进程崩溃"误报
            s.process.errorOccurred.disconnect(self._on_error)
            s.process.kill()
        self._set_busy(False)
        self._append_system("(已取消)", COLOR_SYSTEM)

    def _do_send(self, text: str, s: SessionData, silent: bool = False) -> None:
        """启动 QProcess，使用 stream-json 格式实现流式输出。

        silent=True 时不在聊天框显示任何内容（用于预热消息）。
        """
        self._set_busy(True)

        s.stream_text = ""
        s.stream_partial = ""

        if not silent:
            s.stream_start_pos = self._get_end_position()
            self._append_html(
                f'<br><b style="color:{COLOR_CLAUDE};">Claude</b>：'
                f'<span style="color:#888;">⏳ 等待响应...</span>'
            )

        s.process = QProcess(self)
        s.process.setProcessChannelMode(QProcess.SeparateChannels)
        s.process.setStandardInputFile(QProcess.nullDevice())
        if s.working_dir:
            s.process.setWorkingDirectory(s.working_dir)
        s.process.readyReadStandardOutput.connect(self._on_stdout)
        s.process.finished.connect(self._on_finished)
        s.process.errorOccurred.connect(self._on_error)

        if s.started:
            session_arg = "--resume"
        else:
            session_arg = "--session-id"
            s.started = True

        args = [
            "-p", text,
            session_arg, s.session_id,
            "--output-format", "stream-json",
            "--include-partial-messages",
            "--verbose",
            "--dangerously-skip-permissions",
        ]
        s.process.start(CLAUDE_EXE, args)

    def _find_session_by_process(self) -> SessionData | None:
        """根据 sender QProcess 定位所属 Session。"""
        proc = self.sender()
        for s in self._sessions.values():
            if s.process is proc:
                return s
        return None

    def _on_stdout(self) -> None:
        s = self._find_session_by_process()
        if s is None or s.process is None:
            return
        # 预热消息的流式输出不显示在聊天框
        if s.warming_up:
            raw = s.process.readAllStandardOutput().data()
            s.stream_text += raw.decode("utf-8", errors="replace")
            return
        raw = s.process.readAllStandardOutput().data()
        chunk = s.stream_partial + raw.decode("utf-8", errors="replace")
        s.stream_partial = ""

        lines = chunk.split("\n")
        if not chunk.endswith("\n"):
            s.stream_partial = lines.pop()

        for line in lines:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue

            msg_type = data.get("type")
            if msg_type == "stream_event":
                event = data.get("event", {})
                if event.get("type") == "content_block_delta":
                    delta = event.get("delta", {})
                    if delta.get("type") == "text_delta":
                        s.stream_text += delta.get("text", "")
                        # 只有当前显示的 Session 才刷新 UI
                        if s.session_id == self._current_sid:
                            self._refresh_stream_display(s)

    def _on_finished(self) -> None:
        s = self._find_session_by_process()
        if s is None or s.process is None:
            return
        # 断开 errorOccurred，防止进程异常退出时双重清理
        s.process.errorOccurred.disconnect(self._on_error)

        # ── 预热消息完成 → 清理痕迹、恢复 UI ──────────────────────
        if s.warming_up:
            s.warming_up = False
            s.warming_up = False
            s.busy = False
            s.process.close()
            s.process.deleteLater()
            s.process = None
            # s.started 保持 True（由预热 _do_send 设置），
            # 用户第一条消息用 --resume 续接已有 session
            self._set_busy(False)
            return

        self._set_busy(False)

        if s.stream_text.strip():
            if s.session_id == self._current_sid:
                self._refresh_stream_display(s)
            s.process.close()
            s.process.deleteLater()
            s.process = None

            if s.is_temp:
                resp = s.stream_text
                self._on_temp_done(s, resp)
            else:
                self.status_message.emit("完成", 2000)
                self.response_received.emit(s.stream_text)
                if s.auto_save_path:
                    self.save_chat(s.auto_save_path)
        else:
            if s.session_id == self._current_sid:
                self._clear_stream_placeholder(s)
            s.process.close()
            s.process.deleteLater()
            s.process = None
            self._append_system("(Claude 没有返回内容)", COLOR_ERROR)
            if not s.is_temp:
                self.response_received.emit("")

    # =======================================================================
    #  流式显示
    # =======================================================================

    def _get_end_position(self) -> int:
        cursor = self.replyTextEdit.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        return cursor.position()

    def _refresh_stream_display(self, s: SessionData) -> None:
        safe = s.stream_text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        html = (
            f'<br><b style="color:{COLOR_CLAUDE};">Claude</b>：'
            f'<pre style="white-space:pre-wrap;margin:4px 0;font-family:inherit;">'
            f'{safe}</pre>'
        )
        cursor = self.replyTextEdit.textCursor()
        cursor.setPosition(s.stream_start_pos)
        cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
        cursor.insertHtml(html)

        scrollbar = self.replyTextEdit.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _clear_stream_placeholder(self, s: SessionData) -> None:
        cursor = self.replyTextEdit.textCursor()
        cursor.setPosition(s.stream_start_pos)
        cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
        cursor.insertText("")

    # =======================================================================
    #  错误 / 状态
    # =======================================================================

    def _on_error(self, error: QProcess.ProcessError) -> None:
        s = self._find_session_by_process()
        if s is None or s.process is None:
            return
        # 断开 finished，防止进程异常退出时双重清理
        s.process.finished.disconnect(self._on_finished)

        # 预热消息错误 → 静默清理
        if s.warming_up:
            s.warming_up = False
            s.warming_up = False
            s.busy = False
            s.started = False
            s.process.close()
            s.process.deleteLater()
            s.process = None
            self._set_busy(False)
            return

        self._set_busy(False)
        error_msgs = {
            QProcess.FailedToStart: "无法启动 claude 命令，请确认 CLI 已安装且在 PATH 中。",
            QProcess.Crashed: "claude 进程崩溃。",
            QProcess.Timedout: "claude 调用超时。",
            QProcess.WriteError: "写入 claude 进程失败。",
            QProcess.ReadError: "读取 claude 输出失败。",
            QProcess.UnknownError: "claude 发生未知错误。",
        }
        msg = error_msgs.get(error, f"QProcess 错误码：{error}")
        self._append_system(f"错误: {msg}", COLOR_ERROR)
        s.process.close()
        s.process.deleteLater()
        s.process = None

    def _set_busy(self, busy: bool) -> None:
        s = self.current_session
        s.busy = busy
        if s.warming_up:
            self.sendButton.setText("启动中…")
            self.sendButton.setEnabled(False)
            self.inputLineEdit.setEnabled(False)
            self._elapsed_timer.stop()
        elif busy:
            self._busy_start = time.time()
            self._update_elapsed()
            self._elapsed_timer.start()
            self.sendButton.setText("取消")
            self.sendButton.setEnabled(True)
            self.sendButton.setStyleSheet(
                "QPushButton { font-size: 13px; padding: 6px;"
                "  background: #ef9a9a; color: #b71c1c; border: none; border-radius: 4px; }"
                "QPushButton:hover { background: #e57373; }"
                "QPushButton:pressed { background: #ef5350; }")
            self.inputLineEdit.setEnabled(False)
        else:
            self._elapsed_timer.stop()
            self._busy_start = 0.0
            self.inputLineEdit.setPlaceholderText("")
            self.sendButton.setText("发送")
            self.sendButton.setEnabled(True)
            self.sendButton.setStyleSheet("")
            self.inputLineEdit.setEnabled(True)

    def _update_elapsed(self) -> None:
        if self._busy_start <= 0:
            return
        elapsed = int(time.time() - self._busy_start)
        if elapsed == getattr(self, '_last_elapsed', -1):
            return                          # 秒数未变，跳过 setPlaceholderText
        self._last_elapsed = elapsed
        h, m, s = elapsed // 3600, (elapsed % 3600) // 60, elapsed % 60
        if h > 0:
            self.inputLineEdit.setPlaceholderText(f"AI 思考中… {h:02d}:{m:02d}:{s:02d}")
        else:
            self.inputLineEdit.setPlaceholderText(f"AI 思考中… {m:02d}:{s:02d}")
        self.inputLineEdit.repaint()

    # =======================================================================
    #  消息显示
    # =======================================================================

    def _append_user(self, text: str, label: str = "你") -> None:
        self._append_html(f'<b style="color:{COLOR_USER};">{label}</b>：{text}</b>')

    def _append_system(self, text: str, color: str = COLOR_SYSTEM) -> None:
        safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self._append_html(f'<i style="color:{color};">{safe}</i>')

    def _append_html(self, html: str) -> None:
        self.replyTextEdit.append(html)
        scrollbar = self.replyTextEdit.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    # =======================================================================
    #  外部调用（供 Dubbing / CharacterCard 等模块使用）
    # =======================================================================

    @property
    def _is_busy(self) -> bool:
        """兼容旧代码的属性访问。"""
        return self.current_session.busy

    def _send_message(self, prompt: str) -> None:
        s = self.current_session
        # 第一条真实消息即是有效的 session 初始化，取消待定的预热
        # 防止预热 QProcess 在 50ms 后覆盖当前进程导致响应丢失
        s.warming_up = False
        self._do_send(prompt, s)
