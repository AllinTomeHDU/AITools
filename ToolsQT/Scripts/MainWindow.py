"""
MainWindow 控制器 — 管理主窗口布局、菜单、子模块加载、文件/项目打开和设置持久化。
"""

import os
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QFileDialog,
    QMainWindow,
    QMenu,
    QMessageBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
)

from UI.Ui_MainWindow import Ui_MainWindow
from Scripts.Workspace.AIAssistant import AIAssistant
from Scripts.Contentspace import Contentspace
from Scripts.Extention.LogPanel import LogPanel
from Scripts.ProjectManager import (
    FileSystemPanel,
    RecentProjects,
    ProjectSessionManager,
    ai_history_path,
    collect_text_files,
    create_temp_project,
    normalize_project_root,
    resolve_project_id,
    resolve_source_file,
)
from Scripts.Workspace import WorkspacePanel


# ---------------------------------------------------------------------------
#  路径常量
# ---------------------------------------------------------------------------
_ROOT = Path(__file__).parent.parent
SAVED_ROOT = str(_ROOT / "Saved")
DEFAULT_CONFIG = str(_ROOT / "Config" / "DefaultSettings.ini")
SAVED_CONFIG = str(_ROOT / "Saved" / "Config" / "SavedSettings.ini")
RECENT_PROJECTS_PATH = str(_ROOT / "Saved" / "Projects" / "RecentProjects.json")
AI_SESSIONS_PATH = str(_ROOT / "Saved" / "Projects" / "ProjectAISessions.json")


def _load_settings_source() -> QSettings:
    """选择配置源：优先读取 Saved 配置，不存在则用 Default 配置。"""
    if Path(SAVED_CONFIG).exists():
        return QSettings(SAVED_CONFIG, QSettings.IniFormat)
    return QSettings(DEFAULT_CONFIG, QSettings.IniFormat)


# ===========================================================================
#  MainWindow
# ===========================================================================

class MainWindow(QMainWindow, Ui_MainWindow):
    """主窗口：加载 MainWindow.ui 外壳，构建 QSplitter 模块化布局。"""

    def __init__(self, version: str = "") -> None:
        super().__init__()
        self.setupUi(self)

        # 隐藏未使用的菜单项，保留功能设置和软件设置
        for action in (self.actionEditorSettings, self.actionProjectSettings):
            action.setVisible(False)
        self.actionProject.setText("功能设置")
        self.actionEditor.setText("软件设置")
        self.actionEditor.setEnabled(False)  # 软件设置暂未实现

        # ----- 标题栏 ------------------------------------------------------
        title = f"AI Tools (version {version})" if version else "AI Tools"
        self.setWindowTitle(title)

        # ---- App 图标 ---------------------------------------------------
        icon_path = str(_ROOT / "Assets" / "icons" / "App.jpg")
        if os.path.isfile(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # ----- 设置管理器 --------------------------------------------------
        self._settings = _load_settings_source()

        # ----- 最近项目 + AI Session 管理 ---------------------------------
        self._recent = RecentProjects(RECENT_PROJECTS_PATH)
        self._session_mgr = ProjectSessionManager(AI_SESSIONS_PATH)

        # ----- 构建主布局 --------------------------------------------------
        self._current_file: str = ""
        self._current_project: str = ""
        self._build_layout()

        # ----- AI 助手面板（懒加载）-----------------------------------------
        self._ai_assistant: AIAssistant | None = None

        # ----- 菜单连接 ----------------------------------------------------
        self.actionOpenFile.triggered.connect(self._on_open_file)
        self.actionOpenProject.triggered.connect(self._on_open_project)
        self.actionAI_Asister.toggled.connect(self._on_toggle_ai)
        self.actionProject.triggered.connect(
            lambda: self.contentspace.show_settings())

        # 最近项目子菜单（动态生成）
        self._recent_menu = QMenu("打开最近的项目", self)
        self.actionRecentProject.setMenu(self._recent_menu)
        self._recent_menu.aboutToShow.connect(self._populate_recent_menu)

        # ----- 恢复设置 + 应用面板尺寸 ------------------------------------
        self._saved_splitter_sizes: list[int] | None = None
        self._restore_settings()
        self._apply_splitter_sizes()  # 在所有面板就绪后统一应用

        # ----- Tick 系统（每秒触发）------------------------------------------
        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(1000)
        self._tick_timer.timeout.connect(self._on_tick)
        self._tick_timer.start()

    # =======================================================================
    #  布局构建
    # =======================================================================

    def _build_layout(self) -> None:
        """构建 QSplitter 主布局：文件树 | 文档+日志 | AI助手。"""

        # --- 左侧：文件树面板 -------------------------------------------------
        self.file_system = FileSystemPanel()
        self.file_system.setMinimumWidth(180)  # 防止被 splitter 挤压消失
        self.file_system.file_clicked.connect(self._on_file_clicked)
        self.file_system.on_batch_dubbing = self._on_batch_dubbing
        self.file_system.on_batch_tts = self._on_batch_tts
        self.file_system.on_clear_dir = self._on_clear_dir

        # --- 中间：工作区 + 日志 -------------------------------------------
        self.contentspace = Contentspace()
        self.contentspace.file_opened.connect(self._on_file_opened)
        self.contentspace.dubbing_requested.connect(self._on_dubbing_clicked)
        self.contentspace.generate_dubbing_clicked.connect(self._on_generate_dubbing_clicked)
        self.contentspace.segment_regenerate.connect(self._on_segment_regenerate)
        self.contentspace.tts_preload_toggle.connect(self._on_tts_preload_toggle)

        self.log_panel = LogPanel()

        center_splitter = QSplitter(Qt.Vertical)
        center_splitter.addWidget(self.contentspace.widget)
        center_splitter.addWidget(self.log_panel)
        center_splitter.setStretchFactor(0, 3)
        center_splitter.setStretchFactor(1, 1)

        # --- 右侧：工作区标签页 ---------------------------------------------
        self.right_tabs = QTabWidget()
        self.right_tabs.setMinimumWidth(250)
        self.right_tabs.setTabsClosable(False)
        self._workspace_panel = WorkspacePanel()
        self.right_tabs.addTab(self._workspace_panel, "Workspace")

        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.addWidget(self.file_system)
        self.main_splitter.addWidget(center_splitter)
        self.main_splitter.addWidget(self.right_tabs)
        self.main_splitter.setCollapsible(0, False)  # 文件树不可折叠消失
        self.main_splitter.setStretchFactor(0, 1)
        self.main_splitter.setStretchFactor(1, 4)
        self.main_splitter.setStretchFactor(2, 0)

        layout = QVBoxLayout(self.centralwidget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.main_splitter)

    # =======================================================================
    #  菜单：打开文件
    # =======================================================================

    def _on_open_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "打开文件", "",
            "所有支持的文件 (*.cpp *.c *.h *.py *.js *.ts *.json *.txt *.md *.ini *.xml "
            "*.sh *.java *.go *.rs *.html *.css *.yaml *.yml *.toml "
            "*.mp4 *.avi *.mkv *.mp3 *.wav);;所有文件 (*)"
        )
        if not path:
            return
        self._current_file = path
        proj_dir = create_temp_project(path, SAVED_ROOT)
        self._set_project_root(proj_dir)

    # =======================================================================
    #  菜单：打开项目
    # =======================================================================

    def _set_project_root(self, path: str) -> None:
        """切换到指定项目目录，自动关联项目ID和AI Session。"""
        if os.path.basename(path.rstrip("/\\")) == ".ai_project":
            path = os.path.dirname(path)
            self.log_panel.info(f".ai_project 是元数据目录，已自动切换为父目录：{path}")

        self._save_current_chat()

        self._current_project = path
        self.contentspace.set_project_dir(path)
        self._workspace_panel.set_project_dir(path)
        pid = resolve_project_id(path)
        name = os.path.basename(path)

        self.file_system.set_project(path)

        # 记录最近项目
        self._recent.touch(pid, name, path)

        # 切换 AI Session（按项目ID）
        self._switch_ai_session(pid, path)

        # 临时项目 → 打开源文件；普通项目 → 清空工作区
        source = resolve_source_file(path)
        if source:
            self._current_file = source
            self.contentspace.open_file(source)
        else:
            self._workspace_panel.clear_file()
            self.contentspace.textEditor.clear()
            self.contentspace.contentStack.setCurrentIndex(0)

    def _switch_ai_session(self, project_id: str, project_path: str) -> None:
        project_path = normalize_project_root(project_path)
        sid = self._session_mgr.get(project_id)
        if sid is None:
            sid = self._session_mgr.register(project_id)

        if self._ai_assistant is not None:
            self._ai_assistant.switch_session(sid, project_path)
            self._ai_assistant.set_auto_save_path(ai_history_path(project_path))
            self._ai_assistant.load_chat(ai_history_path(project_path))

    def _save_current_chat(self) -> None:
        """保存当前项目的 AI 聊天历史。"""
        if self._ai_assistant is None or not self._current_project:
            return
        self._ai_assistant.save_chat(ai_history_path(self._current_project))

    def _on_open_project(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "打开项目", "")
        if not path:
            return
        self._set_project_root(path)

    # =======================================================================
    #  菜单：最近项目
    # =======================================================================

    def _populate_recent_menu(self) -> None:
        self._recent_menu.clear()
        entries = self._recent.entries
        if not entries:
            act = QAction("(无最近项目)", self)
            act.setEnabled(False)
            self._recent_menu.addAction(act)
        else:
            for e in entries:
                label = f"{e['name']}  [{e['last_access']}]"
                act = QAction(label, self)
                act.setToolTip(e["path"])
                act.triggered.connect(lambda checked, p=e["path"]: self._open_recent(p))
                self._recent_menu.addAction(act)

    def _open_recent(self, path: str) -> None:
        if os.path.isdir(path):
            self._set_project_root(path)

    # =======================================================================
    #  文件点击
    # =======================================================================

    def _on_file_clicked(self, path: str) -> None:
        self._current_file = path
        self.contentspace.open_file(path)

    def _on_batch_dubbing(self, folder_path: str) -> None:
        """遍历 Text 文件夹下所有文档文件，逐个加入配音队列。"""
        proj_dir = self._current_project
        if not proj_dir:
            return

        if self._ai_assistant is None:
            self.actionAI_Asister.blockSignals(True)
            self.actionAI_Asister.setChecked(True)
            self.actionAI_Asister.blockSignals(False)
            self._show_ai_panel(select=False)

        files = collect_text_files(folder_path)
        if not files:
            self.log_panel.info("Text 文件夹中没有可配音的文档文件。")
            return

        self.log_panel.info(f"批量配音：共 {len(files)} 个文件，开始排队…")
        for f in files:
            self._workspace_panel.enqueue_dubbing(f, proj_dir)
        self._workspace_panel.process_dubbing_queue()

    def _on_batch_tts(self, folder_path: str) -> None:
        """DubbingScripts 右键 → 启动批量 TTS 配音生成。"""
        proj_dir = self._current_project
        if not proj_dir:
            return
        self._workspace_panel.start_tts(proj_dir)

    def _on_clear_dir(self, folder_path: str) -> None:
        """清空指定目录下所有文件。"""
        from Scripts.ProjectManager import delete_file

        dirname = os.path.basename(folder_path)
        reply = QMessageBox.question(
            self, "确认清空",
            f"确定要清空 \"{dirname}\" 目录下的所有文件吗？\n此操作不可撤销。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        cleared = 0
        try:
            for entry in os.listdir(folder_path):
                full = os.path.join(folder_path, entry)
                if delete_file(full):
                    cleared += 1
            self.log_panel.info(f"已清空 {dirname}：删除 {cleared} 项")
        except OSError:
            self.log_panel.error(f"清空 {dirname} 失败")

    # =======================================================================
    #  设置持久化
    # =======================================================================

    def _restore_settings(self) -> None:
        s = self._settings
        x = s.value("window/x")
        y = s.value("window/y")
        w = s.value("window/width")
        h = s.value("window/height")
        if x is not None and y is not None and w is not None and h is not None:
            self.setGeometry(int(x), int(y), int(w), int(h))

        # 暂存 splitter 尺寸
        sizes_str = s.value("window/splitter_sizes")
        if sizes_str is not None:
            try:
                self._saved_splitter_sizes = [int(v) for v in str(sizes_str).split(",")]
            except ValueError:
                pass

        # 先恢复项目（AI 面板依赖 _current_project）
        entries = self._recent.entries
        if entries:
            self._set_project_root(entries[0]["path"])

        # 再恢复 AI 面板 + 激活标签
        ai_visible = s.value("ai/visible", "false")
        if ai_visible == "true":
            self.actionAI_Asister.blockSignals(True)
            self.actionAI_Asister.setChecked(True)
            self.actionAI_Asister.blockSignals(False)
            self._show_ai_panel(select=False)  # 懒加载面板但不跳转
        active_tab = s.value("ai/active_tab", "Workspace")
        self._restore_active_tab(active_tab)

    def _apply_splitter_sizes(self) -> None:
        """在所有面板 show/hide 就绪后统一应用保存的尺寸。"""
        if self._saved_splitter_sizes:
            # 防止保存的尺寸中有 0 值（文件树被完全隐藏）
            sizes = self._saved_splitter_sizes
            if len(sizes) == 3:
                sizes = [max(s, 100) if i == 0 else max(s, 50) for i, s in enumerate(sizes)]
            self.main_splitter.setSizes(sizes)

    def _restore_active_tab(self, tab_name: str) -> None:
        for i in range(self.right_tabs.count()):
            if self.right_tabs.tabText(i) == tab_name:
                self.right_tabs.setCurrentIndex(i)
                return

    def _save_settings(self) -> None:
        Path(SAVED_CONFIG).parent.mkdir(parents=True, exist_ok=True)
        s = QSettings(SAVED_CONFIG, QSettings.IniFormat)

        geo = self.geometry()
        s.setValue("window/x", geo.x())
        s.setValue("window/y", geo.y())
        s.setValue("window/width", geo.width())
        s.setValue("window/height", geo.height())

        sizes = self.main_splitter.sizes()
        s.setValue("window/splitter_sizes", ",".join(str(v) for v in sizes))

        s.setValue("ai/visible", "true" if self._find_ai_tab() >= 0 else "false")
        cur = self.right_tabs.currentIndex()
        s.setValue("ai/active_tab", self.right_tabs.tabText(cur) if cur >= 0 else "Workspace")

        s.sync()

    def _on_tick(self) -> None:
        """每秒 Tick：分发给子模块。"""
        self.contentspace.tick()
        self._workspace_panel.tick()

    def closeEvent(self, event) -> None:
        self._save_current_chat()
        self._save_settings()
        self._recent.save()
        super().closeEvent(event)

    # =======================================================================
    #  菜单 → AI 助手切换
    # =======================================================================

    def _on_toggle_ai(self, checked: bool) -> None:
        if checked:
            self._show_ai_panel(select=True)
        else:
            self._hide_ai_panel()

    def _show_ai_panel(self, select: bool = True) -> None:
        if self._ai_assistant is None:
            self._ai_assistant = AIAssistant()
            self._ai_assistant.status_message.connect(self._on_ai_status)
            self._workspace_panel.bind(
                self._ai_assistant, self.log_panel, self.contentspace)

            # 绑定当前项目 Session（按项目ID）
            if self._current_project:
                pid = resolve_project_id(self._current_project)
                sid = self._session_mgr.get(pid)
                if sid is None:
                    sid = self._session_mgr.register(pid)
                self._ai_assistant.switch_session(sid, self._current_project)
                self._ai_assistant.set_auto_save_path(ai_history_path(self._current_project))
                self._ai_assistant.load_chat(ai_history_path(self._current_project))

        # 添加 AI 标签页（如果还不存在）
        ai_tab_index = self._find_ai_tab()
        if ai_tab_index < 0:
            self.right_tabs.addTab(self._ai_assistant, "AI")
            ai_tab_index = self.right_tabs.count() - 1
        if select:
            self.right_tabs.setCurrentIndex(ai_tab_index)

    def _hide_ai_panel(self) -> None:
        ai_tab_index = self._find_ai_tab()
        if ai_tab_index >= 0:
            self.right_tabs.removeTab(ai_tab_index)
        self.right_tabs.setCurrentIndex(0)  # 切回 Workspace

    def _find_ai_tab(self) -> int:
        for i in range(self.right_tabs.count()):
            if self.right_tabs.tabText(i) == "AI":
                return i
        return -1

    def _on_file_opened(self, path: str) -> None:
        self._workspace_panel.set_current_file(path)

    def _on_dubbing_clicked(self, _text: str, file_path: str) -> None:
        """内容区点击「文字配音」→ 委托 Workspace 面板。"""
        if self._ai_assistant is None:
            self.actionAI_Asister.blockSignals(True)
            self.actionAI_Asister.setChecked(True)
            self.actionAI_Asister.blockSignals(False)
            self._show_ai_panel(select=False)
        proj_dir = self._current_project or os.path.dirname(file_path)
        self._workspace_panel.show_dubbing_workspace()
        self._workspace_panel.start_dubbing(file_path, proj_dir)

    def _on_generate_dubbing_clicked(self, script_path: str) -> None:
        """内容区点击「生成配音」→ 只生成当前配音脚本的 TTS。"""
        proj_dir = self._current_project or os.path.dirname(script_path)
        if proj_dir:
            self._workspace_panel.generate_single_dubbing(script_path, proj_dir)

    def _on_segment_regenerate(self, script_path: str, seg_id: int) -> None:
        """内容区单段 TTS 重生成请求。"""
        proj_dir = self._current_project or os.path.dirname(script_path)
        if proj_dir:
            self._workspace_panel.regenerate_segment(script_path, seg_id, proj_dir)

    def _on_tts_preload_toggle(self, active: bool) -> None:
        """TTS 模型预加载开关。"""
        tts = self._workspace_panel._dubbing.character_mgr._tts_client
        if active:
            self._workspace_panel.show_dubbing_workspace()
            tts.start_daemon()
            # 轮询等待 daemon 就绪后更新按钮
            self._poll_daemon_ready(tts)
        else:
            tts.stop_daemon()
            self.contentspace._preload_active = False
            self.contentspace._update_preload_button()

    def _poll_daemon_ready(self, tts) -> None:
        """轮询 daemon 状态，就绪后更新按钮。"""
        if tts.daemon_ready:
            self.contentspace.set_preload_ready()
        else:
            QTimer.singleShot(500, lambda: self._poll_daemon_ready(tts))

    def _on_ai_status(self, message: str, timeout: int) -> None:
        self.statusbar.showMessage(message, timeout)

    # =======================================================================
    #  公共 API
    # =======================================================================

    def log(self, text: str) -> None:
        self.log_panel.info(text)

    @property
    def ai_assistant(self) -> AIAssistant | None:
        return self._ai_assistant
