"""
StoryAlchemist 小说创作系统 API Schema

遵循原项目架构风格
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field, field_validator


# ==================== Enums (字符串形式用于API) ====================

class NovelStatusEnum:
    DRAFT = "draft"
    OUTLINING = "outlining"
    WRITING = "writing"
    REVIEWING = "reviewing"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class NodeTypeEnum:
    PREMISE = "premise"
    ACT = "act"
    CHAPTER = "chapter"
    SCENE = "scene"
    BEAT = "beat"
    BRANCH = "branch"
    MERGE = "merge"


class NodeStatusEnum:
    EMPTY = "empty"
    OUTLINED = "outlined"
    DRAFT = "draft"
    SIMULATING = "simulating"
    REVIEWING = "reviewing"
    REVISION_NEEDED = "revision_needed"
    APPROVED = "approved"
    FINAL = "final"


class AgentRoleEnum:
    PROTAGONIST = "protagonist"
    ANTAGONIST = "antagonist"
    SUPPORTING = "supporting"
    MENTOR = "mentor"
    LOVE_INTEREST = "love_interest"


# ==================== Project Schemas ====================

class NovelProjectCreate(BaseModel):
    """创建小说项目请求"""
    title: str = Field(..., min_length=1, max_length=255, description="项目标题")
    premise: Optional[str] = Field(None, description="核心梗概(一句话故事)")
    genre: Optional[str] = Field(None, description="类型(玄幻/科幻/都市等)")
    sub_genres: Optional[List[str]] = Field(None, description="子类型标签")
    world_setting: Optional[Dict[str, Any]] = Field(None, description="世界观设定")
    style_matrix: Optional[Dict[str, Any]] = Field(None, description="风格矩阵")
    target_word_count: int = Field(100000, ge=1000, description="目标字数")
    structure_type: str = Field("three_act", description="结构类型: three_act/hero_journey/custom")


class NovelProjectUpdate(BaseModel):
    """更新小说项目请求"""
    title: Optional[str] = None
    premise: Optional[str] = None
    logline: Optional[str] = None
    genre: Optional[str] = None
    sub_genres: Optional[List[str]] = None
    world_setting: Optional[Dict[str, Any]] = None
    style_matrix: Optional[Dict[str, Any]] = None
    reference_novels: Optional[Dict[str, Any]] = None
    target_word_count: Optional[int] = None
    structure_type: Optional[str] = None
    status: Optional[str] = None


class NovelProjectResponse(BaseModel):
    """小说项目响应"""
    id: str
    title: str
    premise: Optional[str] = None
    logline: Optional[str] = None
    genre: Optional[str] = None
    sub_genres: Optional[List[str]] = None
    world_setting: Optional[Dict[str, Any]] = None
    style_matrix: Optional[Dict[str, Any]] = None
    target_word_count: int
    structure_type: str
    status: str
    chapter_count: int
    total_words: int
    avg_chapter_score: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    @field_validator("id", mode="before")
    @classmethod
    def convert_uuid(cls, v):
        if isinstance(v, UUID):
            return str(v)
        return v

    class Config:
        from_attributes = True


class NovelProjectProgressResponse(BaseModel):
    """项目进度响应"""
    project_id: str
    status: str
    total_words: int
    target_word_count: int
    progress_percentage: float
    chapter_count: int
    character_count: int
    avg_score: Optional[float] = None
    node_status_counts: Dict[str, int] = {}


# ==================== Story Node Schemas ====================

class StoryNodeCreate(BaseModel):
    """创建故事节点请求"""
    project_id: str
    node_type: str = Field(..., description="节点类型: premise/act/chapter/scene/beat/branch")
    title: Optional[str] = None
    content_summary: Optional[str] = Field(None, description="内容摘要")
    order_index: int = 0
    position_x: float = 0
    position_y: float = 0
    parent_node_ids: Optional[List[str]] = None
    characters_involved: Optional[List[str]] = None
    location: Optional[str] = None
    time_setting: Optional[str] = None
    conflict: Optional[str] = None
    goal: Optional[str] = None
    emotional_beat: Optional[str] = None


class StoryNodeUpdate(BaseModel):
    """更新故事节点请求"""
    title: Optional[str] = None
    content_summary: Optional[str] = None
    generated_text: Optional[str] = None
    characters_involved: Optional[List[str]] = None
    location: Optional[str] = None
    time_setting: Optional[str] = None
    conflict: Optional[str] = None
    goal: Optional[str] = None
    obstacle: Optional[str] = None
    outcome: Optional[str] = None
    emotional_beat: Optional[str] = None
    foreshadowing_plant: Optional[List[Dict]] = None
    foreshadowing_payoff: Optional[List[Dict]] = None
    position_x: Optional[float] = None
    position_y: Optional[float] = None
    status: Optional[str] = None
    generation_config: Optional[Dict[str, Any]] = None


class StoryNodeResponse(BaseModel):
    """故事节点响应"""
    id: str
    project_id: str
    node_type: str
    title: Optional[str] = None
    content_summary: Optional[str] = None
    generated_text: Optional[str] = None
    word_count: int = 0
    order_index: int
    status: str
    scores: Optional[Dict[str, float]] = None
    overall_score: Optional[float] = None
    critique_comments: Optional[str] = None
    position_x: float
    position_y: float
    emotional_beat: Optional[str] = None
    characters_involved: Optional[List[str]] = None
    location: Optional[str] = None
    conflict: Optional[str] = None
    is_active_branch: bool = True
    version: int = 1
    created_at: datetime
    updated_at: datetime

    @field_validator("id", "project_id", mode="before")
    @classmethod
    def convert_uuid(cls, v):
        if isinstance(v, UUID):
            return str(v)
        return v

    class Config:
        from_attributes = True


# ==================== Node Connection Schemas ====================

class NodeConnectionCreate(BaseModel):
    """创建节点连接请求"""
    project_id: str
    from_node_id: str
    to_node_id: str
    connection_type: str = Field("sequence", description="连接类型: sequence/branch/merge/condition")
    condition: Optional[str] = None
    label: Optional[str] = None


class NodeConnectionResponse(BaseModel):
    """节点连接响应"""
    id: str
    from_node_id: str
    to_node_id: str
    connection_type: str
    label: Optional[str] = None
    animated: bool = False

    @field_validator("id", "from_node_id", "to_node_id", mode="before")
    @classmethod
    def convert_uuid(cls, v):
        if isinstance(v, UUID):
            return str(v)
        return v

    class Config:
        from_attributes = True


# ==================== Vue Flow Graph Schemas ====================

class VueFlowNode(BaseModel):
    """Vue Flow节点格式"""
    id: str
    type: str
    position: Dict[str, float]
    data: Dict[str, Any]


class VueFlowEdge(BaseModel):
    """Vue Flow连线格式"""
    id: str
    source: str
    target: str
    type: Optional[str] = None
    label: Optional[str] = None
    animated: bool = False


class StoryGraphResponse(BaseModel):
    """故事节点图响应 (Vue Flow格式)"""
    nodes: List[VueFlowNode]
    edges: List[VueFlowEdge]


# ==================== Character Agent Schemas ====================

class CharacterAgentCreate(BaseModel):
    """创建角色智能体请求"""
    project_id: str
    name: str = Field(..., min_length=1, max_length=100)
    role: str = Field("supporting", description="剧情角色: protagonist/antagonist/supporting/mentor/love_interest")
    aliases: Optional[List[str]] = None
    age: Optional[str] = None
    gender: Optional[str] = None
    occupation: Optional[str] = None
    background: Optional[str] = Field(None, description="背景故事")
    personality_traits: Optional[List[str]] = None
    personality_prompt: Optional[str] = Field(None, description="详细性格Prompt(用于LLM扮演)")
    values: Optional[Dict[str, float]] = Field(None, description="价值观权重")
    fears: Optional[List[str]] = None
    desires: Optional[List[str]] = None
    speech_style: Optional[str] = None
    behavior_patterns: Optional[Dict[str, Any]] = None
    goal_short_term: Optional[str] = None
    goal_long_term: Optional[str] = None
    visual_description: Optional[str] = None
    visual_traits: Optional[Dict[str, Any]] = None


class CharacterAgentUpdate(BaseModel):
    """更新角色智能体请求"""
    name: Optional[str] = None
    role: Optional[str] = None
    aliases: Optional[List[str]] = None
    age: Optional[str] = None
    gender: Optional[str] = None
    occupation: Optional[str] = None
    background: Optional[str] = None
    personality_traits: Optional[List[str]] = None
    personality_prompt: Optional[str] = None
    values: Optional[Dict[str, float]] = None
    fears: Optional[List[str]] = None
    desires: Optional[List[str]] = None
    speech_style: Optional[str] = None
    behavior_patterns: Optional[Dict[str, Any]] = None
    goal_short_term: Optional[str] = None
    goal_long_term: Optional[str] = None
    visual_description: Optional[str] = None
    visual_traits: Optional[Dict[str, Any]] = None
    current_state: Optional[Dict[str, Any]] = None
    inventory: Optional[Dict[str, Any]] = None
    relationships: Optional[Dict[str, str]] = None
    memory_buffer: Optional[List[Dict]] = None


class CharacterAgentResponse(BaseModel):
    """角色智能体响应"""
    id: str
    project_id: str
    name: str
    role: str
    aliases: Optional[List[str]] = None
    age: Optional[str] = None
    gender: Optional[str] = None
    occupation: Optional[str] = None
    background: Optional[str] = None
    personality_traits: Optional[List[str]] = None
    speech_style: Optional[str] = None
    goal_short_term: Optional[str] = None
    goal_long_term: Optional[str] = None
    visual_description: Optional[str] = None
    current_state: Optional[Dict[str, Any]] = None
    relationships: Optional[Dict[str, str]] = None
    appearance_count: int = 0
    dialogue_count: int = 0
    created_at: datetime

    @field_validator("id", "project_id", mode="before")
    @classmethod
    def convert_uuid(cls, v):
        if isinstance(v, UUID):
            return str(v)
        return v

    class Config:
        from_attributes = True


class CharacterFullProfileResponse(BaseModel):
    """角色完整档案响应 (用于Agent扮演)"""
    id: str
    name: str
    aliases: Optional[List[str]] = None
    role: str
    basic_info: Dict[str, Any]
    background: Optional[str] = None
    psychology: Dict[str, Any]
    behavior: Dict[str, Any]
    goals: Dict[str, Any]
    current_state: Optional[Dict[str, Any]] = None
    inventory: Optional[Dict[str, Any]] = None
    relationships: Optional[Dict[str, str]] = None
    memory: Dict[str, Any]
    secrets: Optional[List[Dict]] = None
    visual: Dict[str, Any]
    statistics: Dict[str, int]


# ==================== Generation Request Schemas ====================

class SnowflakeExpandRequest(BaseModel):
    """雪花算法扩展请求"""
    target_level: str = Field("chapter", description="扩展级别: premise/chapter/scene")
    chapter_count: int = Field(20, ge=5, le=100, description="目标章节数")
    api_key_id: Optional[str] = None
    model: Optional[str] = Field(None, description="AI模型名称")
    premise: Optional[str] = Field(None, description="故事梗概（可选，覆盖项目梗概）")
    language: str = Field("简体中文", description="生成语言: 简体中文/繁體中文/English/日本語")


class StructureTemplateRequest(BaseModel):
    """从模板创建结构请求"""
    structure_type: str = Field("three_act", description="模板类型: three_act/hero_journey")


class CritiqueRequest(BaseModel):
    """AI评审请求"""
    api_key_id: Optional[str] = None
    critique_types: Optional[List[str]] = None


class BatchPositionUpdate(BaseModel):
    """批量更新节点位置请求"""
    updates: List[Dict[str, Any]]  # [{id, x, y}, ...]


class BranchCreateRequest(BaseModel):
    """创建分支请求"""
    branch_count: int = Field(2, ge=2, le=5, description="分支数量")


class CharacterStateUpdate(BaseModel):
    """角色状态更新请求"""
    state_update: Dict[str, Any]


class CharacterMemoryAdd(BaseModel):
    """添加角色记忆请求"""
    memory: Dict[str, Any]
    memory_type: str = Field("short_term", description="记忆类型: short_term/long_term")


# ==================== Critique Response Schemas ====================

class CritiqueResultResponse(BaseModel):
    """评审结果响应"""
    scores: Dict[str, float]
    overall_score: float
    passed: bool
    verdict: str
    summary: Optional[str] = None
    strengths: List[str] = []
    weaknesses: List[str] = []
    priority_fixes: List[str] = []
    detailed_feedback: Optional[str] = None


class RevisionSuggestionsResponse(BaseModel):
    """修改建议响应"""
    node_id: str
    current_score: Optional[float]
    status: str
    suggestions: Dict[str, List[str]]
    critique_summary: Optional[str] = None


# ==================== Export Schemas ====================

class ExportToStudioResponse(BaseModel):
    """导出到Movie Studio响应"""
    title: str
    premise: Optional[str] = None
    world_setting: Optional[Dict[str, Any]] = None
    chapters: List[Dict[str, Any]]
    characters: List[Dict[str, Any]]
