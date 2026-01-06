"""
小说写作风格模型 - 用于存储和管理写作风格模板
"""

from datetime import datetime
from typing import Optional, List
from uuid import uuid4

from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON, Integer, Float, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from src.core.database import Base


class WritingStyle(Base):
    """写作风格模板"""
    __tablename__ = "writing_styles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)  # null表示系统预设
    
    # 基本信息
    name = Column(String(100), nullable=False)  # 风格名称，如"金庸武侠风"
    description = Column(Text)  # 风格描述
    category = Column(String(50))  # 分类：武侠、言情、悬疑、科幻等
    
    # 来源信息
    source_author = Column(String(100))  # 原作者，如"金庸"
    source_works = Column(JSON)  # 参考作品列表，如["天龙八部", "射雕英雄传"]
    
    # 风格特征（AI分析提炼的结果）
    style_features = Column(JSON)  # {
        # "narrative_voice": "第三人称全知视角",
        # "sentence_style": "长短句结合，韵律感强",
        # "dialogue_style": "简洁有力，个性鲜明",
        # "description_style": "意境优美，善用比喻",
        # "pacing": "张弛有度，高潮迭起",
        # "emotional_tone": "豪迈中带细腻",
        # "vocabulary": "古典词汇与现代表达融合"
    # }
    
    # 技巧提炼
    writing_techniques = Column(JSON)  # [
        # {"name": "武功描写", "description": "招式名称诗意化，动作描写电影感"},
        # {"name": "人物塑造", "description": "性格鲜明，成长弧线完整"},
        # {"name": "伏笔设置", "description": "多线埋设，逐步揭晓"}
    # ]
    
    # 示例片段（用于few-shot learning）
    example_excerpts = Column(JSON)  # [
        # {"type": "对话", "content": "..."},
        # {"type": "打斗", "content": "..."},
        # {"type": "景物", "content": "..."}
    # ]
    
    # 生成的系统提示词
    system_prompt = Column(Text)  # 综合风格特征生成的提示词模板
    
    # 向量化相关
    embedding_id = Column(String(100))  # 向量数据库中的ID
    
    # 使用统计
    use_count = Column(Integer, default=0)
    rating = Column(Float, default=0.0)  # 用户评分
    
    # 状态
    is_public = Column(Boolean, default=False)  # 是否公开
    is_system = Column(Boolean, default=False)  # 是否系统预设
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class StyleSample(Base):
    """风格样本 - 用于风格分析的原始文本"""
    __tablename__ = "style_samples"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    style_id = Column(UUID(as_uuid=True), ForeignKey("writing_styles.id"), nullable=False)
    
    title = Column(String(200))  # 样本标题/来源
    content = Column(Text, nullable=False)  # 样本内容
    content_type = Column(String(50))  # 类型：对话/描写/动作/心理等
    word_count = Column(Integer)
    
    # 向量化
    embedding = Column(JSON)  # 向量数据（可选，用于本地存储）
    
    created_at = Column(DateTime, default=datetime.utcnow)


class ProjectStyleConfig(Base):
    """项目风格配置 - 将风格与项目关联"""
    __tablename__ = "project_style_configs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("novel_projects.id", ondelete="CASCADE"), nullable=False)
    style_id = Column(UUID(as_uuid=True), ForeignKey("writing_styles.id", ondelete="SET NULL"), nullable=True)
    
    # 自定义风格调整
    custom_adjustments = Column(JSON)  # 对基础风格的微调
    
    # 主角约束
    protagonist_focus = Column(JSON)  # {
        # "main_protagonist": "工藤新一",
        # "focus_level": 0.8,  # 0-1，主角出镜率
        # "pov_type": "limited",  # limited/omniscient
        # "allowed_povs": ["工藤新一", "毛利兰"]  # 允许的视角
    # }
    
    # 方向约束
    direction_constraints = Column(JSON)  # {
        # "main_plot": "追查黑暗组织真相",
        # "key_milestones": ["发现线索", "揭露阴谋", "最终对决"],
        # "forbidden_elements": ["超自然元素", "穿越"],
        # "required_elements": ["推理", "悬疑"],
        # "tone_consistency": "紧张刺激"
    # }
    
    # 一致性检查规则
    consistency_rules = Column(JSON)  # [
        # {"rule": "主角每章必须出现", "weight": 1.0},
        # {"rule": "剧情必须推进主线", "weight": 0.8}
    # ]
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
