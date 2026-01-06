"""
故事导演服务 - Story Director Service

核心职责：
1. 维护全局叙事状态（故事进度、角色状态、伏笔管理）
2. 生成章节前注入上下文（前情回顾、本章目标、约束条件）
3. 生成后检查连贯性（剧情推进、角色一致、伏笔回收）
4. 管理剧情节奏（紧张度曲线、高潮低谷分布）
"""

import json
from typing import Dict, List, Optional, Any
from uuid import UUID
from datetime import datetime
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.logging import get_logger
from src.models.novel import NovelProject, StoryNode, CharacterAgent, NodeStatus

logger = get_logger(__name__)


class StoryState:
    """全局故事状态"""
    def __init__(self):
        self.current_chapter: int = 0
        self.total_chapters: int = 0
        self.plot_progress: float = 0.0  # 0-1 主线进度
        self.tension_level: float = 0.3  # 0-1 当前紧张度
        
        # 角色状态追踪
        self.character_states: Dict[str, Dict] = {}  # {name: {location, emotion, knowledge, relationships}}
        
        # 伏笔管理
        self.active_foreshadowing: List[Dict] = []  # 已埋设未回收的伏笔
        self.resolved_foreshadowing: List[Dict] = []  # 已回收的伏笔
        
        # 剧情事件时间线
        self.plot_events: List[Dict] = []  # [{chapter, event, importance, characters_involved}]
        
        # 上一章摘要
        self.previous_chapter_summary: str = ""
        self.previous_chapter_ending: str = ""  # 最后200字


class StoryDirector:
    """
    故事导演 - 统一管理小说创作的全局逻辑
    
    工作流程：
    1. 初始化时加载项目全局状态
    2. 生成章节前：prepare_chapter_context()
    3. 生成章节后：validate_and_update()
    4. 提供剧情建议：suggest_next_plot()
    """
    
    def __init__(self, db: AsyncSession, llm_service=None):
        self.db = db
        self.llm_service = llm_service
        self.state = StoryState()
    
    async def load_project_state(self, project_id: UUID) -> StoryState:
        """加载项目的全局叙事状态"""
        # 获取项目信息
        project_query = select(NovelProject).where(NovelProject.id == project_id)
        result = await self.db.execute(project_query)
        project = result.scalar_one_or_none()
        
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        self.state.total_chapters = project.chapter_count or 20
        
        # 获取所有章节
        chapters_query = select(StoryNode).where(
            and_(
                StoryNode.project_id == project_id,
                StoryNode.node_type == 'chapter'
            )
        ).order_by(StoryNode.order_index)
        
        result = await self.db.execute(chapters_query)
        chapters = list(result.scalars().all())
        
        # 计算当前进度
        completed_chapters = [c for c in chapters if c.generated_text and len(c.generated_text) > 100]
        self.state.current_chapter = len(completed_chapters)
        self.state.plot_progress = self.state.current_chapter / max(self.state.total_chapters, 1)
        
        # 加载角色状态
        await self._load_character_states(project_id)
        
        # 分析已完成章节，提取伏笔和事件
        for chapter in completed_chapters:
            await self._analyze_chapter_for_state(chapter)
        
        # 获取上一章摘要
        if completed_chapters:
            last_chapter = completed_chapters[-1]
            self.state.previous_chapter_summary = last_chapter.content_summary or ""
            self.state.previous_chapter_ending = (last_chapter.generated_text or "")[-300:]
        
        logger.info(f"Loaded story state: {self.state.current_chapter}/{self.state.total_chapters} chapters, {len(self.state.character_states)} characters")
        return self.state
    
    async def _load_character_states(self, project_id: UUID):
        """加载角色当前状态"""
        char_query = select(CharacterAgent).where(CharacterAgent.project_id == project_id)
        result = await self.db.execute(char_query)
        characters = list(result.scalars().all())
        
        for char in characters:
            self.state.character_states[char.name] = {
                "id": str(char.id),
                "role": str(char.role.value) if char.role else "supporting",
                "personality": char.personality_traits or [],
                "background": char.background or "",
                "current_goal": char.goal_short_term or "",
                "last_appearance": None,
                "knowledge": [],  # 角色已知信息
                "relationships": char.relationships or {}
            }
    
    async def _analyze_chapter_for_state(self, chapter: StoryNode):
        """分析章节内容，更新全局状态"""
        if not chapter.generated_text:
            return
        
        # 提取关键事件
        event = {
            "chapter": chapter.order_index,
            "title": chapter.title,
            "summary": chapter.content_summary or "",
            "word_count": chapter.word_count or 0
        }
        self.state.plot_events.append(event)
        
        # 计算紧张度（基于章节位置和内容特征）
        position_ratio = (chapter.order_index or 0) / max(self.state.total_chapters, 1)
        # 三幕式紧张度曲线
        if position_ratio < 0.25:
            base_tension = 0.3 + position_ratio * 0.4
        elif position_ratio < 0.75:
            base_tension = 0.4 + (position_ratio - 0.25) * 0.8
        else:
            base_tension = 0.8 + (position_ratio - 0.75) * 0.8
        self.state.tension_level = min(base_tension, 1.0)
    
    def prepare_chapter_context(
        self,
        chapter_index: int,
        chapter_outline: Dict,
        style_prompt: str = ""
    ) -> str:
        """
        准备章节生成的完整上下文
        
        Returns:
            包含所有必要信息的提示词
        """
        context_parts = []
        
        # 1. 全局故事位置
        act = self._get_story_act(chapter_index)
        context_parts.append(f"""【故事位置】
当前章节：第{chapter_index + 1}章 / 共{self.state.total_chapters}章
故事阶段：{act['name']}（{act['description']}）
剧情进度：{self.state.plot_progress * 100:.0f}%
当前紧张度：{self._tension_description(self.state.tension_level)}
""")
        
        # 2. 前情回顾
        if self.state.previous_chapter_summary:
            context_parts.append(f"""【前情回顾】
{self.state.previous_chapter_summary}

上一章结尾：
「{self.state.previous_chapter_ending}」
""")
        
        # 3. 本章目标
        context_parts.append(f"""【本章目标】
章节标题：{chapter_outline.get('title', f'第{chapter_index + 1}章')}
章节大纲：{chapter_outline.get('summary', '待定')}
关键事件：{', '.join(chapter_outline.get('key_events', ['待定']))}
情感基调：{chapter_outline.get('emotional_beat', '待定')}
核心冲突：{chapter_outline.get('conflict', '待定')}
""")
        
        # 4. 角色约束
        main_chars = [name for name, info in self.state.character_states.items() 
                     if info.get('role') in ['protagonist', 'main']]
        if main_chars:
            context_parts.append(f"""【角色约束】
主要角色：{', '.join(main_chars)}
要求：本章必须有主角参与或推动情节，不能让主角消失。
""")
            
            # 添加角色当前状态
            for char_name in main_chars[:3]:
                char_info = self.state.character_states.get(char_name, {})
                if char_info:
                    context_parts.append(f"- {char_name}：{char_info.get('current_goal', '追求目标中')}")
        
        # 5. 伏笔提醒
        if self.state.active_foreshadowing:
            context_parts.append(f"""【伏笔管理】
待回收伏笔（{len(self.state.active_foreshadowing)}个）：
""")
            for fs in self.state.active_foreshadowing[:3]:
                context_parts.append(f"- {fs.get('description', '未知伏笔')}（埋设于第{fs.get('chapter', '?')}章）")
        
        # 6. 剧情方向约束
        context_parts.append(f"""【创作约束】
1. 必须承接上一章结尾，保持叙事连贯
2. 本章结束时必须推进主线剧情
3. 不要引入与主线无关的新角色或支线
4. 保持角色性格和说话方式一致
5. 结尾要有悬念或转折，吸引继续阅读
""")
        
        # 7. 风格提示
        if style_prompt:
            context_parts.append(f"""【写作风格】
{style_prompt}
""")
        
        return "\n".join(context_parts)
    
    def _get_story_act(self, chapter_index: int) -> Dict:
        """根据章节位置判断故事阶段（三幕式）"""
        ratio = chapter_index / max(self.state.total_chapters - 1, 1)
        
        if ratio < 0.25:
            return {
                "name": "第一幕·开篇",
                "description": "建立世界观，介绍主角，设置核心冲突",
                "goals": ["介绍主角背景", "建立故事世界", "引出核心矛盾"]
            }
        elif ratio < 0.5:
            return {
                "name": "第一幕·发展",
                "description": "深化冲突，主角踏上旅程，遭遇初次挫折",
                "goals": ["深化角色关系", "遭遇第一次危机", "展示主角性格"]
            }
        elif ratio < 0.75:
            return {
                "name": "第二幕·高潮铺垫",
                "description": "冲突升级，主角面临最大考验，黑暗时刻",
                "goals": ["冲突全面爆发", "主角陷入绝境", "揭示关键真相"]
            }
        else:
            return {
                "name": "第三幕·高潮与结局",
                "description": "最终对决，解决冲突，完成角色弧线",
                "goals": ["最终对决", "解决核心冲突", "角色完成蜕变"]
            }
    
    def _tension_description(self, level: float) -> str:
        """将紧张度数值转为描述"""
        if level < 0.3:
            return "平静（日常描写为主）"
        elif level < 0.5:
            return "微紧张（暗流涌动）"
        elif level < 0.7:
            return "紧张（冲突显现）"
        elif level < 0.9:
            return "高度紧张（危机逼近）"
        else:
            return "极度紧张（高潮时刻）"
    
    async def validate_chapter(
        self,
        chapter_content: str,
        chapter_outline: Dict,
        api_key_id: str = None
    ) -> Dict[str, Any]:
        """
        验证生成的章节内容
        
        Returns:
            {
                "valid": bool,
                "issues": List[str],
                "suggestions": List[str],
                "continuity_score": float
            }
        """
        issues = []
        suggestions = []
        
        # 1. 基本检查
        if len(chapter_content) < 500:
            issues.append("章节内容过短，建议扩展到1000字以上")
        
        # 2. 角色出场检查
        main_chars = [name for name, info in self.state.character_states.items() 
                     if info.get('role') in ['protagonist', 'main']]
        missing_chars = [name for name in main_chars if name not in chapter_content]
        if missing_chars:
            issues.append(f"主角 {', '.join(missing_chars)} 在本章未出场")
        
        # 3. 连贯性检查（检查是否承接上一章）
        if self.state.previous_chapter_ending:
            # 简单检查：上一章提到的关键词是否在本章出现
            last_words = self.state.previous_chapter_ending[-100:]
            # 这里可以用LLM做更智能的连贯性检查
        
        # 4. 结尾检查
        ending = chapter_content[-200:]
        if not any(word in ending for word in ['？', '！', '...', '……', '却', '但', '然而']):
            suggestions.append("建议章节结尾增加悬念或转折")
        
        # 计算连贯性分数
        continuity_score = 1.0 - (len(issues) * 0.2)
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "suggestions": suggestions,
            "continuity_score": max(0, continuity_score)
        }
    
    async def update_state_after_chapter(
        self,
        chapter: StoryNode,
        chapter_content: str
    ):
        """章节生成后更新全局状态"""
        # 更新进度
        self.state.current_chapter = (chapter.order_index or 0) + 1
        self.state.plot_progress = self.state.current_chapter / max(self.state.total_chapters, 1)
        
        # 更新上一章信息
        self.state.previous_chapter_summary = chapter.content_summary or ""
        self.state.previous_chapter_ending = chapter_content[-300:] if chapter_content else ""
        
        # 更新紧张度
        await self._analyze_chapter_for_state(chapter)
        
        logger.info(f"Updated story state after chapter {self.state.current_chapter}")
    
    def get_narrative_status(self) -> Dict:
        """获取当前叙事状态摘要"""
        return {
            "progress": f"{self.state.current_chapter}/{self.state.total_chapters}",
            "plot_progress_percent": f"{self.state.plot_progress * 100:.0f}%",
            "tension_level": self._tension_description(self.state.tension_level),
            "active_characters": len(self.state.character_states),
            "pending_foreshadowing": len(self.state.active_foreshadowing),
            "story_act": self._get_story_act(self.state.current_chapter)["name"]
        }
