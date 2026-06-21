"""
TTSClient — 从 ToolsQT 调用 index-tts-2 生成配音。

通过子进程 + JSON 文件桥接两个 Python 环境：
  ToolsQT (Python 3.12) → conda run → index-tts-2 (Python 3.10)
"""

import json
import os
import re
import shutil
import subprocess
import threading
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from .DubbingCard import get_emotion
from Scripts.Extention.JsonUtils import atomic_write_json

# ---- 路径常量 ----------------------------------------------------------
_PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
_TTS_ROOT = _PROJECT_ROOT.parent / "index-tts-2"
_TTS_BRIDGE = str(_TTS_ROOT / "tts_bridge.py")
_TTS_MODEL_DIR = str(_TTS_ROOT / "checkpoints")
_CONDA_ENV = "index-tts-2"


def _find_python() -> str:
    """找到 conda 环境中可直接调用的 python.exe。"""
    conda = _find_conda()
    if conda and conda != "conda":
        # conda.exe 在 {base}/Scripts/conda.exe → envs/{name}/python.exe
        base = os.path.dirname(os.path.dirname(conda))
        py = os.path.join(base, "envs", _CONDA_ENV, "python.exe")
        if os.path.isfile(py):
            return py
    # fallback: 用 conda run
    return ""


def _find_conda() -> str:
    """多策略查找 conda 可执行文件路径。"""
    # 1) 环境变量
    env = os.environ.get("CONDA_EXE", "")
    if env and os.path.isfile(env):
        return env

    # 2) 常见安装目录
    home = os.path.expanduser("~")
    for base in [home,
                 os.path.join(home, "AppData", "Local"),
                 os.path.join(home, "AppData", "Roaming"),
                 r"C:\ProgramData"]:
        for name in ["miniconda3", "anaconda3", "Miniconda3", "Anaconda3"]:
            exe = os.path.join(base, name, "Scripts", "conda.exe")
            if os.path.isfile(exe):
                return exe

    # 3) where 命令
    try:
        result = subprocess.run(["where", "conda"], capture_output=True,
                                text=True, timeout=5)
        if result.returncode == 0:
            lines = result.stdout.strip().split("\n")
            for line in lines:
                exe = line.strip()
                if os.path.isfile(exe):
                    return exe
    except Exception:
        pass

    # 4) shutil.which (从 PATH 查找)
    found = shutil.which("conda")
    if found:
        return found

    return "conda"


class TTSClient(QObject):
    """管理 TTS 配音生成任务。"""

    # 信号：进度 / 完成
    progress = Signal(str)           # 实时进度消息
    audio_generated = Signal(str, object, str)  # (script_path, seg_id, audio_path) — 逐段发射
    finished = Signal(bool, str)     # (success, summary)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._cancelled = False
        self._current_proc: subprocess.Popen | None = None

        # ---- Daemon 模式 -------------------------------------------------
        self._daemon_proc: subprocess.Popen | None = None
        self._daemon_ready: bool = False
        self._daemon_lock = threading.Lock()
        self._daemon_ctx: dict = {}          # 当前 daemon 任务上下文（script_path, task_segments, audio_dir）
        self._daemon_stop_event = threading.Event()

    # ------------------------------------------------------------------
    #  公开 API
    # ------------------------------------------------------------------

    def generate_one(self, script_path: str, project_dir: str,
                     char_audio: dict[str, str],
                     char_emo_audio: dict[str, str],
                     disabled_chars: set[str]) -> None:
        """为单个配音脚本生成 TTS 音频。"""
        if not os.path.isfile(script_path):
            self.finished.emit(False, f"脚本文件不存在: {script_path}")
            return
        self._cancelled = False
        scripts_dir = os.path.dirname(script_path)
        sf = os.path.basename(script_path)
        self.progress.emit(f"生成配音: {sf}")
        threading.Thread(
            target=self._run_all,
            args=(project_dir, scripts_dir, [sf],
                  char_audio, char_emo_audio, disabled_chars),
            daemon=True,
        ).start()

    def generate_all(self, project_dir: str,
                     char_audio: dict[str, str] | None = None,
                     char_emo_audio: dict[str, str] | None = None,
                     disabled_chars: set[str] | None = None) -> None:
        """遍历 DubbingScripts/ 下所有配音脚本，逐个生成配音。

        char_audio / char_emo_audio / disabled_chars 应由调用方从
        CharacterCardManager 的内存缓存传入，避免 TTSClient 重复读磁盘。
        """
        scripts_dir = os.path.join(project_dir, "DubbingScripts")
        if not os.path.isdir(scripts_dir):
            self.finished.emit(False, "DubbingScripts 目录不存在")
            return

        script_files = sorted(
            [f for f in os.listdir(scripts_dir) if f.endswith("-Dubbing.json")]
        )
        if not script_files:
            self.finished.emit(False, "DubbingScripts 目录中没有配音脚本")
            return

        self._cancelled = False
        self.progress.emit(f"发现 {len(script_files)} 个配音脚本，开始生成…")

        # 在线程中执行（避免阻塞 UI）
        threading.Thread(
            target=self._run_all,
            args=(project_dir, scripts_dir, script_files,
                  char_audio or {}, char_emo_audio or {}, disabled_chars or set()),
            daemon=True,
        ).start()

    def cancel(self) -> None:
        self._cancelled = True
        if self._current_proc is not None:
            try:
                self._current_proc.kill()
            except Exception:
                pass

    # ------------------------------------------------------------------
    #  Daemon 管理（模型预加载 / 常驻）
    # ------------------------------------------------------------------

    def start_daemon(self) -> None:
        """启动 TTS Daemon 子进程，模型常驻内存。"""
        if self._daemon_proc is not None:
            self.progress.emit("TTS 模型已在预加载状态")
            return

        self._daemon_stop_event.clear()
        conda = _find_conda()
        python_exe = _find_python()
        if python_exe:
            cmd = [python_exe, _TTS_BRIDGE, "--daemon", "--task_file", _TTS_MODEL_DIR]
        else:
            cmd = [conda, "run", "-n", _CONDA_ENV, "python", _TTS_BRIDGE,
                   "--daemon", "--task_file", _TTS_MODEL_DIR]

        env = os.environ.copy()
        env["TRANSFORMERS_OFFLINE"] = "1"
        env["HF_HUB_OFFLINE"] = "1"
        env["HF_ENDPOINT"] = "https://huggingface.co"
        custom_mirror = os.environ.get("HF_MIRROR", "")
        if custom_mirror:
            env["HF_ENDPOINT"] = custom_mirror

        try:
            self.progress.emit("⏳ 正在预加载 TTS 模型…")
            self._daemon_proc = subprocess.Popen(
                cmd,
                cwd=str(_TTS_ROOT),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                env=env,
            )
        except FileNotFoundError:
            self.progress.emit("❌ 找不到 conda，请确认 conda 已安装并在 PATH 中")
            return

        # 启动后台线程读取 daemon stdout
        threading.Thread(target=self._daemon_reader, daemon=True).start()

    def stop_daemon(self) -> None:
        """关闭 TTS Daemon。"""
        if self._daemon_proc is None:
            return
        self._daemon_ready = False
        self._daemon_stop_event.set()
        try:
            self._daemon_proc.stdin.write("EXIT\n")
            self._daemon_proc.stdin.flush()
            self._daemon_proc.wait(timeout=5)
        except Exception:
            try:
                self._daemon_proc.kill()
            except Exception:
                pass
        self._daemon_proc = None
        self.progress.emit("TTS 模型已卸载")

    @property
    def daemon_ready(self) -> bool:
        return self._daemon_ready

    def _daemon_reader(self) -> None:
        """后台线程：持续读取 daemon stdout，解析进度并发射信号。"""
        proc = self._daemon_proc
        if proc is None:
            return

        for line in proc.stdout:
            if self._daemon_stop_event.is_set():
                break
            line = line.strip()
            if not line:
                continue

            # 检测 READY 信号
            if line == "[bridge] READY":
                with self._daemon_lock:
                    self._daemon_ready = True
                self.progress.emit("✅ TTS 模型预加载完成")
                continue

            # 检测 DONE 信号
            if line == "[bridge] DONE":
                with self._daemon_lock:
                    self._daemon_ready = True
                    ctx = self._daemon_ctx.copy()
                    self._daemon_ctx = {}
                script_path = ctx.get("script_path", "")
                # 任务完成，检查合并
                if script_path:
                    from Scripts.Extention.SafetyCheck import validate_audio_completeness
                    complete, missing = validate_audio_completeness(script_path)
                    if not complete:
                        self.progress.emit(
                            f"  ⚠ 音频不完整（{len(missing)} 段缺失），跳过合并")
                    else:
                        try:
                            from Scripts.Extention.AudioUtils import merge_dubbing_segments
                            base = os.path.splitext(script_path)[0]
                            text_name = os.path.basename(base).replace("-Dubbing", "")
                            audio_dir = os.path.join(os.path.dirname(os.path.dirname(script_path)),
                                                     "audio", text_name)
                            merged_path = os.path.join(audio_dir, f"{text_name}-audio.wav")
                            if merge_dubbing_segments(script_path, merged_path,
                                                      skip_completeness_check=True):
                                self.progress.emit(f"  🔗 合并完成: {merged_path}")
                                _write_merged_audio(script_path, merged_path)
                        except Exception as e:
                            self.progress.emit(f"  ⚠ 合并失败: {e}")
                self.finished.emit(True, "配音生成完成")
                continue

            # 解析进度
            match = re.search(r"\[(\d+)/(\d+)\].*完成", line)
            if match:
                done = int(match.group(1))
                total = int(match.group(2))
                with self._daemon_lock:
                    ctx = self._daemon_ctx
                    task_segments = ctx.get("task_segments", [])
                    script_path = ctx.get("script_path", "")
                    audio_dir = ctx.get("audio_dir", "")
                seg_idx = done - 1
                if seg_idx < len(task_segments):
                    seg = task_segments[seg_idx]
                    seg_id = seg["id"]
                    out_path = seg["output"]
                else:
                    seg_id = done
                    out_path = os.path.join(audio_dir, f"seg_{done:04d}.wav") if audio_dir else ""
                self.progress.emit(f"  🎵 [{done}/{total}] {out_path}")
                if script_path and out_path:
                    self.audio_generated.emit(script_path, seg_id, out_path)
                continue

            # 其他 bridge 输出 → 日志
            if "[bridge]" in line:
                msg = line.split("[bridge]", 1)[-1].strip()
                if msg and "READY" not in msg:
                    self.progress.emit(f"  {msg}")

        # daemon 进程结束
        with self._daemon_lock:
            self._daemon_ready = False
        self._daemon_proc = None

    def _send_to_daemon(self, task_path: str, script_path: str,
                        task_segments: list, audio_dir: str) -> None:
        """向 daemon 发送任务文件路径。"""
        if self._daemon_proc is None or self._daemon_proc.stdin is None:
            return
        with self._daemon_lock:
            self._daemon_ready = False
            self._daemon_ctx = {
                "script_path": script_path,
                "task_segments": task_segments,
                "audio_dir": audio_dir,
            }
        self._daemon_proc.stdin.write(task_path + "\n")
        self._daemon_proc.stdin.flush()

    def regenerate_segment(self, script_path: str, seg_id, project_dir: str,
                           char_audio: dict[str, str],
                           char_emo_audio: dict[str, str],
                           disabled_chars: set[str]) -> None:
        """为单个分段重新生成 TTS 音频。

        读取 DubbingScript.json 找到指定段，构建仅含该段的任务 JSON，
        通过 daemon（若就绪）或新建子进程执行。
        """
        if not os.path.isfile(script_path):
            self.finished.emit(False, f"脚本文件不存在: {script_path}")
            return

        try:
            with open(script_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            self.finished.emit(False, f"读取脚本失败: {e}")
            return

        seg = None
        for s in data.get("script", []):
            if s.get("id") == seg_id:
                seg = s
                break
        if seg is None:
            self.finished.emit(False, f"未找到分段 #{seg_id}")
            return

        character = seg.get("character", "旁白")
        if character in disabled_chars or seg.get("enable") is False:
            self.finished.emit(False, f"角色「{character}」已禁用，跳过")
            return

        text = seg.get("text", "")
        if isinstance(text, list):
            text = "，".join(text)

        base = os.path.splitext(os.path.basename(script_path))[0]
        text_name = base.replace("-Dubbing", "")
        audio_dir = os.path.join(project_dir, "audio", text_name)
        os.makedirs(audio_dir, exist_ok=True)
        output = os.path.join(audio_dir, f"seg_{seg_id:04d}.wav")

        task_segments = [{
            "id": seg_id,
            "text": text,
            "reference_audio": char_audio.get(character, ""),
            "emotion": get_emotion(seg),
            "emotion_audio": seg.get("emotion_audio", "") or char_emo_audio.get(character, ""),
            "output": output,
        }]

        task = {
            "model_dir": _TTS_MODEL_DIR,
            "segments": task_segments,
            "outputs_dir": audio_dir,
        }

        task_dir = os.path.join(project_dir, ".ai_project", "tts_tasks")
        os.makedirs(task_dir, exist_ok=True)
        task_path = os.path.join(task_dir, "tts_regenerate.json")
        atomic_write_json(task_path, task)

        self._cancelled = False
        self.progress.emit(f"🔄 重新生成分段 #{seg_id}: {os.path.basename(script_path)}")

        # 优先走 daemon
        if self._daemon_proc is not None and self._daemon_ready:
            self._send_to_daemon(task_path, script_path, task_segments, audio_dir)
        else:
            threading.Thread(
                target=self._run_single_task,
                args=(task_path, script_path, task_segments, audio_dir),
                daemon=True,
            ).start()

    def _run_single_task(self, task_path: str, script_path: str,
                         task_segments: list, audio_dir: str) -> None:
        """执行单个 TTS 任务（非 daemon 模式）。"""
        conda = _find_conda()
        python_exe = _find_python()
        if python_exe:
            cmd = [python_exe, _TTS_BRIDGE, "--task_file", task_path]
        else:
            cmd = [conda, "run", "-n", _CONDA_ENV, "python", _TTS_BRIDGE,
                   "--task_file", task_path]

        env = os.environ.copy()
        env["TRANSFORMERS_OFFLINE"] = "1"
        env["HF_HUB_OFFLINE"] = "1"
        env["HF_ENDPOINT"] = "https://huggingface.co"
        custom_mirror = os.environ.get("HF_MIRROR", "")
        if custom_mirror:
            env["HF_ENDPOINT"] = custom_mirror

        try:
            proc = subprocess.Popen(
                cmd, cwd=str(_TTS_ROOT),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                env=env,
            )
            self._current_proc = proc
        except FileNotFoundError:
            self.progress.emit("❌ 找不到 conda")
            self.finished.emit(False, "conda 未找到")
            return

        for line in proc.stdout:
            if self._cancelled:
                proc.terminate()
                break
            line = line.strip()
            if not line:
                continue

            match = re.search(r"\[(\d+)/(\d+)\].*完成", line)
            if match:
                done = int(match.group(1))
                total = int(match.group(2))
                seg_idx = done - 1
                if seg_idx < len(task_segments):
                    seg = task_segments[seg_idx]
                    seg_id = seg["id"]
                    out_path = seg["output"]
                else:
                    seg_id = done
                    out_path = os.path.join(audio_dir, f"seg_{done:04d}.wav")
                self.progress.emit(f"  🎵 [{done}/{total}] {out_path}")
                self.audio_generated.emit(script_path, seg_id, out_path)
            elif "[bridge]" in line:
                msg = line.split("[bridge]", 1)[-1].strip()
                if msg:
                    self.progress.emit(f"  {msg}")

        proc.wait()
        self._current_proc = None

        ok = proc.returncode == 0
        if ok:
            self.finished.emit(True, f"分段 #{task_segments[0].get('id', '?')} 重生成完成")
        else:
            self.finished.emit(False, f"分段生成失败（code={proc.returncode}）")

    def _run_all(self, project_dir: str, scripts_dir: str,
                  script_files: list[str],
                  char_audio: dict[str, str],
                  char_emo_audio: dict[str, str],
                  disabled_chars: set[str]) -> None:
        conda = _find_conda()
        self.progress.emit( f"conda 路径: {conda}")

        total_scripts = len(script_files)

        for si, sf in enumerate(script_files):
            if self._cancelled:
                self.progress.emit( "⚠ 用户取消")
                break

            script_path = os.path.join(scripts_dir, sf)
            text_name = sf[:-len("-Dubbing.json")]  # 去掉后缀得到文本名

            self.progress.emit( f"[{si+1}/{total_scripts}] 加载: {sf}")

            # 读取脚本
            try:
                with open(script_path, "r", encoding="utf-8") as f:
                    script = json.load(f)
            except Exception as e:
                self.progress.emit( f"  ❌ 解析失败: {e}")
                continue

            segments = script.get("script", [])
            if not segments:
                self.progress.emit( f"  ⚠ 脚本为空，跳过")
                continue

            # 输出目录
            audio_dir = os.path.join(project_dir, "audio", text_name)
            os.makedirs(audio_dir, exist_ok=True)

            # 构建任务（跳过已完成 + 禁用角色的段落）
            task_segments = []
            skipped = 0
            skipped_disabled = 0
            for seg in segments:
                character = seg.get("character", "旁白")
                # 跳过被禁用角色 / 禁用分段的段落
                if character in disabled_chars:
                    skipped_disabled += 1
                    continue
                if seg.get("enable") is False:
                    skipped_disabled += 1
                    continue
                seg_id = seg.get("id", 0)
                output = os.path.join(audio_dir, f"seg_{seg_id:04d}.wav")
                if self._is_audio_fresh(seg):
                    skipped += 1
                    continue
                text = seg.get("text", "")
                if isinstance(text, list):
                    text = "，".join(text)
                task_segments.append({
                    "id": seg_id,
                    "text": text,
                    "reference_audio": char_audio.get(character, ""),
                    "emotion": get_emotion(seg),
                    "emotion_audio": seg.get("emotion_audio", "") or char_emo_audio.get(character, ""),
                    "output": output,
                })
            if skipped_disabled:
                self.progress.emit( f"  ⏭ 跳过 {skipped_disabled} 段（角色已禁用）")
            if skipped:
                self.progress.emit( f"  ⏭ 跳过 {skipped} 段（音频已是最新）")

            if not task_segments:
                self.progress.emit( f"  ✅ {text_name}: 全部段落音频已是最新，无需生成")
                continue

            task = {
                "model_dir": _TTS_MODEL_DIR,
                "segments": task_segments,
                "outputs_dir": audio_dir,
            }

            # 写入任务文件
            task_dir = os.path.join(project_dir, ".ai_project", "tts_tasks")
            os.makedirs(task_dir, exist_ok=True)
            task_path = os.path.join(task_dir, "tts_task.json")
            atomic_write_json(task_path, task)

            # 启动 conda 子进程（或走 daemon）
            self.progress.emit( f"  🚀 启动 TTS 模型（{len(task_segments)} 段）…")

            if self._daemon_proc is not None and self._daemon_ready:
                # Daemon 路径：发送任务路径到 daemon stdin
                self._send_to_daemon(task_path, script_path, task_segments, audio_dir)
                # 等待 daemon 完成当前任务（轮询 _daemon_ready 标志）
                while self._daemon_proc is not None and not self._daemon_ready:
                    if self._cancelled:
                        break
                    import time as _time
                    _time.sleep(0.2)
                continue  # 跳过子进程输出解析，daemon_reader 已处理

            python_exe = _find_python()
            if python_exe:
                cmd = [python_exe, _TTS_BRIDGE, "--task_file", task_path]
                self.progress.emit( f"  python: {python_exe}")
            else:
                cmd = [conda, "run", "-n", _CONDA_ENV, "python", _TTS_BRIDGE,
                       "--task_file", task_path]
            try:
                # 继承当前环境变量，覆盖 HF 镜像地址
                env = os.environ.copy()
                env["TRANSFORMERS_OFFLINE"] = "1"
                env["HF_HUB_OFFLINE"] = "1"
                env["HF_ENDPOINT"] = "https://huggingface.co"
                custom_mirror = os.environ.get("HF_MIRROR", "")
                if custom_mirror:
                    env["HF_ENDPOINT"] = custom_mirror

                proc = subprocess.Popen(
                    cmd,
                    cwd=str(_TTS_ROOT),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace",
                    env=env,
                )
                self._current_proc = proc
            except FileNotFoundError:
                self.progress.emit( f"  ❌ 找不到 conda，请确认 conda 已安装并在 PATH 中")
                self.finished.emit( False, "conda 未找到")
                return

            # 实时读取输出
            captured: list[str] = []
            for line in proc.stdout:
                if self._cancelled:
                    proc.terminate()
                    break
                line = line.strip()
                if not line:
                    continue
                captured.append(line)
                # 解析 bridge 的进度输出
                match = re.search(r"\[(\d+)/(\d+)\].*完成", line)
                if match:
                    done = int(match.group(1))
                    total = int(match.group(2))
                    # 从 task_segments 反查刚生成的段信息
                    seg_idx = done - 1
                    if seg_idx < len(task_segments):
                        seg = task_segments[seg_idx]
                        seg_id = seg["id"]
                        out_path = seg["output"]
                    else:
                        seg_id = done
                        out_path = os.path.join(audio_dir, f"seg_{done:04d}.wav")
                    self.progress.emit( f"  🎵 [{done}/{total}] {out_path}")
                    # 逐段发射：驱动 JSON 写入 + 卡片更新
                    self.audio_generated.emit( script_path, seg_id, out_path)
                elif "[bridge]" in line:
                    msg = line.split("[bridge]", 1)[-1].strip()
                    if msg:
                        self.progress.emit( f"  {msg}")

            proc.wait()
            self._current_proc = None

            # 从 bridge 输出中解析实际成功/失败计数
            ok_count = 0
            total_count = len(task_segments)
            for line in reversed(captured):
                m = re.search(r"任务结束:\s*(\d+)/(\d+)\s*成功", line)
                if m:
                    ok_count = int(m.group(1))
                    total_count = int(m.group(2))
                    break

            if proc.returncode != 0:
                self.progress.emit( f"  ⚠ {text_name}: TTS 进程异常退出（code={proc.returncode}）")
                if captured:
                    self.progress.emit( f"  TTS 进程输出（最后 5 行）:")
                    for l in captured[-5:]:
                        self.progress.emit( f"    | {l[:200]}")
            elif ok_count == 0 and total_count > 0:
                self.progress.emit( f"  ❌ {text_name}: 全部 {total_count} 段生成失败，请检查角色参考音频")
            elif ok_count < total_count:
                self.progress.emit( f"  ⚠ {text_name}: {ok_count}/{total_count} 段成功 → {audio_dir}")
            else:
                self.progress.emit( f"  ✅ {text_name}: 全部 {total_count} 段生成完成 → {audio_dir}")

            # 至少有一段成功才尝试合并音频
            if ok_count > 0:
                from Scripts.Extention.SafetyCheck import validate_audio_completeness
                complete, missing = validate_audio_completeness(script_path)
                if not complete:
                    self.progress.emit(
                        f"  ⚠ 音频不完整（{len(missing)} 段缺失），跳过合并")
                else:
                    try:
                        from Scripts.Extention.AudioUtils import merge_dubbing_segments
                        merged_path = os.path.join(audio_dir, f"{text_name}-audio.wav")
                        if merge_dubbing_segments(script_path, merged_path,
                                                  skip_completeness_check=True):
                            self.progress.emit( f"  🔗 合并完成: {merged_path}")
                            # 将合并音频路径写入 DubbingScript.json 顶层 audio 字段
                            _write_merged_audio(script_path, merged_path)
                    except Exception as e:
                        self.progress.emit( f"  ⚠ 合并失败: {e}")

        audio_root = os.path.join(project_dir, "audio")
        summary = f"配音生成完成 → {audio_root}"
        self.progress.emit( summary)
        self.finished.emit( True, summary)

    # ------------------------------------------------------------------
    #  增量生成判断 + 脚本回写
    # ------------------------------------------------------------------

    @staticmethod
    def _is_audio_fresh(seg: dict) -> bool:
        """已生成的音频是否仍是最新（自上次生成后卡片数据未变更）。

        比较 update_time 与音频文件的 mtime：若文件 mtime >= 数据更新时间，
        说明音频是在数据变更之后生成的，无需重新生成。
        """
        audio = seg.get("seg_audio", "")
        update_time = seg.get("update_time", "")
        if not audio or not update_time:
            return False
        if not os.path.isfile(audio):
            return False
        try:
            card_ts = datetime.strptime(update_time, "%Y-%m-%d %H:%M:%S").timestamp()
            return os.path.getmtime(audio) >= card_ts
        except (ValueError, OSError):
            return False

    @staticmethod
    def write_segment_audio(script_path: str, seg_id, audio_path: str) -> str:
        """将单段音频路径写回 DubbingScript.json 的 seg_audio 字段。

        注意：仅写入 seg_audio，不修改 update_time。
        seg_audio 是 TTS 生成结果的记录，不是配音数据变更，不应触发时间戳更新。
        """
        if not os.path.isfile(script_path):
            return f"脚本文件不存在: {script_path}"
        try:
            with open(script_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for seg in data.get("script", []):
                if seg.get("id") == seg_id:
                    seg["seg_audio"] = audio_path
                    # 不修改 update_time — seg_audio 只是结果记录，非数据变更
                    atomic_write_json(script_path, data)
                    return ""
            return f"未找到匹配的段 ID: {seg_id}"
        except Exception as e:
            return str(e)


def _write_merged_audio(script_path: str, merged_path: str) -> None:
    """将合并后的完整音频路径写入 DubbingScript.json 顶层 audio 字段。"""
    if not os.path.isfile(script_path):
        return
    try:
        with open(script_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        data["audio"] = merged_path
        atomic_write_json(script_path, data)
    except Exception:
        pass

    # ------------------------------------------------------------------
    #  工具
    # ------------------------------------------------------------------

