"""
Contentspace — 动态内容区。

根据文件类型自动切换视图：
  Page 0: TextEditor    — 文本编辑 + 自动保存 + JSON 高亮
  Page 1: CodeViewer    — 代码查看 + 语法高亮
  Page 2: MediaViewer   — 视频/音频播放
  Page 3: ScriptCardView— 配音脚本卡片列表

公开 API：
  Contentspace  — 内容区协调器
"""

from .Contentspace import Contentspace
