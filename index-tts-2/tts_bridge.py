"""
TTS 桥接脚本 — 运行在 conda 环境 index-tts-2 中 (Python 3.10)。

用法:
    python tts_bridge.py --task_file <task.json>
"""

# ⚠️ 环境变量必须在所有 import 之前设置，因为 transformers 在 import 时缓存离线标志
import os
import sys

os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_OFFLINE"] = "1"
if not os.environ.get("HF_MIRROR"):
    os.environ["HF_ENDPOINT"] = "https://huggingface.co"
else:
    os.environ["HF_ENDPOINT"] = os.environ["HF_MIRROR"]

# 让 indextts 包可导入（无需 pip install）
from pathlib import Path
_TTS_PROJECT = Path(__file__).parent
if str(_TTS_PROJECT) not in sys.path:
    sys.path.insert(0, str(_TTS_PROJECT))

# 强制 UTF-8 输出（Windows 管道默认用 GBK）
if sys.platform == "win32":
    sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8',
                       errors='replace', buffering=1, closefd=False)
    sys.stderr = open(sys.stderr.fileno(), mode='w', encoding='utf-8',
                       errors='replace', buffering=1, closefd=False)

import argparse
import json
import re
import time
import traceback


def load_model(model_dir: str):
    """加载 IndexTTS2 模型。"""
    print(f"[bridge] 加载模型中... model_dir={model_dir}")
    # 直接覆盖 transformers 内部离线标志（兜底）
    import transformers.utils.hub as _hub
    _hub._is_offline_mode = True
    from indextts.infer_v2 import IndexTTS2

    cfg = os.path.join(model_dir, "config.yaml")
    if not os.path.isfile(cfg):
        raise FileNotFoundError(f"config.yaml 不存在: {cfg}")

    tts = IndexTTS2(
        cfg_path=cfg,
        model_dir=model_dir,
        use_fp16=False,
        use_cuda_kernel=False,
    )
    print("[bridge] 模型加载完成")
    return tts


def _patch_bigvgan_local(cfg_path: str) -> None:
    """如果 BigVGAN 模型已下载到本地，直接替换 HF ID 为本地路径。"""
    local_dir = os.path.join(os.path.dirname(cfg_path), "bigvgan_v2")
    if not (os.path.isdir(local_dir) and os.path.isfile(os.path.join(local_dir, "config.json"))):
        return
    with open(cfg_path, "r", encoding="utf-8") as f:
        content = f.read()
    # 正则替换 vocoder name: "nvidia/bigvgan..." → 本地路径
    new_name = local_dir.replace("\\", "/")
    content = re.sub(
        r'name:\s*"nvidia/bigvgan[^"]*"',
        f'name: "{new_name}"',
        content
    )
    with open(cfg_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[bridge] BigVGAN 本地路径已配置: {local_dir}")


def run_task(task_path: str) -> None:
    task_path = os.path.abspath(task_path)
    result_path = os.path.join(os.path.dirname(task_path), "tts_result.json")

    try:
        _run_task(task_path, result_path)
    except Exception as e:
        tb = traceback.format_exc()
        # 提取关键错误行
        lines = tb.split("\n")
        key_lines = [l.strip() for l in lines[-8:] if l.strip()]
        print(f"[bridge] 致命错误: {e}")
        for l in key_lines:
            print(f"[bridge]   {l}")
        result = {"success": False, "segments": [],
                  "error": str(e), "traceback": tb}
        with open(result_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)


def _run_task(task_path: str, result_path: str) -> None:
    if not os.path.isfile(task_path):
        print(f"[bridge] 找不到任务文件: {task_path}")
        sys.exit(1)

    with open(task_path, "r", encoding="utf-8") as f:
        task = json.load(f)

    model_dir = task.get("model_dir", "checkpoints")
    segments = task.get("segments", [])
    outputs_dir = task.get("outputs_dir", "")

    if outputs_dir:
        os.makedirs(outputs_dir, exist_ok=True)

    # 尝试用本地 BigVGAN 路径替换 HF 模型 ID
    _patch_bigvgan_local(os.path.join(model_dir, "config.yaml"))
    print(f"[bridge] 开始加载模型...")
    tts = load_model(model_dir)

    results: list[dict] = []
    total = len(segments)

    for i, seg in enumerate(segments):
        seg_id = seg.get("id", i)
        text = seg.get("text", "")
        ref_audio = seg.get("reference_audio", "")
        emotion = seg.get("emotion", "")
        output = seg.get("output", "")

        print(f"[bridge] [{i+1}/{total}] 生成中: id={seg_id}")

        if not text:
            results.append({
                "id": seg_id, "audio": output, "status": "error",
                "error": "缺少 text"
            })
            continue

        if not ref_audio:
            results.append({
                "id": seg_id, "audio": output, "status": "error",
                "error": "缺少 reference_audio — 请先在角色卡片中选择参考音频"
            })
            continue

        if not output:
            output = os.path.join(outputs_dir, f"seg_{seg_id:04d}.wav")
            seg["output"] = output

        out_dir = os.path.dirname(output)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

        try:
            start = time.time()
            emotion = seg.get("emotion", [0,0,0,0,0,0,0,1.0])
            emotion_audio = seg.get("emotion_audio", "")

            kwargs = {"emo_alpha": 0.4}
            if emotion_audio and os.path.isfile(emotion_audio):
                kwargs["emo_audio_prompt"] = emotion_audio
            elif isinstance(emotion, list) and len(emotion) == 8:
                kwargs["emo_vector"] = [float(v) for v in emotion]

            tts.infer(
                spk_audio_prompt=ref_audio,
                text=text,
                output_path=output,
                verbose=False,
                **kwargs,
            )
            elapsed = time.time() - start
            fname = os.path.basename(output)
            print(f"[bridge] [{i+1}/{total}] 完成 ({elapsed:.1f}s) -> {fname}")
            results.append({"id": seg_id, "audio": output, "status": "ok"})
        except Exception as e:
            tb = traceback.format_exc()
            print(f"[bridge] [{i+1}/{total}] 失败: {e}")
            print(tb)
            results.append({
                "id": seg_id, "audio": output, "status": "error",
                "error": str(e)
            })

    ok = sum(1 for r in results if r["status"] == "ok")
    result = {"success": total > 0 and ok == total,
              "segments": results}
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"[bridge] 任务结束: {ok}/{total} 成功 -> {result_path}")


def run_daemon(model_dir: str) -> None:
    """Daemon 模式：加载模型后常驻，从 stdin 逐行读取 task_file 路径执行。"""
    _patch_bigvgan_local(os.path.join(model_dir, "config.yaml"))
    tts = load_model(model_dir)
    print("[bridge] READY", flush=True)

    for line in sys.stdin:
        task_path = line.strip()
        if not task_path or task_path.upper() == "EXIT":
            print("[bridge] 收到退出指令", flush=True)
            break

        if not os.path.isfile(task_path):
            print(f"[bridge] 找不到任务文件: {task_path}", flush=True)
            continue

        result_path = os.path.join(os.path.dirname(task_path), "tts_result.json")
        segments = []
        try:
            with open(task_path, "r", encoding="utf-8") as f:
                task = json.load(f)
            segments = task.get("segments", [])
            outputs_dir = task.get("outputs_dir", "")
            if outputs_dir:
                os.makedirs(outputs_dir, exist_ok=True)
        except Exception as e:
            print(f"[bridge] 读取任务文件失败: {e}", flush=True)
            continue

        total = len(segments)
        ok = 0
        for i, seg in enumerate(segments):
            seg_id = seg.get("id", i)
            text = seg.get("text", "")
            ref_audio = seg.get("reference_audio", "")
            output = seg.get("output", "")

            print(f"[bridge] [{i+1}/{total}] 生成中: id={seg_id}", flush=True)

            if not text:
                print(f"[bridge] [{i+1}/{total}] 失败: 缺少 text", flush=True)
                continue
            if not ref_audio:
                print(f"[bridge] [{i+1}/{total}] 失败: 缺少 reference_audio", flush=True)
                continue

            if not output:
                output = os.path.join(outputs_dir, f"seg_{seg_id:04d}.wav")
                seg["output"] = output

            out_dir = os.path.dirname(output)
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)

            try:
                start = time.time()
                emotion = seg.get("emotion", [0, 0, 0, 0, 0, 0, 0, 1.0])
                emotion_audio = seg.get("emotion_audio", "")

                kwargs = {"emo_alpha": 0.4}
                if emotion_audio and os.path.isfile(emotion_audio):
                    kwargs["emo_audio_prompt"] = emotion_audio
                elif isinstance(emotion, list) and len(emotion) == 8:
                    kwargs["emo_vector"] = [float(v) for v in emotion]

                tts.infer(
                    spk_audio_prompt=ref_audio,
                    text=text,
                    output_path=output,
                    verbose=False,
                    **kwargs,
                )
                elapsed = time.time() - start
                fname = os.path.basename(output)
                print(f"[bridge] [{i+1}/{total}] 完成 ({elapsed:.1f}s) -> {fname}", flush=True)
                ok += 1
            except Exception as e:
                tb = traceback.format_exc()
                print(f"[bridge] [{i+1}/{total}] 失败: {e}", flush=True)
                print(tb, flush=True)

        result = {"success": total > 0 and ok == total,
                  "segments": [{"id": s.get("id"), "audio": s.get("output", ""),
                                "status": "ok"} for s in segments]}
        with open(result_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"[bridge] 任务结束: {ok}/{total} 成功", flush=True)
        print("[bridge] DONE", flush=True)

    print("[bridge] 守护进程退出", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--task_file", default="")
    parser.add_argument("--daemon", action="store_true")
    args = parser.parse_args()

    if args.daemon:
        # Daemon 模式：需要 --task_file 指定 model_dir（复用参数名）
        model_dir = args.task_file or "checkpoints"
        run_daemon(model_dir)
    else:
        if not args.task_file:
            parser.error("需要 --task_file 参数（或使用 --daemon 模式）")
        run_task(args.task_file)
