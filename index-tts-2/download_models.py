"""
一次性下载 IndexTTS2 所需的全部 HuggingFace 模型到本地缓存。
需要能访问 HuggingFace 的网络环境。

用法:
    conda activate index-tts-2
    python download_models.py
"""

import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.dirname(__file__))

HF = os.environ.get("HF_MIRROR", "https://huggingface.co")
os.environ["HF_ENDPOINT"] = HF
print(f"HF_ENDPOINT = {HF}")
print()

# ---- 模型列表 ----
MODELS = [
    # (repo_id, filename, 说明)
    ("facebook/w2v-bert-2.0", None,     "W2V-BERT 2.0 特征提取器 (~4GB)"),
    ("amphion/MaskGCT",     "semantic_codec/model.safetensors", "语义编解码器 (~400MB)"),
    ("funasr/campplus",     "campplus_cn_common.bin", "CAMPPlus 说话人嵌入 (~20MB)"),
    ("nvidia/bigvgan_v2_22khz_80band_256x", None, "BigVGAN 声码器 (~400MB, 也可放 checkpoints/bigvgan_v2/)"),
]

# ---- 下载 ----
from huggingface_hub import hf_hub_download, snapshot_download

failed = []
for repo_id, filename, desc in MODELS:
    print(f"下载: {desc}")
    print(f"  repo: {repo_id}")
    try:
        if filename:
            path = hf_hub_download(repo_id, filename=filename,
                                    resume_download=True, local_files_only=False)
        else:
            path = snapshot_download(repo_id, resume_download=True,
                                      local_files_only=False)
        print(f"  ✅ {path}")
    except Exception as e:
        print(f"  ❌ {e}")
        failed.append((repo_id, desc))
    print()

if failed:
    print(f"\n{len(failed)} 个模型下载失败，请手动处理:")
    for rid, desc in failed:
        print(f"  - {desc}: https://huggingface.co/{rid}")
    sys.exit(1)
else:
    print("全部下载完成 ✅")
