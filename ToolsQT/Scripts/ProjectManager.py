"""
ProjectManager — 项目管理：项目ID、最近项目、AI Session、临时项目、文件树面板、文件操作。
"""

import json
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileSystemModel,
    QInputDialog,
    QMenu,
    QMessageBox,
    QTreeView,
    QWidget,
)

from UI.Ui_FileSystem import Ui_FileSystem
from Scripts.Extention.JsonUtils import atomic_write_json


# ===========================================================================
#  项目路径工具
# ===========================================================================

def normalize_project_root(path: str) -> str:
    """确保路径指向项目根目录（而非 .ai_project 子目录）。"""
    path = os.path.normpath(path)
    if path.endswith(".ai_project"):
        path = os.path.dirname(path)
    return path


def ai_history_path(project_dir: str) -> str:
    """返回项目 AI 对话历史文件路径。"""
    return os.path.join(project_dir, ".ai_project", "SavedAISession.md")


# ===========================================================================
#  项目元信息 (.ai_project/project_info.json)
# ===========================================================================

def _generate_project_id() -> str:
    now = datetime.now()
    return now.strftime("%Y%m%d%H%M%S") + f"{now.microsecond // 1000:03d}"


def _info_path(project_dir: str) -> str:
    return os.path.join(project_dir, ".ai_project", "project_info.json")


def _load_info(project_dir: str) -> dict:
    path = _info_path(project_dir)
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def _save_info(project_dir: str, info: dict) -> None:
    os.makedirs(os.path.dirname(_info_path(project_dir)), exist_ok=True)
    atomic_write_json(_info_path(project_dir), info)


def resolve_project_id(project_dir: str) -> str:
    """读取或创建 project_info.json，返回项目ID。"""
    info = _load_info(project_dir)
    pid = info.get("project_id")
    if pid:
        return pid
    pid = _generate_project_id()
    info["project_id"] = pid
    _save_info(project_dir, info)
    return pid


# ===========================================================================
#  最近项目 (Saved/Projects/RecentProjects.json, 最多20条)
# ===========================================================================

class RecentProjects:
    """最近项目历史（LRU 淘汰，最多 _max 条）。"""

    def __init__(self, json_path: str, max_entries: int = 20) -> None:
        self._max = max_entries
        self._path = json_path
        self._entries: list[dict] = []
        self.load()

    # ------------------------------------------------------------------
    #  I/O
    # ------------------------------------------------------------------

    def load(self) -> None:
        if not os.path.isfile(self._path):
            return
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                self._entries = json.load(f)
        except (json.JSONDecodeError, OSError):
            self._entries = []

    def save(self) -> None:
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        atomic_write_json(self._path, self._entries)

    # ------------------------------------------------------------------
    #  操作
    # ------------------------------------------------------------------

    def touch(self, project_id: str, name: str, path: str) -> None:
        """记录/更新项目访问（已存在则更新 last_access 并置顶）。"""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        # 去重
        self._entries = [e for e in self._entries if e["id"] != project_id]
        self._entries.insert(0, {
            "id": project_id,
            "name": name,
            "path": os.path.normpath(path),
            "last_access": now,
        })
        # LRU 淘汰
        if len(self._entries) > self._max:
            self._entries = self._entries[: self._max]
        self.save()

    @property
    def entries(self) -> list[dict]:
        """最新在前的项目列表。"""
        return list(self._entries)


# ===========================================================================
#  临时项目（打开单个文件时）
# ===========================================================================

def create_temp_project(file_path: str, saved_root: str) -> str:
    """为单个文件创建（或复用）临时项目目录，返回目录路径。"""
    name = Path(file_path).stem
    temp_dir = os.path.join(saved_root, "TempProjects", name)

    # 已存在且指向同一文件 → 复用
    if _is_temp_for(temp_dir, file_path):
        return temp_dir

    # 同名但指向不同文件 → 加序号
    if os.path.isdir(temp_dir):
        i = 2
        while os.path.isdir(f"{temp_dir}_{i}"):
            if _is_temp_for(f"{temp_dir}_{i}", file_path):
                return f"{temp_dir}_{i}"
            i += 1
        temp_dir = f"{temp_dir}_{i}"

    os.makedirs(temp_dir, exist_ok=True)
    info = _load_info(temp_dir)
    info["source_file"] = file_path
    _save_info(temp_dir, info)
    return temp_dir


def resolve_source_file(project_dir: str) -> str | None:
    """如果 project_info.json 包含 source_file，返回其路径；否则 None。"""
    sf = _load_info(project_dir).get("source_file")
    if sf and os.path.isfile(sf):
        return sf
    return None


def _is_temp_for(temp_dir: str, file_path: str) -> bool:
    sf = _load_info(temp_dir).get("source_file")
    return sf == file_path


# ===========================================================================
#  项目 — AI Session 绑定 (Saved/Projects/ProjectAISessions.json)
# ===========================================================================

class ProjectSessionManager:
    """管理 项目ID ↔ Claude Session ID 映射。"""

    def __init__(self, json_path: str) -> None:
        self._path = json_path
        self._entries: list[dict] = []
        self.load()

    def load(self) -> None:
        if not os.path.isfile(self._path):
            return
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                self._entries = json.load(f)
        except (json.JSONDecodeError, OSError):
            self._entries = []

    def save(self) -> None:
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        atomic_write_json(self._path, self._entries)

    def get(self, project_id: str) -> str | None:
        for e in self._entries:
            if e["project_id"] == project_id:
                return e["session_id"]
        return None

    def register(self, project_id: str) -> str:
        sid = str(uuid.uuid4())
        self._entries.append({"project_id": project_id, "session_id": sid})
        self.save()
        return sid


# ===========================================================================
#  文件树面板
# ===========================================================================

class FileSystemPanel(QWidget, Ui_FileSystem):
    """左侧文件树面板：项目标签 + QTreeView + 右键菜单。

    信号：
        file_clicked(str)         — 文件点击
    回调（由 MainWindow 设置）：
        on_batch_dubbing(path)    — 批量配音（需要外部协调 Workspace + AI）
    """

    file_clicked = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self.hide()
        self._fs_model: QFileSystemModel | None = None

        self.fileTree.clicked.connect(self._on_click)
        self.fileTree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.fileTree.customContextMenuRequested.connect(self._on_context_menu)

        # 外部回调（由 MainWindow 设置）
        self.on_batch_dubbing: callable = lambda path: None      # Text 目录右键
        self.on_batch_tts: callable = lambda path: None          # DubbingScripts 目录右键
        self.on_clear_dir: callable = lambda path: None          # 清空目录

    def set_project(self, path: str) -> None:
        """切换到指定项目目录。"""
        name = os.path.basename(path)
        self.projectLabel.setText(name)
        self.projectLabel.setToolTip(path)
        self.show()

        if self._fs_model is None:
            self._fs_model = QFileSystemModel()
            self.fileTree.setModel(self._fs_model)
            # setModel 后隐藏 Size / Type / Date 列，只保留 Name
            for col in (1, 2, 3):
                self.fileTree.hideColumn(col)

        idx = self._fs_model.setRootPath(path)
        self.fileTree.setRootIndex(idx)
        self.fileTree.expand(idx)

    def _on_click(self, index) -> None:
        if self._fs_model is None:
            return
        path = self._fs_model.filePath(index)
        if os.path.isfile(path):
            self.file_clicked.emit(path)
        elif os.path.isdir(path):
            if self.fileTree.isExpanded(index):
                self.fileTree.collapse(index)
            else:
                self.fileTree.expand(index)

    def _on_context_menu(self, pos) -> None:
        index = self.fileTree.indexAt(pos)
        if not index.isValid():
            return
        if self._fs_model is None:
            return
        path = self._fs_model.filePath(index)
        menu = QMenu(self)

        if os.path.isfile(path):
            act_delete = menu.addAction("🗑 删除文件")
            act_rename = menu.addAction("✏ 重命名文件")
            act_delete.triggered.connect(lambda: self._on_delete_file(path))
            act_rename.triggered.connect(lambda: self._on_rename_file(path))
        elif os.path.isdir(path):
            dirname = os.path.basename(path)
            if dirname == "Text":
                act_batch = menu.addAction("🎙 批量生成配音脚本")
                act_batch.triggered.connect(lambda: self.on_batch_dubbing(path))
            elif dirname == "DubbingScripts":
                act_tts = menu.addAction("🎵 批量生成配音音频")
                act_tts.triggered.connect(lambda: self.on_batch_tts(path))
            # 所有目录通用的清空文件选项
            menu.addSeparator()
            act_clear = menu.addAction("🗑 清空文件")
            act_clear.triggered.connect(lambda: self.on_clear_dir(path))

        if not menu.isEmpty():
            menu.exec(self.fileTree.viewport().mapToGlobal(pos))

    # ------------------------------------------------------------------
    #  文件操作（内建 UI 交互）
    # ------------------------------------------------------------------

    def _on_delete_file(self, path: str) -> None:
        name = os.path.basename(path)
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除 \"{name}\" 吗？\n此操作不可撤销。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        if delete_file(path):
            self._log(f"已删除: {name}")
        else:
            self._log(f"删除失败: {name}")

    def _on_rename_file(self, path: str) -> None:
        old_name = os.path.basename(path)
        new_name, ok = QInputDialog.getText(
            self, "重命名文件", "请输入新文件名：", text=old_name)
        if not ok or not new_name.strip() or new_name == old_name:
            return
        result = rename_file(path, new_name.strip())
        if result:
            self._log(f"已重命名: {old_name} → {new_name}")
        else:
            QMessageBox.warning(self, "重命名失败", f"文件 \"{new_name}\" 已存在。")

    def _log(self, message: str) -> None:
        """通过父级 MainWindow.log() 间接记录日志。"""
        parent = self.parent()
        if parent and hasattr(parent, 'log'):
            parent.log(message)


# ===========================================================================
#  文件操作工具
# ===========================================================================

def delete_file(path: str) -> bool:
    """删除文件或目录。返回是否成功。"""
    try:
        if os.path.isdir(path):
            shutil.rmtree(path)
        else:
            os.remove(path)
        return True
    except OSError:
        return False


def rename_file(path: str, new_name: str) -> str | None:
    """重命名文件。返回新路径，失败返回 None。"""
    parent_dir = os.path.dirname(path)
    new_path = os.path.join(parent_dir, new_name)
    if os.path.exists(new_path):
        return None
    try:
        os.rename(path, new_path)
        return new_path
    except OSError:
        return None


def collect_text_files(folder_path: str) -> list[str]:
    """收集目录下可配音的文本文件列表。"""
    from Scripts.Extention.CodeUtils import is_code_file, is_media_file

    files: list[str] = []
    try:
        for entry in sorted(os.listdir(folder_path)):
            full = os.path.join(folder_path, entry)
            if not os.path.isfile(full):
                continue
            ext = os.path.splitext(entry)[1].lower()
            if is_code_file(ext) or is_media_file(ext):
                continue
            files.append(full)
    except OSError:
        pass
    return files


# ===========================================================================
#  通用文件工具
# ===========================================================================

def read_text_file(path: str) -> str:
    """读取文本文件内容，失败返回错误提示字符串。"""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return f"[无法读取文件: {path}]"


def write_text_file(path: str, content: str) -> bool:
    """写入文本内容到文件，成功返回 True。"""
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return True
    except OSError:
        return False
