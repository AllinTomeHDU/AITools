"""
AudioUtils — 音频处理工具。

- 音频合并：将多个 WAV 片段合并为完整音频，支持段落间静音填充
- 静音生成：直接零填充，无需依赖外部静音素材
"""

import json
import os
import struct
import wave
from pathlib import Path

# ---- 路径常量 ----------------------------------------------------------
_TOOLSQT_ROOT = Path(__file__).parent.parent.parent


# =========================================================================
#  底层 WAV 读写
# =========================================================================

_SAMPLE_FMT = {1: "b", 2: "h", 4: "i"}  # bytes → struct fmt


def _read_wav(path: str) -> tuple[list[int], int, int, int]:
    """读取 WAV 文件 → (samples, sample_rate, channels, sample_width)。"""
    with wave.open(path, "rb") as wf:
        n = wf.getnframes()
        sw = wf.getsampwidth()
        nc = wf.getnchannels()
        fmt = _SAMPLE_FMT[sw]
        raw = wf.readframes(n)
        samples = list(struct.unpack(f"<{n * nc}{fmt}", raw))
        return samples, wf.getframerate(), nc, sw


def _write_wav(path: str, samples: list[int], sr: int, nc: int, sw: int) -> None:
    """写入 WAV 文件。"""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fmt = _SAMPLE_FMT[sw]
    with wave.open(path, "wb") as wf:
        wf.setnchannels(nc)
        wf.setsampwidth(sw)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(samples)}{fmt}", *samples))


# =========================================================================
#  静音生成
# =========================================================================

def generate_silence(duration_sec: float, sample_rate: int, num_channels: int) -> list[int]:
    """生成指定时长的静音样本（直接零填充，O(1) 空间认知，O(n) 输出）。

    零值在所有 WAV 位深格式（8/16/32-bit signed）中均表示静音，
    无需依赖外部素材文件或插值计算。
    """
    if duration_sec <= 0:
        return []
    target_len = int(duration_sec * sample_rate) * num_channels
    return [0] * target_len


# =========================================================================
#  音频合并（段拼接 + 段间静音填充）
# =========================================================================

def merge_dubbing_segments(script_path: str, output_path: str,
                           skip_completeness_check: bool = False) -> str | None:
    """将一个配音脚本的全部段合并为完整音频。

    从 DubbingScript.json 读取段列表，按 id 排序依次拼接每段的 audio，
    段间按 silent_time 插入静音填充。

    合并前进行音频完整性检查：任一段的 audio 为空或文件不存在则拒绝合并。

    Args:
        script_path: DubbingScript.json 路径
        output_path: 输出 .wav 路径（如 ...-audio.wav）
        skip_completeness_check: 跳过完整性检查（仅用于内部兼容）

    Returns:
        成功时返回 output_path，失败返回 None
    """
    if not os.path.isfile(script_path):
        return None

    # 音频完整性检查
    if not skip_completeness_check:
        from Scripts.Extention.SafetyCheck import validate_audio_completeness
        ok, missing = validate_audio_completeness(script_path)
        if not ok:
            import warnings
            warnings.warn(
                f"merge_dubbing_segments: 音频不完整，跳过合并。"
                f"缺失 {len(missing)} 段: {missing[:5]}{'...' if len(missing) > 5 else ''}")
            return None

    try:
        with open(script_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return None

    segments = data.get("script", [])
    if not segments:
        return None

    # 按 id 排序
    segments = sorted(segments, key=lambda s: s.get("id", 0))

    all_samples: list[int] = []
    sample_rate: int | None = None
    num_channels: int | None = None
    sample_width: int | None = None
    merged_count = 0

    for seg in segments:
        # 跳过禁用的段落
        if seg.get("enable") is False:
            continue

        audio_path = seg.get("seg_audio", "")
        if not audio_path or not os.path.isfile(audio_path):
            continue

        try:
            seg_samples, sr, nc, sw = _read_wav(audio_path)
        except Exception:
            continue

        # 以第一段为基准格式
        if sample_rate is None:
            sample_rate = sr
            num_channels = nc
            sample_width = sw
        elif sr != sample_rate or nc != num_channels:
            import warnings
            seg_id = seg.get("id", "?")
            warnings.warn(
                f"merge_dubbing_segments: 跳过 seg {seg_id}（格式不匹配 "
                f"期望 {sample_rate}Hz/{num_channels}ch, 实际 {sr}Hz/{nc}ch）")
            continue

        all_samples.extend(seg_samples)
        merged_count += 1

        # 段尾静音填充
        st = seg.get("silent_time", 0.0)
        try:
            st = float(st)
        except (ValueError, TypeError):
            st = 0.0
        if st > 0 and sample_rate is not None:
            all_samples.extend(generate_silence(st, sample_rate, num_channels))

    if merged_count == 0 or sample_rate is None:
        return None

    _write_wav(output_path, all_samples, sample_rate, num_channels, sample_width)
    return output_path
