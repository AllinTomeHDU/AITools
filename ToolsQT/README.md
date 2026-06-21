# AI Tools (ToolsQT) — AI 驱动多语言文本配音桌面应用

基于 **PySide6** 的桌面应用程序，通过 **Claude AI** 自动分析文本、生成配音脚本，再调用 **IndexTTS-2** 引擎进行多角色情感语音合成，实现从「文本 → 角色分析 → 配音脚本 → TTS 合成 → 音频合并」的一站式工作流。

> 支持 16 种语言、8 维情感向量精细控制、批量处理。适用于有声小说、广播剧、视频配音等场景。

---

## 目录

- [功能简介](#功能简介)
- [项目架构设计](#项目架构设计)
- [配音工作流](#配音工作流)
- [环境配置](#环境配置)
- [快速开始](#快速开始)
- [项目结构](#项目结构)
- [配置说明](#配置说明)
- [技术亮点](#技术亮点)

---

## 功能简介

| 功能模块 | 说明 |
|---------|------|
| **AI 文本分析** | 调用 Claude AI 自动识别文本中的角色、性别、音色特征，生成 `Characters.json` |
| **配音脚本生成** | 按原文自然段落顺序，逐句拆分为旁白叙述和角色对白条目，生成 `XXX-Dubbing.json` |
| **角色卡片管理** | 角色卡片可视化展示、AI 自动匹配最佳参考音色（16 语言）、音色试听、角色筛选/禁用 |
| **情感向量编辑** | 每句配音支持 8 维情感向量 `[高兴, 愤怒, 悲伤, 恐惧, 反感, 低落, 惊讶, 平静]` 精细调节 |
| **TTS 语音合成** | 调用 IndexTTS-2 引擎，按角色参考音频 + 情感参数生成自然语音（支持 daemon 模式预加载模型） |
| **音频合并** | 多段 WAV 按时间线拼接，自动插入段间静音，输出完整音频 |
| **AI 对话助手** | 集成 Claude CLI (`claude -p`)，多 Session 管理、stream-json 流式输出、会话历史持久化、临时后台会话 |
| **项目管理** | QTreeView 文件树浏览、最近项目 LRU 缓存（最大 20）、右键批量配音/批量 TTS/清空目录 |
| **多格式查看** | 文本编辑器（自动保存 + JSON/MD 语法高亮）、代码查看器（10+ 语言语法高亮）、媒体播放器（音视频/图片） |
| **安全校验** | 情感向量归一化检查、旁白冷静度 ≥ 0.8 检查、非连续旁白自动拆分、音频完整性校验 |

---

## 项目架构设计

### 三栏布局

应用主窗口采用 `QSplitter` 三栏分割布局，左侧文件树、中央内容区、右侧工作区：

```
┌──────────────────┬────────────────────────────────┬──────────────────┐
│  左侧 (280px)     │         中央 (可变宽度)           │  右侧 (280px)     │
│                  │                                │                  │
│  FileSystemPanel │  Contentspace (QStackedWidget) │  Right Tabs      │
│  ┌────────────┐  │  ┌──────────────────────────┐  │  ┌────────────┐  │
│  │ QTreeView  │  │  │ 0: TextEditor            │  │  │ Workspace  │  │
│  │            │  │  │    (编辑+预览+自动保存)     │  │  │  · 引导页  │  │
│  │ 项目文件树  │  │  │ 1: CodeViewer             │  │  │  · 角色卡  │  │
│  │            │  │  │    (只读+语法高亮)          │  │  │  · 音频区  │  │
│  │            │  │  │ 2: MediaViewer            │  │  ├────────────┤  │
│  │            │  │  │    (音视频播放)             │  │  │ AI         │  │
│  │            │  │  │ 3: DubbingViewer          │  │  │ (Claude    │  │
│  │            │  │  │    (配音脚本卡片列表)        │  │  │  QProcess) │  │
│  │            │  │  │ 4: SettingsViewer          │  │  └────────────┘  │
│  │            │  │  └──────────────────────────┘  │                  │
│  └────────────┘  ├──────────────────────────────┤  │                  │
│                  │  LogPanel (底部日志)            │  │                  │
└──────────────────┴────────────────────────────────┴──────────────────┘
```

### 核心模块

```
main.py                          # 应用入口：QApplication + MainWindow
Scripts/
├── MainWindow.py                # 主窗口控制器
│   ├── 三栏 QSplitter 布局构建
│   ├── 菜单管理（打开文件/项目、最近项目、AI 助手）
│   ├── 事件路由（文件点击→内容区、配音→工作区）
│   ├── 设置持久化（窗口几何/分割比例/AI面板状态）
│   └── 1s Tick 定时器分发
│
├── ProjectManager.py            # 项目管理子系统
│   ├── Project ID 生成 & 持久化（.ai_project/）
│   ├── RecentProjects: LRU 缓存（最大 20）
│   ├── ProjectSessionManager: 项目ID ↔ Claude Session UUID 映射
│   ├── FileSystemPanel: QTreeView 文件树 + 右键菜单
│   └── create_temp_project: 单文件打开时创建临时项目
│
├── Contentspace/                # 中央内容区
│   ├── Contentspace.py          # QStackedWidget 协调器
│   │   ├── 根据文件扩展名自动切换 5 种视图
│   │   ├── 「文字配音」按钮 + 长按检测（2s 触发 TTS 预加载）
│   │   └── 配音脚本下拉框管理
│   ├── TextViewer.py            # 文本编辑器
│   │   ├── 可读写 + 2s 防抖自动保存
│   │   ├── JSON 语法高亮 (JsonHighlighter)
│   │   └── Markdown 语法高亮 + 预览/编辑一键切换
│   ├── CodeViewer.py            # 只读代码查看器（10+ 语言高亮）
│   ├── MediaViewer.py           # 音视频播放器（QMediaPlayer）
│   ├── DubbingViewer.py         # 配音分段卡片列表视图
│   └── SettingsViewer.py        # 功能设置面板（情感预设编辑器）
│
├── Workspace/                   # 右侧工作区
│   ├── WorkspacePanel.py        # 配音工作流编排
│   │   ├── Guide: 引导说明页
│   │   ├── _DubbingCharactersEditor: 角色卡片容器
│   │   └── _CompleteAudioProcessingWidget: 完整音频播放列表
│   └── AIAssistant.py           # Claude AI 聊天面板
│       ├── QProcess 调用 Claude CLI（claude -p）
│       ├── 多 Session 并发：主会话 + 临时后台会话
│       ├── stream-json 流式输出实时渲染
│       ├── Session 预热（静默启动 Claude）
│       └── 临时 Session 3 分钟自动回收
│
├── Skills/Dubbing/              # 配音技能子系统（核心业务）
│   ├── Dubbing.py               # DubbingController: 4 阶段工作流编排
│   │   ├── ① 文本分析 → ② 脚本生成（AI 串行两阶段）
│   │   ├── 增量合并：保护用户手动设置的字段不被 AI 覆盖
│   │   ├── 缓存管理：TextDubbingRecords.json
│   │   ├── 批量配音队列
│   │   └── 5 分钟阶段超时看门狗
│   ├── CharacterCard.py         # CharacterCardManager
│   │   ├── 角色卡片 UI 管理 + AI 选声（从 16 语言参考库匹配）
│   │   ├── 音色试听预览、角色筛选/禁用弹窗
│   │   └── 委托 TTSClient 进行 TTS 生成
│   ├── DubbingCard.py           # DubbingCardManager
│   │   ├── 配音分段卡片 UI（角色色标、情感向量编辑）
│   │   ├── 8 维情感编辑器 (EmotionEditor)
│   │   └── 单段静音时长调整 & TTS 重生成
│   ├── TTSClient.py             # TTS 客户端
│   │   ├── 双 Python 环境桥接：JSON 文件中介
│   │   ├── Daemon 模式：TTS 模型常驻内存
│   │   ├── 增量生成：比对 update_time 和音频 mtime
│   │   └── 多策略 conda 路径查找
│   └── Refrence/                # AI Prompt 模板
│       ├── refrence_characters.json  # 角色 JSON 模板
│       ├── refrence_dubbing.json     # 配音脚本 JSON 模板
│       ├── refrence_emotions.json    # 情感预设（8 维向量命名）
│       ├── rules_characters.txt      # 角色分析 Prompt 规则
│       └── rules_dubbing.txt         # 配音脚本生成 Prompt 规则
│
└── Extention/                   # 纯逻辑工具模块（零第三方依赖）
    ├── AudioUtils.py            # WAV 读写、静音生成、多段合并
    ├── CodeUtils.py             # 多语言语法高亮引擎（跨行注释状态机）
    ├── JsonUtils.py             # JSON 修复器 + 原子写入 + 语法高亮
    ├── LogPanel.py              # 底部日志面板
    ├── MarkdownUtils.py         # MD 语法高亮 + 纯 Python MD→HTML 转换器
    └── SafetyCheck.py           # 配音脚本安全校验
```

### 数据流

```
用户打开 .txt / .md 文件
      │
      ▼
┌──────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  WorkspacePanel   │────▶│  AIAssistant      │────▶│  Claude CLI      │
│  (工作流编排)      │     │  (QProcess 子进程) │     │  (AI 引擎)       │
└──────┬───────────┘     └──────────────────┘     └──────┬──────────┘
       │                                                 │
       │  ① 文本分析 → Characters.json                    │
       │  ② 脚本生成 → DubbingScript.json                  │
       │                                                 │
       ▼                                                 │
┌──────────────────┐                                     │
│  DubbingController│◀────────────────────────────────────┘
│  (4阶段状态机)     │
└──────┬───────────┘
       │
       │  ③ 用户确认角色音色 + 调整情感向量
       ▼
┌──────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  TTSClient        │────▶│  tts_task.json    │────▶│  index-tts-2     │
│  (Python 3.12)    │     │  (JSON 文件桥接)   │     │  (Python 3.10)   │
└──────┬───────────┘     └──────────────────┘     └──────┬──────────┘
       │                                                 │
       │  ④ TTS 逐段合成 .wav                              │
       ◀─────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────┐
│  AudioUtils       │  ⑤ 段间静音填充 + 多段 WAV 拼接 → 完整音频
│  (WAV 合并)       │
└──────────────────┘
```

### 双 Python 环境架构

```
┌─────────────────────────────┐      ┌─────────────────────────────┐
│  ToolsQT (Python 3.12)      │      │  index-tts-2 (Python 3.10)  │
│                             │      │                             │
│  PySide6 桌面应用            │ JSON │  PyTorch + IndexTTS-2 模型   │
│  ┌───────────────────────┐  │ ───▶ │  ┌───────────────────────┐  │
│  │ TTSClient              │  │ 文件  │  │ tts_bridge.py          │  │
│  │ · 构建任务 JSON        │  │ ◀─── │  │ · 读取任务 JSON        │  │
│  │ · 启动 conda 子进程    │  │ 桥接  │  │ · 逐段 TTS 推理        │  │
│  │ · 解析进度输出         │  │      │  │ · 输出进度 + .wav      │  │
│  └───────────────────────┘  │      │  └───────────────────────┘  │
│                             │      │                             │
│  conda run -n index-tts-2   │      │  conda env: index-tts-2     │
└─────────────────────────────┘      └─────────────────────────────┘
```

---

## 配音工作流

### 四阶段流程

| 阶段 | 输入 | AI 参与 | 输出 | 说明 |
|------|------|---------|------|------|
| **① 文本分析** | 原始文本 (`.txt` / `.md`) | ✅ Claude | `Characters.json` | AI 识别角色、性别、音色特征 |
| **② 脚本生成** | `Characters.json` + 原文 | ✅ Claude | `XXX-Dubbing.json` | 逐句拆分旁白/对白，分配 8 维情感向量 |
| **③ TTS 合成** | `Dubbing.json` + 角色参考音频 | ❌ IndexTTS-2 | 逐段 `.wav` 文件 | 按角色 + 情感参数合成语音 |
| **④ 音频合并** | 全部 `.wav` 段落 | ❌ AudioUtils | `XXX-audio.wav` | 插入段间静音，拼接完整音频 |

### 情感向量系统

每句配音使用 8 维情感向量控制语音表现力：

```
向量格式：[高兴, 愤怒, 悲伤, 恐惧, 反感, 低落, 惊讶, 平静]
          0.0 ~ 1.0，8 维之和必须 = 1.0

示例：
  旁白叙述：  [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 1.00]   (纯客观)
  欢快对白：  [0.60, 0.00, 0.00, 0.00, 0.00, 0.00, 0.05, 0.35]   (愉悦活泼)
  激烈争执：  [0.00, 0.55, 0.00, 0.05, 0.05, 0.00, 0.05, 0.30]   (愤怒交锋)
  悲伤独白：  [0.00, 0.00, 0.65, 0.00, 0.00, 0.10, 0.00, 0.25]   (哀伤低沉)
  惊讶呼喊：  [0.05, 0.00, 0.00, 0.15, 0.00, 0.00, 0.60, 0.20]   (惊恐意外)
```

---

## 环境配置

### 系统要求

| 项目 | 要求 |
|------|------|
| 操作系统 | Windows 10+ / macOS 12+ / Linux |
| Python | 3.12（主应用） |
| Node.js | 用于安装 Claude CLI |
| GPU | NVIDIA GPU（推荐 8GB+ 显存，用于 TTS 推理） |
| 磁盘 | ~20GB（含 TTS 模型检查点 + 参考人声库） |

### 1. 安装主应用依赖

```bash
# Python 3.12 环境
pip install PySide6
```

> 项目仅依赖 **PySide6** 这一个第三方包。其余功能（JSON 修复、Markdown→HTML 转换、WAV 处理、多语言语法高亮）均为纯 Python 手写实现，零外部依赖。

（可选）vscode配置 PySide6，安装 PYQT Integration 扩展，点击该扩展设置：

1. pyqt-integration.pyrcc.cmd：C:\\Users\\XXX\\AppData\\Local\\Programs\\Python\\Python312\\Scripts\\pyside6-rcc.exe
2. pyqt-integration.pyuic.cmd：C:\\Users\\XXX\\AppData\\Local\\Programs\\Python\\Python312\\Scripts\\pyside6-uic.exe
3. pyqt-integration.qtdesigner.path：C:\\Users\\XXX\\AppData\\Local\\Programs\\Python\\Python312\\Lib\\site-packages\\PySide6\\designer.exe

### 2. 安装 Claude CLI

```bash
npm install -g @anthropic-ai/claude-code
```

确保 `claude` 命令在 PATH 中可访问。应用启动时会通过以下策略自动定位：
1. `shutil.which("claude")` 查找 PATH
2. Windows: `%APPDATA%/npm/claude.cmd`
3. macOS/Linux: `/usr/local/bin/claude`、`~/.npm-global/bin/claude`

### 3. 安装 TTS 引擎 (IndexTTS-2)

IndexTTS-2 必须安装在 ToolsQT 的**同级目录**，使用独立的 conda 环境（Python 3.10）：详情见 AITools/Documents/本地部署index-tts-2.md

### 4. 必需目录结构

```
e:/workspace/AITools/
├── ToolsQT/                    # 本项目（主应用）
│   ├── main.py
│   ├── Assets/
│   │   └── audios/             # 参考人声库（16 种语言，数百个 MP3 样本）
│   │       └── audios_characters.json  # 人声元数据（含标签和描述）
│   ├── Config/
│   │   └── DefaultSettings.ini
│   └── Scripts/
└── index-tts-2/                # TTS 引擎（必须在同级目录）
    ├── checkpoints/            # IndexTTS-2 模型权重文件
    ├── tts_bridge.py           # JSON 桥接脚本（被 TTSClient 调用）
    └── indetts/                # 模型源码
```

### 5. 环境变量（可选）

```bash
# HuggingFace 镜像（国内用户加速下载）
export HF_MIRROR=https://hf-mirror.com
```

---

## 快速开始

```bash
cd e:/workspace/AITools/ToolsQT
python main.py
```

### 基本使用流程

1. **打开项目**：`菜单 → 打开项目`，选择包含文本文件的目录（或直接打开单个文件自动创建临时项目）
2. **编辑文本**：在左侧文件树点击 `.txt` 或 `.md` 文件，在中央编辑器修改
3. **一键配音**：点击工具栏「🎙 文字配音」按钮
   - AI 自动分析文本 → 识别人物角色 → 生成配音脚本
   - 用户确认角色音色、调整逐句情感向量
4. **生成语音**：TTS 模型加载后，点击「🎙 生成配音」逐段合成
   - **长按 2 秒**按钮可预加载 TTS 模型（常驻内存，避免重复加载数百 MB 模型）
5. **播放结果**：合并完成的 `XXX-audio.wav` 在右侧工作区音频面板播放

### Markdown 文件预览

打开 `.md` 文件后，点击编辑器左上角「📄 预览」按钮即可渲染 Markdown 为 HTML，再次点击「✏ 编辑」切回源码编辑。预览/编辑切换不会丢失 Markdown 格式。

### 批量处理

- **批量配音**：右键 `Text/` 目录 →「批量配音」→ 遍历所有文本文件逐个生成配音脚本
- **批量 TTS**：右键 `DubbingScripts/` 目录 →「批量生成配音」→ 所有配音脚本一次性合成语音

---

## 项目结构

```
ToolsQT/
├── main.py                          # 应用入口
├── README.md
├── Assets/
│   ├── icons/
│   │   └── App.jpg                  # 应用图标
│   └── audios/                      # 参考人声库
│       ├── audios_characters.json   # 人声元数据（16 语言，含标签/描述）
│       ├── audios_effests.json      # 音效元数据
│       ├── 参考人声/                 # 按语言分类的 MP3 样本
│       └── 音效/
├── Config/
│   └── DefaultSettings.ini          # 默认窗口/布局配置
├── Saved/                           # 运行时持久化数据
│   ├── Config/
│   │   └── SavedSettings.ini        # 用户配置覆盖
│   └── Projects/
│       ├── RecentProjects.json      # 最近项目 LRU 列表（最大 20）
│       └── ProjectAISessions.json   # 项目 ID ↔ Claude Session UUID 映射
├── Scripts/
│   ├── MainWindow.py                # 主窗口控制器
│   ├── ProjectManager.py            # 项目管理 + 文件树面板
│   ├── Contentspace/                # 中央内容区（5 种视图）
│   │   ├── Contentspace.py          # QStackedWidget 协调器
│   │   ├── TextViewer.py            # 文本编辑器（自动保存 + JSON/MD 高亮）
│   │   ├── CodeViewer.py            # 只读代码查看器
│   │   ├── MediaViewer.py           # 媒体播放器
│   │   ├── DubbingViewer.py         # 配音脚本卡片视图
│   │   └── SettingsViewer.py        # 设置面板
│   ├── Workspace/                   # 右侧工作区
│   │   ├── WorkspacePanel.py        # 配音工作流（引导→角色→音频）
│   │   └── AIAssistant.py           # Claude AI 聊天面板
│   ├── Skills/
│   │   └── Dubbing/                 # 配音技能子系统
│   │       ├── Dubbing.py           # DubbingController 总体控制器
│   │       ├── CharacterCard.py     # 角色卡片管理
│   │       ├── DubbingCard.py       # 配音分段卡片管理
│   │       ├── TTSClient.py         # TTS 客户端（双环境桥接）
│   │       └── Refrence/            # AI Prompt 模板 & 规则
│   └── Extention/                   # 纯逻辑工具模块
│       ├── AudioUtils.py            # WAV 读写 + 音频合并
│       ├── CodeUtils.py             # 多语言语法高亮引擎
│       ├── JsonUtils.py             # JSON 修复 + 原子写入 + 高亮
│       ├── LogPanel.py              # 日志面板
│       ├── MarkdownUtils.py         # MD 高亮 + MD→HTML 转换器
│       └── SafetyCheck.py           # 配音脚本安全校验
└── UI/                              # Qt Designer .ui 文件 + 编译 Ui_*.py
    ├── MainWindow.ui / Ui_MainWindow.py
    ├── Contentspace.ui / Ui_Contentspace.py
    ├── Workspace.ui / Ui_Workspace.py
    ├── Dynamic/                     # 动态卡片组件（角色卡、配音卡）
    ├── Popup/                       # 弹窗（情感编辑器）
    ├── SubWidgets/                  # 子面板（角色编辑区、音频处理区）
    ├── Optional/                    # 可选面板（AI 助手、日志）
    └── Viewer/                      # 内容查看器布局
```

---

## 配置说明

### 应用设置 (`Config/DefaultSettings.ini`)

```ini
[window]
x=100                        # 窗口 X 坐标
y=80                         # 窗口 Y 坐标
width=1920                   # 窗口宽度
height=1080                  # 窗口高度
splitter_sizes=200,800,200   # 三栏分割比例（左:中:右）

[ai]
visible=true                 # AI 面板默认可见
active_tab=Workspace         # 右侧默认激活标签
```

用户修改后自动保存至 `Saved/Config/SavedSettings.ini`，该文件优先级高于默认配置。

### 项目元数据 (`.ai_project/`)

每个项目目录下的隐藏元数据目录：

```
.ai_project/
├── project_info.json          # 项目 ID + 源文件路径映射
├── Characters.json            # AI 分析生成的角色的配置
├── Characters.json.old        # 备份（增量合并用户数据后删除）
├── SavedAISession.md          # AI 对话历史（HTML 格式）
├── TextDubbingRecords.json    # 文本文件 → 配音脚本缓存映射
└── tts_tasks/                 # TTS 任务 JSON 临时文件
```

---

