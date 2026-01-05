"""
数据模型模块
"""

from src.models.api_key import APIKey, APIKeyProvider, APIKeyStatus
from src.models.base import Base, BaseModel
from src.models.bgm import BGM, BGMStatus
from src.models.chapter import Chapter, ChapterStatus
from src.models.paragraph import Paragraph, ParagraphAction
from src.models.project import Project, ProjectStatus
from src.models.publish_task import BilibiliAccount, PublishTask, PublishStatus, PublishPlatform
from src.models.sentence import Sentence, SentenceStatus
from src.models.user import User
from src.models.movie import MovieCharacter, MovieScript, MovieScene, MovieShot, ScriptStatus
from src.models.video_task import VideoTask, VideoTaskStatus
from src.models.novel import (
    NovelStatus, NodeType, NodeStatus, AgentRole, CritiqueType,
    NovelPublishPlatform, NovelPublishStatus, NovelExportFormat,
    NovelProject, StoryNode, NodeConnection, CharacterAgent,
    PlotTemplate, SimulationLog, NodeCritique,
    NovelPlatformAccount, NovelPublication, ChapterPublishRecord, NovelExport,
)

__all__ = [
    "Base",
    "BaseModel",
    "User",
    "Project",
    "ProjectStatus",
    "Chapter",
    "ChapterStatus",
    "Paragraph",
    "ParagraphAction",
    "Sentence",
    "SentenceStatus",
    "APIKey",
    "APIKeyStatus",
    "APIKeyProvider",
    "VideoTask",
    "VideoTaskStatus",
    "BGM",
    "BGMStatus",
    "PublishTask",
    "PublishStatus",
    "PublishPlatform",
    "BilibiliAccount",
    "MovieCharacter",
    "MovieScript",
    "MovieScene",
    "MovieShot",
    "ScriptStatus",
    # StoryAlchemist Novel Models
    "NovelStatus",
    "NodeType",
    "NodeStatus",
    "AgentRole",
    "CritiqueType",
    "NovelPublishPlatform",
    "NovelPublishStatus",
    "NovelExportFormat",
    "NovelProject",
    "StoryNode",
    "NodeConnection",
    "CharacterAgent",
    "PlotTemplate",
    "SimulationLog",
    "NodeCritique",
    "NovelPlatformAccount",
    "NovelPublication",
    "ChapterPublishRecord",
    "NovelExport",
]
