"""
SafetyCheck — 配音脚本安全检查与自动修复。

当前检查项：
  1. 旁白情绪校验：character="旁白" 时，emotion[7]（平静）必须 >= 0.8
  2. 情绪向量归一化：8 维向量之和应接近 1.0，偏差 > 0.05 时自动缩放
  3. 音频完整性：合并前检查所有段的 audio 字段是否合法
"""

import json
import logging
import os

from Scripts.Extention.JsonUtils import atomic_write_json

logger = logging.getLogger(__name__)

# ---- 归一化阈值 -----------------------------------------------------------
_SUM_TOLERANCE = 0.1           # 总和与 1.0 的偏差超过此值则归一化
_NARRATOR_CALM_MIN = 0.8       # 旁白最小平静值
_CHARACTER_CALM_MIN = 0.5      # 角色对话最小平静值


# =========================================================================
#  主入口
# =========================================================================

def validate_dubbing_script(script_path: str) -> dict:
    """校验并修复配音脚本。

    返回 {"fixed": 修复段数, "narrator_fixed": 旁白修复数, "norm_fixed": 归一化数}
    """
    empty = {"fixed": 0, "narrator_fixed": 0, "calm_fixed": 0, "norm_fixed": 0}
    if not os.path.isfile(script_path):
        return empty

    try:
        with open(script_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        logger.error(f"读取配音脚本失败: {e}")
        return empty

    segments = data.get("script", [])
    if not segments:
        return empty

    narrator_fixed = 0
    calm_fixed = 0
    norm_fixed = 0

    for seg in segments:
        if seg.get("enable") is False:
            continue

        emotion = seg.get("emotion")
        custom = seg.get("custom_emotion")
        character = seg.get("character", "")

        # 确定角色的最小平静值
        min_calm = _NARRATOR_CALM_MIN if character == "旁白" else _CHARACTER_CALM_MIN

        # 平静 → 归一化（_ensure_calm 内部已保证和为 1.0，无需二次检查）
        for vec in (emotion, custom):
            if _ensure_calm(vec, min_calm):
                if character == "旁白":
                    narrator_fixed += 1
                else:
                    calm_fixed += 1
            if _ensure_normalized(vec):
                norm_fixed += 1

    total_fixed = narrator_fixed + calm_fixed + norm_fixed
    if total_fixed > 0:
        try:
            atomic_write_json(script_path, data)
        except OSError as e:
            logger.error(f"写入修复后的配音脚本失败: {e}")

    return {
        "fixed": total_fixed,
        "narrator_fixed": narrator_fixed,
        "calm_fixed": calm_fixed,
        "norm_fixed": norm_fixed,
    }


# =========================================================================
#  修复函数
# =========================================================================

def _ensure_calm(vec, min_calm: float) -> bool:
    """确保向量第 8 维（平静）>= min_calm，不满足则抬高并压缩其他维度。

    修复逻辑：锁定平静 = min_calm，剩余预算 1.0 - min_calm 按比例
    分配给其他 7 维，保持总和 = 1.0。
    """
    if not isinstance(vec, list) or len(vec) != 8:
        return False
    if vec[7] >= min_calm:
        return False

    remaining = 1.0 - min_calm
    other_sum = sum(vec[:7])
    vec[7] = round(min_calm, 4)
    if other_sum > 0:
        for i in range(7):
            vec[i] = round(vec[i] * remaining / other_sum, 4)
    else:
        for i in range(7):
            vec[i] = 0.0
    return True


def _ensure_normalized(vec) -> bool:
    """检查向量和是否接近 1.0，偏差过大则归一化。"""
    if not isinstance(vec, list) or len(vec) != 8:
        return False
    total = sum(vec)
    if abs(total - 1.0) < _SUM_TOLERANCE:
        return False
    if total > 0:
        for i in range(8):
            vec[i] = round(vec[i] / total, 4)
    return True


# =========================================================================
#  音频完整性检查（合并前）
# =========================================================================

def split_nonconsecutive_narration(script_path: str, source_path: str) -> dict:
    """检测并拆分 AI 错误合并的非连续旁白段。

    当 AI 把原文中不连续的旁白（中间隔了角色对白）合并到同一个
    segment 的 text 数组时，自动拆分为独立段。

    Returns:
        {"split": 拆分次数, "details": [...]}
    """
    empty = {"split": 0, "details": []}
    if not os.path.isfile(script_path) or not os.path.isfile(source_path):
        return empty

    try:
        with open(source_path, "r", encoding="utf-8") as f:
            source = f.read()
    except Exception:
        return empty

    try:
        with open(script_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return empty

    segments = data.get("script", [])
    if not segments:
        return empty

    # 规范化源文本（去除多余空白，统一为单个空格，便于匹配）
    def _norm(s: str) -> str:
        return "".join(s.split())

    src_norm = _norm(source)
    split_count = 0
    details: list[str] = []

    # 从后向前遍历，因为拆分会插入新段改变列表
    i = len(segments) - 1
    while i >= 0:
        seg = segments[i]
        if seg.get("character") != "旁白":
            i -= 1
            continue
        text_arr = seg.get("text", [])
        if not isinstance(text_arr, list) or len(text_arr) <= 1:
            i -= 1
            continue

        # 检查相邻 text 项是否真正连续
        new_segs = []  # 需要拆出的段（倒序收集）
        keep_count = len(text_arr)  # 保留在原段中的项数

        for j in range(len(text_arr) - 1, 0, -1):
            t_prev = _norm(text_arr[j - 1])
            t_curr = _norm(text_arr[j])

            idx_prev = src_norm.find(t_prev)
            idx_curr = src_norm.find(t_curr)

            if idx_prev < 0 or idx_curr < 0:
                continue

            end_prev = idx_prev + len(t_prev)
            gap = src_norm[end_prev:idx_curr].strip() if idx_curr > end_prev else ""

            # 间隙超过 5 个非空白字符 → 不连续，需要拆分
            if len(gap) > 5:
                # 从 text[j] 开始拆出为新段
                new_seg = dict(seg)
                new_seg["text"] = text_arr[j:]
                new_segs.append(new_seg)
                keep_count = j
                details.append(
                    f"拆分旁白段 #{seg.get('id','?')}："
                    f"text[{j}]「{text_arr[j][:30]}…」与上文不连续"
                )

        if new_segs:
            # 原段保留 text[0:keep_count]
            seg["text"] = text_arr[:keep_count]
            # 在 seg 后面依次插入新段
            insert_pos = i + 1
            for new_seg in new_segs:
                segments.insert(insert_pos, new_seg)
                split_count += 1

        i -= 1

    # 重新编号 id
    if split_count > 0:
        for idx, seg in enumerate(segments):
            seg["id"] = idx
        atomic_write_json(script_path, data)
        logger.info(
            f"split_nonconsecutive_narration: 拆分 {split_count} 处 → {script_path}")

    return {"split": split_count, "details": details}


def validate_audio_completeness(script_path: str) -> tuple[bool, list[str]]:
    """检查配音脚本中所有段的 seg_audio 字段是否合法。

    遍历所有段，逐项检查：
      - seg_audio 字段非空
      - seg_audio 路径指向的文件存在

    Returns:
        (是否全部合法, 不合格的段描述列表)
    """
    if not os.path.isfile(script_path):
        return False, ["脚本文件不存在"]

    try:
        with open(script_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return False, ["脚本 JSON 解析失败"]

    segments = data.get("script", [])
    if not segments:
        return False, ["脚本为空"]

    missing: list[str] = []
    for seg in segments:
        seg_id = seg.get("id", "?")
        audio = seg.get("seg_audio", "")
        if not audio:
            missing.append(f"#{seg_id} audio 为空（未生成）")
        elif not os.path.isfile(audio):
            missing.append(f"#{seg_id} 文件缺失: {os.path.basename(audio)}")

    return len(missing) == 0, missing
