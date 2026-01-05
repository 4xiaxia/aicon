"""
StoryAlchemist - 智能小说创作系统数据模型

包含:
- NovelProject: 小说项目
- StoryNode: 故事节点 (ComfyUI风格的节点流)
- CharacterAgent: 角色智能体 (用于自主演练)
- PlotTemplate: 剧情模板 (洗练后的剧情骨架)
- NodeConnection: 节点连接关系
"""

import enum
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Float,
    Boolean,
    ForeignKey,
    Enum,
    JSON,
    Index,
    DateTime,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID, ARRAY
from sqlalchemy.orm import relationship

from src.models.base import BaseModel


# ==================== Enums ====================

class NovelStatus(str, enum.Enum):
    """小说项目状态"""
    DRAFT = "draft"                    # 草稿
    OUTLINING = "outlining"            # 大纲生成中
    WRITING = "writing"                # 写作中
    REVIEWING = "reviewing"            # 审核中
    COMPLETED = "completed"            # 已完成
    ARCHIVED = "archived"              # 已归档


class NodeType(str, enum.Enum):
    """故事节点类型"""
    PREMISE = "premise"                # 核心梗概
    ACT = "act"                        # 幕 (三幕结构)
    CHAPTER = "chapter"                # 章节
    SCENE = "scene"                    # 场景
    BEAT = "beat"                      # 节拍点 (情节转折)
    BRANCH = "branch"                  # 分支节点
    MERGE = "merge"                    # 合并节点


class NodeStatus(str, enum.Enum):
    """节点状态"""
    EMPTY = "empty"                    # 空白 (灰色)
    OUTLINED = "outlined"              # 已有大纲
    DRAFT = "draft"                    # 草稿已生成
    SIMULATING = "simulating"          # 演练中
    REVIEWING = "reviewing"            # 评分审核中
    REVISION_NEEDED = "revision_needed"  # 需要修改 (红色)
    APPROVED = "approved"              # 已通过 (绿色)
    FINAL = "final"                    # 定稿


class AgentRole(str, enum.Enum):
    """角色智能体的剧情角色"""
    PROTAGONIST = "protagonist"        # 主角
    ANTAGONIST = "antagonist"          # 反派
    SUPPORTING = "supporting"          # 配角
    MENTOR = "mentor"                  # 导师
    LOVE_INTEREST = "love_interest"    # 爱情线角色


class CritiqueType(str, enum.Enum):
    """评论类型"""
    PACING = "pacing"                  # 节奏感
    LOGIC = "logic"                    # 逻辑性
    CONFLICT = "conflict"              # 冲突强度
    CHARACTER_ARC = "character_arc"    # 人物弧光
    DIALOGUE = "dialogue"              # 对话质量
    HOOK = "hook"                      # 钩子/悬念
    EMOTION = "emotion"                # 情感调动


# ==================== Models ====================

class NovelProject(BaseModel):
    """
    小说项目 - StoryAlchemist的核心实体
    
    类比 AICON 中的 Project，但专注于小说创作
    """
    __tablename__ = "novel_projects"

    # 基础信息
    user_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("users.id"), nullable=False, comment="用户ID")
    title = Column(String(255), nullable=False, comment="小说标题")
    premise = Column(Text, nullable=True, comment="核心梗概 (一句话故事)")
    logline = Column(Text, nullable=True, comment="故事线 (扩展梗概)")
    
    # 世界观与设定
    world_setting = Column(JSON, nullable=True, comment="世界观设定集")
    genre = Column(String(100), nullable=True, comment="类型 (玄幻/科幻/都市等)")
    sub_genres = Column(ARRAY(String), nullable=True, comment="子类型标签")
    target_word_count = Column(Integer, default=100000, comment="目标字数")
    
    # 风格矩阵 (用于风格迁移和混合)
    style_matrix = Column(JSON, nullable=True, comment="风格矩阵 {'darkness': 0.8, 'humor': 0.2, ...}")
    reference_novels = Column(JSON, nullable=True, comment="参考小说列表 (用于洗练)")
    
    # 结构设定
    structure_type = Column(String(50), default="three_act", comment="结构类型: three_act/hero_journey/custom")
    chapter_count = Column(Integer, default=0, comment="当前章节数")
    
    # 状态
    status = Column(Enum(NovelStatus), default=NovelStatus.DRAFT, comment="项目状态")
    
    # 统计
    total_words = Column(Integer, default=0, comment="当前总字数")
    avg_chapter_score = Column(Float, nullable=True, comment="平均章节评分")
    
    # 关系
    user = relationship("User", backref="novel_projects")
    story_nodes = relationship("StoryNode", back_populates="project", cascade="all, delete-orphan")
    character_agents = relationship("CharacterAgent", back_populates="project", cascade="all, delete-orphan")
    plot_templates = relationship("PlotTemplate", back_populates="project", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_novel_projects_user_id", "user_id"),
        Index("idx_novel_projects_status", "status"),
    )


class StoryNode(BaseModel):
    """
    故事节点 - ComfyUI风格的节点流核心
    
    每个节点代表故事的一个结构单元（幕、章节、场景、节拍点等）
    支持分支剧情和多版本并行
    """
    __tablename__ = "story_nodes"

    project_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("novel_projects.id"), nullable=False, comment="项目ID")
    
    # 节点基础信息
    node_type = Column(Enum(NodeType), nullable=False, comment="节点类型")
    title = Column(String(255), nullable=True, comment="节点标题")
    order_index = Column(Integer, default=0, comment="排序索引")
    
    # 内容
    content_summary = Column(Text, nullable=True, comment="内容摘要 (这一段要讲什么)")
    generated_text = Column(Text, nullable=True, comment="实际生成的正文")
    word_count = Column(Integer, default=0, comment="字数")
    
    # 节点元数据
    characters_involved = Column(ARRAY(String), nullable=True, comment="涉及角色ID列表")
    location = Column(String(255), nullable=True, comment="场景地点")
    time_setting = Column(String(255), nullable=True, comment="时间设定")
    
    # 情节要素
    conflict = Column(Text, nullable=True, comment="主要冲突")
    goal = Column(Text, nullable=True, comment="角色目标")
    obstacle = Column(Text, nullable=True, comment="障碍")
    outcome = Column(Text, nullable=True, comment="结果")
    emotional_beat = Column(String(100), nullable=True, comment="情感节拍 (高潮/低谷/转折)")
    
    # 伏笔管理
    foreshadowing_plant = Column(JSON, nullable=True, comment="埋下的伏笔 [{id, content}]")
    foreshadowing_payoff = Column(JSON, nullable=True, comment="回收的伏笔 [{id, content}]")
    
    # Vue Flow 画布位置
    position_x = Column(Float, default=0, comment="画布X坐标")
    position_y = Column(Float, default=0, comment="画布Y坐标")
    
    # 节点连接 (支持多分支)
    parent_node_ids = Column(ARRAY(PostgreSQLUUID(as_uuid=True)), nullable=True, comment="父节点ID列表")
    
    # 状态与评分
    status = Column(Enum(NodeStatus), default=NodeStatus.EMPTY, comment="节点状态")
    scores = Column(JSON, nullable=True, comment="评分 {'pacing': 8.5, 'logic': 9.0, ...}")
    overall_score = Column(Float, nullable=True, comment="综合评分")
    critique_comments = Column(Text, nullable=True, comment="AI审稿意见")
    revision_count = Column(Integer, default=0, comment="修改次数")
    
    # 版本管理 (分支剧情)
    version = Column(Integer, default=1, comment="版本号")
    is_active_branch = Column(Boolean, default=True, comment="是否为激活的分支")
    branch_from_node_id = Column(PostgreSQLUUID(as_uuid=True), nullable=True, comment="分支来源节点")
    
    # 生成配置
    generation_config = Column(JSON, nullable=True, comment="生成配置 (温度、风格等)")
    prompt_used = Column(Text, nullable=True, comment="使用的Prompt")
    
    # 关系
    project = relationship("NovelProject", back_populates="story_nodes")
    simulation_logs = relationship("SimulationLog", back_populates="node", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_story_nodes_project_id", "project_id"),
        Index("idx_story_nodes_status", "status"),
        Index("idx_story_nodes_order", "project_id", "order_index"),
    )


class NodeConnection(BaseModel):
    """
    节点连接 - 定义节点之间的关系
    
    支持:
    - 顺序连接 (A -> B)
    - 分支连接 (A -> B1, A -> B2)
    - 合并连接 (B1 -> C, B2 -> C)
    """
    __tablename__ = "node_connections"

    project_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("novel_projects.id"), nullable=False)
    from_node_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("story_nodes.id"), nullable=False)
    to_node_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("story_nodes.id"), nullable=False)
    
    # 连接类型
    connection_type = Column(String(50), default="sequence", comment="连接类型: sequence/branch/merge/condition")
    condition = Column(Text, nullable=True, comment="条件表达式 (用于条件分支)")
    label = Column(String(100), nullable=True, comment="连线标签")
    
    # Vue Flow 样式
    animated = Column(Boolean, default=False, comment="是否动画")
    style = Column(JSON, nullable=True, comment="连线样式")

    # 关系
    from_node = relationship("StoryNode", foreign_keys=[from_node_id])
    to_node = relationship("StoryNode", foreign_keys=[to_node_id])

    __table_args__ = (
        Index("idx_node_connections_project", "project_id"),
        Index("idx_node_connections_from", "from_node_id"),
        Index("idx_node_connections_to", "to_node_id"),
    )


class CharacterAgent(BaseModel):
    """
    角色智能体 - 用于自主演练的AI角色
    
    区别于 MovieCharacter (视觉导向)，CharacterAgent 更注重心理模型和行为逻辑
    """
    __tablename__ = "character_agents"

    project_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("novel_projects.id"), nullable=False)
    
    # 基础信息
    name = Column(String(100), nullable=False, comment="角色名称")
    aliases = Column(ARRAY(String), nullable=True, comment="别名/称号")
    role = Column(Enum(AgentRole), default=AgentRole.SUPPORTING, comment="剧情角色")
    
    # 人物设定
    age = Column(String(50), nullable=True, comment="年龄/年龄段")
    gender = Column(String(20), nullable=True, comment="性别")
    occupation = Column(String(100), nullable=True, comment="职业/身份")
    background = Column(Text, nullable=True, comment="背景故事")
    
    # 心理模型 (Agent核心)
    personality_prompt = Column(Text, nullable=True, comment="详细性格Prompt (用于LLM扮演)")
    personality_traits = Column(ARRAY(String), nullable=True, comment="性格特征标签")
    values = Column(JSON, nullable=True, comment="价值观 {'honor': 0.9, 'wealth': 0.3}")
    fears = Column(ARRAY(String), nullable=True, comment="恐惧/弱点")
    desires = Column(ARRAY(String), nullable=True, comment="渴望/动机")
    
    # 行为模式
    speech_style = Column(Text, nullable=True, comment="说话风格/口头禅")
    behavior_patterns = Column(JSON, nullable=True, comment="行为模式 (特定情境下的反应)")
    
    # 目标系统
    goal_short_term = Column(Text, nullable=True, comment="当前章节目标")
    goal_long_term = Column(Text, nullable=True, comment="全书目标")
    
    # 状态追踪 (随剧情更新)
    current_state = Column(JSON, nullable=True, comment="当前状态 {'health': 100, 'mood': 'angry', 'location': '...'}")
    inventory = Column(JSON, nullable=True, comment="持有物品/能力")
    relationships = Column(JSON, nullable=True, comment="人物关系 {'角色B': 'enemy', '角色C': 'lover'}")
    
    # 记忆系统
    memory_buffer = Column(JSON, nullable=True, comment="短期记忆 (最近发生的事)")
    memory_long_term = Column(JSON, nullable=True, comment="长期记忆 (重要事件)")
    secrets = Column(JSON, nullable=True, comment="角色秘密 (其他角色不知道的信息)")
    
    # 视觉描述 (用于后续Movie Studio对接)
    visual_description = Column(Text, nullable=True, comment="外貌描述")
    visual_traits = Column(JSON, nullable=True, comment="视觉特征 (对接MovieCharacter)")
    
    # 统计
    appearance_count = Column(Integer, default=0, comment="出场次数")
    dialogue_count = Column(Integer, default=0, comment="对话次数")
    
    # 关系
    project = relationship("NovelProject", back_populates="character_agents")

    __table_args__ = (
        Index("idx_character_agents_project", "project_id"),
        Index("idx_character_agents_role", "role"),
    )


class PlotTemplate(BaseModel):
    """
    剧情模板 - 洗练后的剧情骨架
    
    从经典小说中提取的"Beat Sheet"，用于基因融合
    """
    __tablename__ = "plot_templates"

    project_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("novel_projects.id"), nullable=True, comment="关联项目(可为空，表示全局模板)")
    user_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("users.id"), nullable=False, comment="创建者")
    
    # 基础信息
    name = Column(String(255), nullable=False, comment="模板名称")
    source_novel = Column(String(255), nullable=True, comment="来源小说")
    genre = Column(String(100), nullable=True, comment="适用类型")
    description = Column(Text, nullable=True, comment="模板描述")
    
    # 剧情骨架
    beat_sheet = Column(JSON, nullable=False, comment="节拍表 [{order, beat_type, description, timing}]")
    structure_type = Column(String(50), default="three_act", comment="结构类型")
    
    # 关键元素
    key_conflicts = Column(JSON, nullable=True, comment="核心冲突模式")
    character_archetypes = Column(JSON, nullable=True, comment="角色原型")
    turning_points = Column(JSON, nullable=True, comment="关键转折点")
    
    # 风格特征
    pacing_curve = Column(JSON, nullable=True, comment="节奏曲线 (张力随章节的变化)")
    emotional_journey = Column(JSON, nullable=True, comment="情感旅程")
    
    # 使用统计
    usage_count = Column(Integer, default=0, comment="使用次数")
    avg_rating = Column(Float, nullable=True, comment="平均评分")
    
    # 是否公开
    is_public = Column(Boolean, default=False, comment="是否公开给其他用户")

    # 关系
    project = relationship("NovelProject", back_populates="plot_templates")
    user = relationship("User", backref="plot_templates")

    __table_args__ = (
        Index("idx_plot_templates_user", "user_id"),
        Index("idx_plot_templates_genre", "genre"),
        Index("idx_plot_templates_public", "is_public"),
    )


class SimulationLog(BaseModel):
    """
    演练日志 - 记录角色互博的过程
    
    用于将Agent对话转化为小说正文
    """
    __tablename__ = "simulation_logs"

    node_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("story_nodes.id"), nullable=False)
    
    # 演练回合
    round_number = Column(Integer, default=1, comment="回合数")
    
    # 参与者
    agent_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("character_agents.id"), nullable=False)
    agent_name = Column(String(100), nullable=False, comment="角色名称(冗余)")
    
    # 内容
    action_type = Column(String(50), nullable=False, comment="动作类型: dialogue/action/thought/narration")
    content = Column(Text, nullable=False, comment="具体内容")
    
    # 元数据
    emotion = Column(String(50), nullable=True, comment="情绪状态")
    target_agent_id = Column(PostgreSQLUUID(as_uuid=True), nullable=True, comment="目标角色ID")
    
    # OOC检测
    is_ooc = Column(Boolean, default=False, comment="是否Out of Character")
    ooc_reason = Column(Text, nullable=True, comment="OOC原因")
    
    # 关系
    node = relationship("StoryNode", back_populates="simulation_logs")
    agent = relationship("CharacterAgent")

    __table_args__ = (
        Index("idx_simulation_logs_node", "node_id"),
        Index("idx_simulation_logs_round", "node_id", "round_number"),
    )


class NodeCritique(BaseModel):
    """
    节点评论 - 多维度评分和反馈
    
    支持多个Critic Agent对同一节点进行评估
    """
    __tablename__ = "node_critiques"

    node_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("story_nodes.id"), nullable=False)
    
    # 评论来源
    critique_type = Column(Enum(CritiqueType), nullable=False, comment="评论类型")
    critic_name = Column(String(100), default="DefaultCritic", comment="评论者名称")
    
    # 评分
    score = Column(Float, nullable=False, comment="评分 (0-10)")
    passed = Column(Boolean, default=False, comment="是否通过")
    
    # 反馈
    feedback = Column(Text, nullable=True, comment="详细反馈")
    suggestions = Column(JSON, nullable=True, comment="修改建议列表")
    highlighted_issues = Column(JSON, nullable=True, comment="高亮问题 [{line, issue}]")
    
    # 关系
    node = relationship("StoryNode", backref="critiques")

    __table_args__ = (
        Index("idx_node_critiques_node", "node_id"),
        Index("idx_node_critiques_type", "critique_type"),
    )


class NovelPublishPlatform(str, enum.Enum):
    """小说发布平台"""
    QIDIAN = "qidian"              # 起点中文网
    FANQIE = "fanqie"              # 番茄小说
    ZONGHENG = "zongheng"          # 纵横中文网
    JJWXC = "jjwxc"                # 晋江文学城
    CUSTOM = "custom"              # 自定义平台
    LOCAL_EXPORT = "local_export"  # 本地导出


class NovelPublishStatus(str, enum.Enum):
    """发布状态"""
    DRAFT = "draft"                # 草稿
    PENDING = "pending"            # 待发布
    PUBLISHING = "publishing"      # 发布中
    PUBLISHED = "published"        # 已发布
    FAILED = "failed"              # 发布失败
    SCHEDULED = "scheduled"        # 定时发布


class NovelExportFormat(str, enum.Enum):
    """导出格式"""
    TXT = "txt"
    EPUB = "epub"
    PDF = "pdf"
    DOCX = "docx"
    MARKDOWN = "markdown"
    HTML = "html"


class NovelPlatformAccount(BaseModel):
    """
    小说平台账号 - 用于发布到各平台
    
    类似 BilibiliAccount，但针对小说平台
    """
    __tablename__ = "novel_platform_accounts"

    user_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # 平台信息
    platform = Column(Enum(NovelPublishPlatform), nullable=False, comment="平台类型")
    platform_name = Column(String(100), nullable=True, comment="自定义平台名称")
    
    # 账号信息
    account_name = Column(String(100), nullable=False, comment="账号昵称/笔名")
    account_id = Column(String(255), nullable=True, comment="平台用户ID")
    
    # 认证信息 (加密存储)
    cookies = Column(Text, nullable=True, comment="登录Cookie (加密)")
    access_token = Column(Text, nullable=True, comment="访问令牌 (加密)")
    refresh_token = Column(Text, nullable=True, comment="刷新令牌 (加密)")
    
    # 状态
    is_active = Column(Boolean, default=True, comment="是否激活")
    last_login_at = Column(DateTime(timezone=True), nullable=True, comment="最后登录时间")
    expires_at = Column(DateTime(timezone=True), nullable=True, comment="认证过期时间")
    
    # 关系
    user = relationship("User", backref="novel_platform_accounts")

    __table_args__ = (
        Index("idx_novel_platform_accounts_user", "user_id"),
        Index("idx_novel_platform_accounts_platform", "platform"),
    )


class NovelPublication(BaseModel):
    """
    小说发布记录 - 跟踪发布到各平台的状态
    """
    __tablename__ = "novel_publications"

    project_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("novel_projects.id"), nullable=False)
    account_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("novel_platform_accounts.id"), nullable=True)
    
    # 发布信息
    platform = Column(Enum(NovelPublishPlatform), nullable=False, comment="平台")
    platform_book_id = Column(String(255), nullable=True, comment="平台上的作品ID")
    platform_book_url = Column(Text, nullable=True, comment="作品链接")
    
    # 发布内容
    published_title = Column(String(255), nullable=False, comment="发布标题")
    published_intro = Column(Text, nullable=True, comment="发布简介")
    published_tags = Column(ARRAY(String), nullable=True, comment="标签")
    cover_image_url = Column(Text, nullable=True, comment="封面图URL")
    
    # 章节追踪
    last_published_node_id = Column(PostgreSQLUUID(as_uuid=True), nullable=True, comment="最后发布的节点ID")
    published_chapter_count = Column(Integer, default=0, comment="已发布章节数")
    published_word_count = Column(Integer, default=0, comment="已发布字数")
    
    # 状态
    status = Column(Enum(NovelPublishStatus), default=NovelPublishStatus.DRAFT, comment="发布状态")
    error_message = Column(Text, nullable=True, comment="错误信息")
    
    # 定时发布
    scheduled_at = Column(DateTime(timezone=True), nullable=True, comment="定时发布时间")
    auto_publish = Column(Boolean, default=False, comment="是否自动发布新章节")
    
    # 统计 (从平台同步)
    view_count = Column(Integer, default=0, comment="阅读量")
    favorite_count = Column(Integer, default=0, comment="收藏数")
    comment_count = Column(Integer, default=0, comment="评论数")
    reward_count = Column(Integer, default=0, comment="打赏数")
    
    # 关系
    project = relationship("NovelProject", backref="publications")
    account = relationship("NovelPlatformAccount", backref="publications")

    __table_args__ = (
        Index("idx_novel_publications_project", "project_id"),
        Index("idx_novel_publications_platform", "platform"),
        Index("idx_novel_publications_status", "status"),
    )


class ChapterPublishRecord(BaseModel):
    """
    章节发布记录 - 单章发布追踪
    """
    __tablename__ = "chapter_publish_records"

    publication_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("novel_publications.id"), nullable=False)
    node_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("story_nodes.id"), nullable=False)
    
    # 发布信息
    chapter_title = Column(String(255), nullable=False, comment="章节标题")
    chapter_number = Column(Integer, nullable=False, comment="章节序号")
    platform_chapter_id = Column(String(255), nullable=True, comment="平台章节ID")
    
    # 状态
    status = Column(Enum(NovelPublishStatus), default=NovelPublishStatus.PENDING, comment="发布状态")
    published_at = Column(DateTime(timezone=True), nullable=True, comment="发布时间")
    error_message = Column(Text, nullable=True, comment="错误信息")
    
    # 内容快照 (发布时的内容备份)
    content_snapshot = Column(Text, nullable=True, comment="发布内容快照")
    word_count = Column(Integer, default=0, comment="字数")
    
    # 关系
    publication = relationship("NovelPublication", backref="chapter_records")
    node = relationship("StoryNode", backref="publish_records")

    __table_args__ = (
        Index("idx_chapter_publish_records_publication", "publication_id"),
        Index("idx_chapter_publish_records_node", "node_id"),
    )


class NovelExport(BaseModel):
    """
    小说导出记录 - 本地导出追踪
    """
    __tablename__ = "novel_exports"

    project_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("novel_projects.id"), nullable=False)
    user_id = Column(PostgreSQLUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # 导出配置
    export_format = Column(Enum(NovelExportFormat), nullable=False, comment="导出格式")
    include_chapters = Column(JSON, nullable=True, comment="包含的章节ID列表 (null=全部)")
    
    # 导出文件
    file_url = Column(Text, nullable=True, comment="导出文件URL (MinIO)")
    file_size = Column(Integer, nullable=True, comment="文件大小(字节)")
    
    # 状态
    status = Column(String(50), default="pending", comment="导出状态: pending/processing/completed/failed")
    error_message = Column(Text, nullable=True, comment="错误信息")
    
    # 关系
    project = relationship("NovelProject", backref="exports")
    user = relationship("User", backref="novel_exports")

    __table_args__ = (
        Index("idx_novel_exports_project", "project_id"),
        Index("idx_novel_exports_user", "user_id"),
    )


# ==================== Export ====================

__all__ = [
    # Enums
    "NovelStatus",
    "NodeType",
    "NodeStatus",
    "AgentRole",
    "CritiqueType",
    "NovelPublishPlatform",
    "NovelPublishStatus",
    "NovelExportFormat",
    # Models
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
