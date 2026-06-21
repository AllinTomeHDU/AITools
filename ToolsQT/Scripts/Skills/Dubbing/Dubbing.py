"""
Dubbing — 配音总体控制器。

DubbingController 统一管理配音工作流全部环节：
  1. 文本分析（AI → Characters.json）
  2. 配音脚本生成（AI → DubbingScript.json）
  3. 角色卡片管理（CharacterCardManager）
  4. 配音脚本卡片管理（DubbingCardManager）
  5. TTS 配音生成（TTSClient）
  6. 缓存（TextDubbingRecords.json）
"""

import json
import os
import shutil
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal

from .CharacterCard import CharacterCardManager
from Scripts.Extention.JsonUtils import atomic_write_json, repair_file

# ---- 参考文件目录 -------------------------------------------------------
_REF_DIR = Path(__file__).parent / "Refrence"
_REF_CHARS_JSON = str(_REF_DIR / "refrence_characters.json")
_REF_CHARS_RULES = str(_REF_DIR / "rules_characters.txt")
_REF_DUB_JSON = str(_REF_DIR / "refrence_dubbing.json")
_REF_DUB_RULES = str(_REF_DIR / "rules_dubbing.txt")


# =========================================================================
#  DubbingController
# =========================================================================

class DubbingController(QObject):
    """配音总体控制器。

    信号：
        log_info / log_success / log_error    — 日志消息
        ai_selecting_changed(bool)            — AI 选音状态变化
        status_changed(str)                   — 状态标签文字
        busy_changed(bool)                    — 忙碌/空闲切换
        characters_loaded(int, str)           — 角色卡片就绪 (数量, json_path)
    """

    # ---- 信号 -----------------------------------------------------------
    log_info = Signal(str)
    log_success = Signal(str)
    log_error = Signal(str)
    ai_selecting_changed = Signal(bool)
    status_changed = Signal(str)
    busy_changed = Signal(bool)
    characters_loaded = Signal(int, str)
    filter_changed = Signal()
    tts_finished = Signal()
    dubbing_script_ready = Signal(str, str)  # (script_path, file_path)

    def __init__(self, character_layout, parent=None) -> None:
        super().__init__(parent)
        self._character_mgr = CharacterCardManager(character_layout, self)

        # 转发 CharacterCardManager 信号
        self._character_mgr.log_info.connect(self.log_info)
        self._character_mgr.log_success.connect(self.log_success)
        self._character_mgr.log_error.connect(self.log_error)
        self._character_mgr.ai_selecting_changed.connect(self.ai_selecting_changed)
        self._character_mgr.filter_changed.connect(self.filter_changed)
        self._character_mgr.tts_finished.connect(self.tts_finished)

        # 外部依赖（bind 注入）
        self._ai = None
        self._contentspace = None

        # ---- 配音工作流状态 ---------------------------------------------
        self._pending_json: str = ""
        self._analyzing_file_path: str = ""
        self._analyzing_project_dir: str = ""
        self._dubbing_phase: str = ""       # "" | "analyze" | "script"
        self._dubbing_queue: list = []       # [(file_path, project_dir), ...]
        self._project_dir: str = ""
        self._pending_correlation: str = ""  # AI 响应关联标记
        self._ai_bound: bool = False         # 防止重复连接 response_received

        # 阶段超时看门狗（5 分钟）
        self._phase_timeout = QTimer(self)
        self._phase_timeout.setSingleShot(True)
        self._phase_timeout.timeout.connect(self._on_phase_timeout)

    # ===================================================================
    #  绑定
    # ===================================================================

    def bind(self, ai, contentspace) -> None:
        self._ai = ai
        self._contentspace = contentspace
        self._character_mgr.bind(ai, contentspace)
        # 直接监听 AI 响应（处理配音工作流，只连接一次防止重复触发）
        if ai and not self._ai_bound:
            ai.response_received.connect(self._on_ai_response)
            self._ai_bound = True

    def set_project_dir(self, path: str) -> None:
        self._project_dir = path
        self._character_mgr.set_project_dir(path)

    # ===================================================================
    #  路径工具
    # ===================================================================

    @staticmethod
    def _dubbing_script_path(file_path: str, project_dir: str) -> str:
        base = os.path.splitext(os.path.basename(file_path))[0]
        return os.path.join(project_dir, "DubbingScripts", f"{base}-Dubbing.json")

    @staticmethod
    def _records_path(project_dir: str) -> str:
        return os.path.join(project_dir, ".ai_project", "TextDubbingRecords.json")

    @staticmethod
    def _characters_path(project_dir: str) -> str:
        return os.path.join(project_dir, ".ai_project", "Characters.json")

    @staticmethod
    def update_time_stamp() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 角色调色板
    _CHAR_PALETTE = [
        "#f5f9ff", "#f4faf4", "#fcf5fc", "#fef9f0",
        "#fef4f6", "#f0f9f8", "#fefcf0", "#f6faf4",
        "#f8f4fa", "#faf7f2", "#f3f6fc", "#f9faf5",
        "#fdf3f5", "#f5f7fa", "#fcf8f0", "#f2f7f5",
    ]

    def _stamp_update_time(self, script_path: str) -> None:
        """为配音脚本所有分段写入当前时间戳。"""
        if not os.path.isfile(script_path):
            return
        try:
            with open(script_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            now = DubbingController.update_time_stamp()
            for seg in data.get("script", []):
                seg["update_time"] = now
                # 初始化 custom_emotion（如 AI 未生成则从 emotion 拷贝）
                if not seg.get("custom_emotion"):
                    emo = seg.get("emotion")
                    if isinstance(emo, list) and len(emo) == 8:
                        seg["custom_emotion"] = list(emo)
            atomic_write_json(script_path, data)
        except Exception as e:
            self.log_error.emit(f"更新脚本时间戳失败: {e}")

    def _assign_character_colors(self, json_path: str) -> None:
        """为 Characters.json 中 color 为空的角色分配调色板颜色。"""
        if not os.path.isfile(json_path):
            return
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            palette = DubbingController._CHAR_PALETTE
            color_idx = 0
            chars = data.get("characters", [])
            used_colors = {c.get("color") for c in chars if c.get("color")}
            for c in chars:
                # 补上缺失的 enable 字段
                if "enable" not in c:
                    c["enable"] = True
                if c.get("color") and c["color"] != "transparent":
                    continue
                if c.get("name") == "旁白":
                    c["color"] = "#f0f0f0"  # 浅灰，与白色背景做区分
                    c["enable"] = True
                    continue
                # 找到下一个未使用的颜色
                while color_idx < len(palette) and palette[color_idx] in used_colors:
                    color_idx += 1
                if color_idx < len(palette):
                    c["color"] = palette[color_idx]
                    used_colors.add(palette[color_idx])
                    color_idx += 1
                else:
                    c["color"] = palette[color_idx % len(palette)]
            atomic_write_json(json_path, data)
        except Exception as e:
            self.log_error.emit(f"分配角色颜色失败: {e}")

    # ------------------------------------------------------------------
    #  增量合并：保护用户手动设置的字段不被 AI 全量重写覆盖
    # ------------------------------------------------------------------

    @staticmethod
    def _merge_user_fields(new_path: str, old_path: str) -> None:
        """从旧 Characters.json 合并用户字段到 AI 新生成的文件。

        保护字段：reference_audio, color, emotion_audio, enable。
        按角色 name 匹配（AI 可能重新编 id），找不到同名角色则按 id 匹配。
        """
        if not os.path.isfile(old_path):
            return
        try:
            with open(old_path, "r", encoding="utf-8") as f:
                old_data = json.load(f)
            with open(new_path, "r", encoding="utf-8") as f:
                new_data = json.load(f)
        except Exception:
            return

        old_chars = {c.get("name", ""): c for c in old_data.get("characters", [])}
        old_by_id = {c.get("id"): c for c in old_data.get("characters", [])}
        preserved_fields = ("reference_audio", "color", "emotion_audio", "enable")
        merged = 0

        for c in new_data.get("characters", []):
            old = old_chars.get(c.get("name", "")) or old_by_id.get(c.get("id"))
            if old is None:
                continue
            for key in preserved_fields:
                old_val = old.get(key)
                if old_val and not c.get(key):
                    c[key] = old_val
                    merged += 1
                elif key == "enable" and not old_val:
                    c[key] = False  # 保留用户禁用状态

        if merged:
            atomic_write_json(new_path, new_data)

        # 清理备份
        try:
            os.remove(old_path)
        except OSError:
            pass

    # ===================================================================
    #  缓存管理
    # ===================================================================

    def _try_load_cached_analysis(self, file_path: str, project_dir: str,
                                   json_path: str, records_path: str) -> bool:
        """Characters.json 有角色 + TextDubbingRecords.json 有当前文件记录 → 跳过分析。

        不做 mtime 比较——Claude 改错别字会更新文件时间，但不影响角色分析结果。
        """
        if not os.path.isfile(json_path):
            return False
        if not os.path.isfile(records_path):
            return False
        try:
            with open(records_path, "r", encoding="utf-8") as f:
                records = json.load(f)
        except Exception as e:
            self.log_error.emit(f"读取分析记录失败: {e}")
            return False

        rel = os.path.relpath(file_path, project_dir).replace("\\", "/")
        if rel not in records:
            return False

        try:
            count = self._character_mgr.load_characters(json_path)
        except Exception as e:
            self.log_error.emit(f"加载角色卡片失败: {e}")
            return False
        if count == 0:
            return False

        self._pending_json = ""
        self.characters_loaded.emit(count, json_path)
        self.log_success.emit(
            f"{os.path.basename(file_path)} 已完成角色分析，直接加载（{count} 个角色）")
        return True

    def _check_dubbing_script_cached(self, file_path: str, project_dir: str) -> str | None:
        """配音脚本文件在磁盘上存在 → 跳过生成。不做 mtime 检查。"""
        script_path = self._dubbing_script_path(file_path, project_dir)
        if not os.path.isfile(script_path):
            return None
        return script_path

    def _save_analysis_record(self, file_path: str, project_dir: str,
                               records_path: str, dubbing_script: str = "") -> None:
        records: dict = {}
        if os.path.isfile(records_path):
            try:
                with open(records_path, "r", encoding="utf-8") as f:
                    records = json.load(f)
            except Exception as e:
                self.log_error.emit(f"读取分析记录失败: {e}")
        rel = os.path.relpath(file_path, project_dir).replace("\\", "/")
        entry: dict = {"analyzed_at": datetime.now().strftime("%Y%m%d-%H%M%S")}
        if dubbing_script:
            entry["dubbing_script"] = dubbing_script
        elif rel in records and "dubbing_script" in records[rel]:
            entry["dubbing_script"] = records[rel]["dubbing_script"]
        records[rel] = entry
        os.makedirs(os.path.dirname(records_path), exist_ok=True)
        try:
            atomic_write_json(records_path, records)
        except OSError as e:
            self.log_error.emit(f"保存分析记录失败: {e}")

    # ===================================================================
    #  文字配音入口
    # ===================================================================

    def start_dubbing(self, file_path: str, project_dir: str) -> None:
        if not self._ai or self._dubbing_phase or self._ai._is_busy:
            return

        self._analyzing_file_path = file_path
        self._analyzing_project_dir = project_dir
        json_path = self._characters_path(project_dir)
        records_path = self._records_path(project_dir)

        # 缓存命中 → 直接加载
        if os.path.isfile(json_path):
            if self._try_load_cached_analysis(file_path, project_dir, json_path, records_path):
                script_path = self._check_dubbing_script_cached(file_path, project_dir)
                if script_path:
                    self._on_dubbing_complete(script_path, file_path, project_dir, cached=True)
                else:
                    self._dubbing_phase = "script"
                    self._pending_json = json_path
                    self.busy_changed.emit(True)
                    self.status_changed.emit(f"角色音色设置 — {os.path.basename(file_path)} 配音脚本生成中.")
                    self._phase_timeout.start(300_000)
                    self._request_dubbing_script(file_path, project_dir, json_path)
                return

        # 备份旧的 Characters.json，供 AI 重写后增量合并用户字段
        if os.path.isfile(json_path):
            try:
                shutil.copy2(json_path, json_path + ".old")
            except OSError:
                pass

        self._dubbing_phase = "analyze"
        self._pending_json = json_path
        self.busy_changed.emit(True)
        self.status_changed.emit(f"{os.path.basename(file_path)} — 文本分析中.")
        self._phase_timeout.start(300_000)

        # 预加载已有卡片
        if os.path.isfile(json_path):
            try:
                count = self._character_mgr.load_characters(json_path)
                if count > 0:
                    self.characters_loaded.emit(count, json_path)
            except Exception as e:
                self.log_error.emit(f"预加载角色卡片失败: {e}")

        correlation = f"dubbing_analyze_{datetime.now().strftime('%H%M%S%f')}"
        self._pending_correlation = correlation
        safe_file = file_path.replace("\\", "/")
        safe_json = json_path.replace("\\", "/")
        safe_chars_json = _REF_CHARS_JSON.replace("\\", "/")
        safe_chars_rules = _REF_CHARS_RULES.replace("\\", "/")
        prompt = (
            f"请在回答开头包含此标记：{correlation}，"
            f"然后修正文本文件 `{safe_file}` 的错别字，删除多余字符、乱码字符，"
            f"读取并分析此文本，识别其中所有角色。"
            f"JSON 格式参考：请读取 `{safe_chars_json}`"
            f"任务要求：请读取 `{safe_chars_rules}`"
            f"根据要求，在 `{safe_json}` 生成 Characters.json。"
        )
        self._ai._append_user(f"生成角色配音文件{safe_json}", "[📝文本分析]")
        self._ai._set_busy(True)
        self._ai._send_message(prompt)

    # ===================================================================
    #  批量配音队列
    # ===================================================================

    def enqueue_dubbing(self, file_path: str, project_dir: str) -> None:
        self._dubbing_queue.append((file_path, project_dir))

    def process_dubbing_queue(self) -> None:
        if self._dubbing_phase or (self._ai and self._ai._is_busy):
            return
        if not self._dubbing_queue:
            return
        file_path, project_dir = self._dubbing_queue.pop(0)
        self.start_dubbing(file_path, project_dir)

    def _on_dubbing_task_done(self) -> None:
        self.process_dubbing_queue()

    # ===================================================================
    #  配音脚本生成
    # ===================================================================

    def _request_dubbing_script(self, file_path: str, project_dir: str,
                                 characters_path: str) -> None:
        script_path = self._dubbing_script_path(file_path, project_dir)
        os.makedirs(os.path.dirname(script_path), exist_ok=True)
        correlation = f"dubbing_script_{datetime.now().strftime('%H%M%S%f')}"
        self._pending_correlation = correlation
        safe_file = file_path.replace("\\", "/")
        safe_chars = characters_path.replace("\\", "/")
        safe_script = script_path.replace("\\", "/")

        safe_dub_json = _REF_DUB_JSON.replace("\\", "/")
        safe_dub_rules = _REF_DUB_RULES.replace("\\", "/")
        prompt = (
            f"请在回答开头包含此标记：{correlation}，"
            f"然后根据角色配置文件 `{safe_chars}` 和原文 `{safe_file}`，"
            f"在 `{safe_script}` 生成配音脚本 JSON 文件。"
            f"JSON 格式参考：请读取 `{safe_dub_json}`"
            f"任务要求（格式规范、情绪向量规范、静音填充规则）："
            f"请读取 `{safe_dub_rules}`"
        )
        self._ai._append_user(f"生成配音脚本文件{safe_file}-Dubbing.json", "[🎙配音脚本]")
        self._ai._set_busy(True)
        self._ai._send_message(prompt)

    # ===================================================================
    #  AI 响应（配音工作流）
    # ===================================================================

    def _on_ai_response(self, response: str) -> None:
        # AI 选配音响应 → 委托给 CharacterCardManager
        if self._character_mgr.handle_ai_response(response):
            return
        if not self._dubbing_phase:
            return
        # 关联标记检查：防止非工作流响应被误处理
        expected = self._pending_correlation
        if expected and expected not in response:
            self.log_info.emit("收到非工作流响应，已忽略（等待配音工作流完成）")
            return
        if self._dubbing_phase == "analyze":
            self._handle_analysis_done()
        elif self._dubbing_phase == "script":
            self._handle_script_done()

    def _handle_analysis_done(self) -> None:
        self._phase_timeout.stop()
        path = self._pending_json
        self._pending_json = ""
        self._pending_correlation = ""

        project_dir = os.path.dirname(os.path.dirname(path))
        proj_name = os.path.basename(project_dir)

        if not os.path.isfile(path):
            self.status_changed.emit("")
            self._dubbing_phase = ""
            self.busy_changed.emit(False)
            self.log_error.emit(f"{proj_name} 文本分析失败：未生成 Characters.json")
            self._on_dubbing_task_done()
            return

        repair_file(path)

        # 从旧 Characters.json 增量合并用户数据（reference_audio、color、emotion_audio）
        # 避免 AI 全量重写覆盖用户手动设置的字段
        old_path = os.path.join(project_dir, ".ai_project", "Characters.json.old")
        self._merge_user_fields(path, old_path)

        # 为角色分配颜色（仅对新增的空白角色）
        self._assign_character_colors(path)

        try:
            count = self._character_mgr.load_characters(path)
            if count == 0:
                raise ValueError("角色列表为空")
            self.characters_loaded.emit(count, path)
            if self._analyzing_file_path:
                records_path = self._records_path(project_dir)
                self._save_analysis_record(self._analyzing_file_path, project_dir, records_path)
            self.log_success.emit(f"{proj_name} 文本分析成功：一共 {count} 个角色")
        except Exception as e:
            self.status_changed.emit("")
            self._dubbing_phase = ""
            self.busy_changed.emit(False)
            self.log_error.emit(f"{proj_name} 文本分析失败：{e}")
            self._on_dubbing_task_done()
            return

        # 进入第二阶段（保持 busy 状态不闪烁）
        self._dubbing_phase = "script"
        self._phase_timeout.start(300_000)
        self.status_changed.emit(f"角色音色设置 — {os.path.basename(self._analyzing_file_path)} 配音脚本生成中.")
        self._request_dubbing_script(self._analyzing_file_path, project_dir, path)

    def _handle_script_done(self) -> None:
        self._phase_timeout.stop()
        self._dubbing_phase = ""
        file_path = self._analyzing_file_path
        project_dir = self._analyzing_project_dir
        self._analyzing_file_path = ""
        self._analyzing_project_dir = ""
        self._pending_json = ""
        self._pending_correlation = ""
        self.busy_changed.emit(False)

        if not file_path or not project_dir:
            self._on_dubbing_task_done()
            return

        script_path = self._dubbing_script_path(file_path, project_dir)
        proj_name = os.path.basename(project_dir)
        script_name = os.path.basename(script_path)

        if not os.path.isfile(script_path):
            self.log_error.emit(f"{proj_name} 配音脚本生成失败：未生成 {script_name}")
            self._on_dubbing_task_done()
            return

        # 统一完成处理：安全检查 → 文件写入 → 日志 → 界面更新 → 后续任务
        self._on_dubbing_complete(script_path, file_path, project_dir)

    def _on_dubbing_complete(self, script_path: str, file_path: str,
                              project_dir: str, cached: bool = False) -> None:
        """配音脚本生成完成后的统一事件处理。

        执行顺序：
          1. JSON 修复
          2. 安全检查（情绪校验 + 非连续旁白拆分）
          3. 写入时间戳（仅新生成时）
          4. 日志打印
          5. 界面刷新（DubbingView 自动加载新脚本）
          6. 后续任务（队列处理）
        """
        proj_name = os.path.basename(project_dir)
        script_name = os.path.basename(script_path)

        if not cached:
            # 1. JSON 修复
            repair_file(script_path)

            # 2. 安全检查
            from Scripts.Extention.SafetyCheck import validate_dubbing_script
            result = validate_dubbing_script(script_path)
            if result["fixed"] > 0:
                self.log_info.emit(
                    f"安全检查已修复 {result['fixed']} 处"
                    f"（旁白: {result['narrator_fixed']}，角色: {result['calm_fixed']}，"
                    f"归一化: {result['norm_fixed']}）")

            from Scripts.Extention.SafetyCheck import split_nonconsecutive_narration
            split_result = split_nonconsecutive_narration(script_path, file_path)
            if split_result["split"] > 0:
                for detail in split_result.get("details", []):
                    self.log_info.emit(f"  {detail}")
                self.log_info.emit(
                    f"自动拆分非连续旁白：{split_result['split']} 处")

            # 3. 写入时间戳
            self._stamp_update_time(script_path)

            # 4. 保存记录
            records_path = self._records_path(project_dir)
            self._save_analysis_record(file_path, project_dir, records_path,
                                        dubbing_script=script_name)

        # 5. 日志
        try:
            with open(script_path, "r", encoding="utf-8") as f:
                script = json.load(f)
            segments = script.get("script", [])
            if not segments:
                raise ValueError("脚本为空")
            self.status_changed.emit("角色音色设置")
            if cached:
                self.log_success.emit(f"配音脚本已就绪：{script_name}（{len(segments)} 段）")
            else:
                self.log_success.emit(
                    f"{proj_name} 配音脚本生成成功：{script_name}（{len(segments)} 段）")
        except Exception as e:
            self.log_error.emit(f"{proj_name} 配音脚本生成失败：{e}")
            self._on_dubbing_task_done()
            return

        # 6. 界面刷新：通知 Contentspace 切换到 DubbingView
        self.dubbing_script_ready.emit(script_path, file_path)

        # 7. 后续任务
        self._on_dubbing_task_done()

    # ===================================================================
    #  委托方法
    # ===================================================================

    @property
    def character_mgr(self) -> CharacterCardManager:
        return self._character_mgr

    def load_characters(self, json_path: str) -> int:
        return self._character_mgr.load_characters(json_path)

    def handle_ai_response(self, response: str) -> bool:
        return self._character_mgr.handle_ai_response(response)

    def is_ai_selecting(self) -> bool:
        return self._character_mgr.is_ai_selecting()

    def generate_single_dubbing(self, script_path: str, project_dir: str) -> None:
        """为单个配音脚本生成 TTS 音频。"""
        self._character_mgr.generate_single_dubbing(script_path, project_dir)

    def regenerate_segment(self, script_path: str, seg_id: int, project_dir: str) -> None:
        """为单个配音分段重新生成 TTS 音频。"""
        self._character_mgr.regenerate_segment(script_path, seg_id, project_dir)

    def generate_dubbing(self, project_dir: str = "") -> None:
        self._character_mgr.generate_dubbing(project_dir)

    # ===================================================================
    #  阶段超时处理
    # ===================================================================

    def _on_phase_timeout(self) -> None:
        """AI 响应超时 → 重置配音工作流状态。"""
        phase = self._dubbing_phase
        self._dubbing_phase = ""
        self._pending_json = ""
        self._pending_correlation = ""
        self._analyzing_file_path = ""
        self._analyzing_project_dir = ""
        self.busy_changed.emit(False)
        self.status_changed.emit("")
        self.log_error.emit(
            f"配音工作流超时（阶段: {phase}）— AI 响应时间过长，已重置状态。")
        self._on_dubbing_task_done()
