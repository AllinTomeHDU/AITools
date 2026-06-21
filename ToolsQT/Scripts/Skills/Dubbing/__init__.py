"""
Skills.Dubbing — 配音子系统。

公开 API：
  CharacterCard     — 角色卡片（QFrame）
  CharacterCardManager    — 角色卡片管理 + 音频预览 + AI 选音 + TTS 生成
  DubbingScriptCard — 配音脚本分段卡片（QFrame）
  DubbingCardManager— 配音脚本卡片管理 + 角色颜色
  DubbingController — 配音总体控制器（统一入口）
  emo_label         — 情绪向量 → 可读标签工具函数
"""

from .CharacterCard import CharacterCard, CharacterCardManager
from .DubbingCard import DubbingScriptCard, DubbingCardManager, emo_label, get_emotion
from .Dubbing import DubbingController
