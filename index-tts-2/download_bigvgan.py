"""
一次性下载 BigVGAN 模型到本地 HF 缓存。
运行此脚本需要能访问 HuggingFace 的网络环境。

用法:
    conda activate index-tts-2
    python download_bigvgan.py
"""

import os
import sys

# 如果网络受限，可改用镜像
MIRROR = os.environ.get("HF_MIRROR", "https://huggingface.co")
os.environ["HF_ENDPOINT"] = MIRROR

print(f"HF_ENDPOINT = {MIRROR}")
print("正在下载 BigVGAN vocoder 模型 (约 400MB)...")
print("下载位置: ~/.cache/huggingface/hub/")
print()

from huggingface_hub import snapshot_download

model_id = "nvidia/bigvgan_v2_22khz_80band_256x"

try:
    path = snapshot_download(
        repo_id=model_id,
        local_files_only=False,
        resume_download=True,
    )
    print(f"\n✅ 下载完成: {path}")
except Exception as e:
    print(f"\n❌ 下载失败: {e}")
    print("\n手动下载方式：")
    print(f"  1. 在有网络的机器上访问: https://huggingface.co/{model_id}")
    print(f"  2. 下载所有文件")
    print(f"  3. 放到目录: {os.path.expanduser('~/.cache/huggingface/hub/models--nvidia--bigvgan_v2_22khz_80band_256x/snapshots/')")
    sys.exit(1)
