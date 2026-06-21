# 一、Conda环境

安装Miniconda最新版本：https://repo.anaconda.com/miniconda/

```
-- 设置conda镜像
conda config --add channels defaults
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/conda-forge
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/msys2
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/bioconda
conda config --set show_channel_urls yes
```

```
-- 创建conda环境
conda create -n index-tts-2 python=3.10
conda activate index-tts-2
```



# 二、安装Python依赖

```
conda install -c conda-forge pynini==2.1.6
```

```
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
pip install WeTextProcessing --no-deps
```

```
-- 根据自身显卡驱动版本选择对应torch版本，以下是推荐版本
pip install torch==2.8.0 torchvision==0.23.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128

-- torch直接安装可能会很慢，可以先通过国内镜像网站下载安装包：https://mirrors.aliyun.com/pytorch-wheels/cu128/
pip install "E:\Download\torch-2.8.0+cu128-cp310-cp310-win_amd64.whl"
pip install torchvision==0.23.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
```



# 三、下载代码

```
git clone https://github.com/index-tts/index-tts.git
cd index-tts
git lfs pull
```

```
-- 创建一个requirements.txt在index-tts项目目录下

accelerate==1.8.1
cn2an==0.5.22
cython==3.0.7
descript-audiotools==0.7.2
ffmpeg-python==0.2.0
g2p-en==2.1.0
jieba==0.42.1
json5==0.10.0
keras==2.9.0
librosa==0.10.2.post1
matplotlib==3.8.2
modelscope==1.27.0
munch==4.0.0
numba==0.58.1
numpy==1.26.2
omegaconf>=2.3.0
opencv-python==4.9.0.80
pandas==2.3.2
safetensors==0.5.2
sentencepiece>=0.2.1
tensorboard==2.9.1
textstat>=0.7.10
tokenizers==0.21.0
tqdm>=4.67.1
transformers==4.52.1
wetext>=0.0.9; sys_platform != 'linux'
WeTextProcessing; sys_platform == 'linux'
gradio>=5.44.1
einops==0.8.1
```

```
-- 安装依赖
cd index-tts-2
pip install -r requirements.txt
```



# 四、下载模型

```
-- 下载大模型
modelscope download --model IndexTeam/IndexTTS-2 --local_dir checkpoints
```

```
-- 下载小模型，在C:\Users\Administrator\.cache\huggingface\hub目录下，有以下模型
models--amphion--MaskGCT
models--facebook--w2v-bert-2.0
models--funasr--campplus
models--IndexTeam--IndexTTS-2
models--nvidia--bigvgan_v2_22khz_80band_256x
```



# 五、启动Web页面测试

```
python webui.py
```



# 六、问题汇总

## 1. 无法访问HuggingFace

添加环境变量：HF_ENDPOINT = https://hf-mirror.com



## 2. 提示缺少TorchCodec

如果运行webui.py时出现：
ImportError: TorchCodec is required for save_with_torchcodec
可以使用以下方案解决

卸载已安装 Torch 版本
pip uninstall torch torchaudio torchvision

安装2.8.0+cuda12.8版本
pip install torch==2.8.0 torchvision==0.23.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128



## 3. 噪声问题处理

如果生成的声音有噪音，可以使用以下方案解决

卸载已安装 Torch 版本
pip uninstall torch torchaudio torchvision

安装2.8.0+cuda12.8版本
pip install torch==2.8.0 torchvision==0.23.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128

