"""
ArchitectService - 灵感扩充与结构生成器 (The Architect)

遵循原项目架构: 直接在 services/ 下
"""

import logging
import json
from typing import List, Optional, Dict, Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.novel import (
    NovelProject, StoryNode, NodeType, NodeStatus, CharacterAgent, AgentRole
)
from src.services.novel_graph import StoryGraphService

logger = logging.getLogger(__name__)


class ArchitectService:
    """灵感扩充与结构生成器"""

    EXPAND_PREMISE_PROMPT = """你是一位专业的小说策划师。请将以下一句话故事梗概扩展为更详细的故事线。

【输入梗概】{premise}
【类型】{genre}
【世界观设定】{world_setting}

请输出JSON格式：
{{"logline": "3-5句话的故事简介", "theme": "核心主题", "tone": "基调", "unique_selling_point": "独特卖点", "target_audience": "目标读者"}}"""

    GENERATE_STRUCTURE_PROMPT = """你是一位资深的小说架构师。请根据以下故事信息，生成完整的{structure_type}结构大纲。

【故事梗概】{logline}
【类型】{genre}
【主题】{theme}
【目标字数】{target_word_count}字
【输出语言】{language}

{style_prompt}

**核心约束（必须严格遵守）**：
1. 所有章节标题必须使用{language}，格式为"第X章 标题内容"
2. 每个章节必须围绕主角展开，主角必须参与或推动情节
3. 每个章节必须推进主线剧情，不能偏离核心故事方向
4. 配角和支线必须服务于主线发展
5. 保持故事节奏和基调一致性

请输出JSON格式的章节大纲数组，每个元素包含：
{{"chapter_number": 序号, "title": "第X章 标题", "summary": "内容摘要（必须体现主角参与）", "key_events": ["事件1"], "characters_involved": ["主角名"], "emotional_beat": "情感节拍", "conflict": "本章冲突", "protagonist_role": "主角在本章的作用", "plot_progression": "对主线的推进", "word_count_estimate": 预估字数}}

请生成{chapter_count}个章节。"""

    GENERATE_CHAPTER_CONTENT_PROMPT = """你是一位专业的小说作家。请根据以下信息创作本章内容。

【小说信息】
- 标题：{novel_title}
- 类型：{genre}
- 主线剧情：{main_plot}

【本章信息】
- 章节：{chapter_title}
- 章节摘要：{chapter_summary}
- 目标字数：{target_words}字

【主角约束】
- 主角：{protagonist}
- 主角出镜要求：本章必须以主角为核心展开
- 视角类型：{pov_type}

【上下文】
- 前章摘要：{previous_summary}
- 后续伏笔：{foreshadowing}

{style_prompt}

**写作要求**：
1. 严格围绕主角展开情节，主角必须是推动情节的核心
2. 本章内容必须推进主线剧情：{main_plot}
3. 保持与前文的连贯性和一致性
4. 为后续情节埋设伏笔
5. 使用{language}创作

请直接输出章节正文内容，不要包含章节标题。"""

    EXTRACT_CHARACTERS_PROMPT = """你是一位角色设计专家。请从以下故事大纲中提取所有主要角色。

【故事梗概】{logline}
【章节大纲】{chapter_summaries}

请输出JSON数组，每个角色包含：
{{"name": "名称", "role": "protagonist/antagonist/supporting/mentor/love_interest", "age": "年龄", "gender": "性别", "occupation": "职业", "background": "背景(100字内)", "personality_traits": [], "goal_short_term": "近期目标", "goal_long_term": "最终目标", "fears": [], "desires": [], "speech_style": "说话风格", "visual_description": "外貌描述"}}"""

    def __init__(self, db: AsyncSession, llm_service=None):
        self.db = db
        self.llm_service = llm_service
        self.graph_service = StoryGraphService(db)

    async def expand_premise(
        self,
        project: NovelProject,
        api_key_id: Optional[UUID] = None,
        model: Optional[str] = None,
    ) -> Dict[str, Any]:
        """扩展核心梗概为详细故事线 (雪花算法 Step 1)"""
        if not project.premise:
            raise ValueError("Project must have a premise")

        prompt = self.EXPAND_PREMISE_PROMPT.format(
            premise=project.premise,
            genre=project.genre or "未指定",
            world_setting=json.dumps(project.world_setting or {}, ensure_ascii=False),
        )

        if self.llm_service:
            response = await self.llm_service.generate(
                prompt=prompt, api_key_id=api_key_id, response_format="json", model=model or "gpt-4o-mini",
            )
            parsed = json.loads(response)
            # 确保result是字典
            if isinstance(parsed, dict):
                result = parsed
            else:
                result = {"logline": str(parsed) if parsed else f"基于'{project.premise}'的扩展故事线"}
        else:
            result = {
                "logline": f"基于'{project.premise}'的扩展故事线",
                "theme": "待定", "tone": "待定",
                "unique_selling_point": "待定", "target_audience": "待定"
            }

        project.logline = result.get("logline") or result.get("story_logline") or project.premise
        if not project.style_matrix:
            project.style_matrix = {}
        project.style_matrix.update({
            "theme": result.get("theme"), "tone": result.get("tone"),
        })
        
        await self.db.commit()
        await self.db.refresh(project)
        return result

    async def generate_structure(
        self,
        project: NovelProject,
        chapter_count: int = 20,
        api_key_id: Optional[UUID] = None,
        model: Optional[str] = None,
        language: str = "简体中文",
        style_prompt: str = "",
    ) -> List[StoryNode]:
        """生成完整的故事结构 (雪花算法 Step 2)"""
        if not project.logline:
            await self.expand_premise(project, api_key_id, model=model)

        prompt = self.GENERATE_STRUCTURE_PROMPT.format(
            structure_type=project.structure_type or "三幕式",
            logline=project.logline,
            genre=project.genre or "未指定",
            theme=project.style_matrix.get("theme", "未指定") if project.style_matrix else "未指定",
            target_word_count=project.target_word_count,
            chapter_count=chapter_count,
            language=language,
            style_prompt=style_prompt,
        )

        if self.llm_service:
            response = await self.llm_service.generate(
                prompt=prompt, api_key_id=api_key_id, response_format="json", model=model or "gpt-4o-mini",
            )
            logger.info(f"LLM响应长度: {len(response) if response else 0}")
            if not response or len(str(response).strip()) == 0:
                raise ValueError("LLM返回空响应，请重试")
            # 清理可能的markdown代码块标记
            response = str(response).strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            response = response.strip()
            try:
                parsed = json.loads(response)
            except json.JSONDecodeError as e:
                logger.error(f"JSON解析失败: {e}, 响应前500字符: {response[:500]}")
                raise ValueError(f"LLM响应不是有效JSON: {str(e)}")
            # 处理不同的JSON响应格式
            if isinstance(parsed, list):
                chapters_data = parsed
            elif isinstance(parsed, dict):
                chapters_data = parsed.get("chapters") or parsed.get("data") or list(parsed.values())[0] if parsed else []
                if not isinstance(chapters_data, list):
                    chapters_data = [parsed]
            else:
                chapters_data = []
        else:
            chapters_data = [
                {"chapter_number": i + 1, "title": f"第{i + 1}章", "summary": f"章节{i + 1}大纲",
                 "key_events": [], "characters_involved": [], "emotional_beat": "neutral",
                 "conflict": "待定", "word_count_estimate": project.target_word_count // chapter_count}
                for i in range(chapter_count)
            ]

        created_nodes = []
        prev_node = None

        for i, chapter in enumerate(chapters_data):
            if not isinstance(chapter, dict):
                logger.warning(f"跳过无效章节数据: {chapter}")
                continue
            node = await self.graph_service.create_node(
                project_id=project.id,
                node_type="chapter",
                title=chapter.get("title", f"第{i + 1}章"),
                content_summary=chapter.get("summary"),
                order_index=i,
                position_x=400,
                position_y=100 + i * 100,
                parent_node_ids=[prev_node.id] if prev_node else None,
                conflict=chapter.get("conflict"),
                emotional_beat=chapter.get("emotional_beat"),
                characters_involved=chapter.get("characters_involved"),
            )
            node.status = NodeStatus.OUTLINED
            await self.db.commit()

            if prev_node:
                await self.graph_service.create_connection(
                    project_id=project.id,
                    from_node_id=prev_node.id,
                    to_node_id=node.id,
                )

            created_nodes.append(node)
            prev_node = node

        from src.models.novel import NovelStatus
        project.status = NovelStatus.OUTLINING
        project.chapter_count = len(created_nodes)
        await self.db.commit()

        logger.info(f"Generated {len(created_nodes)} chapter nodes for project {project.id}")
        return created_nodes

    async def extract_characters(
        self,
        project: NovelProject,
        api_key_id: Optional[UUID] = None,
    ) -> List[CharacterAgent]:
        """从大纲中提取角色 (雪花算法 Step 3)"""
        nodes = await self.graph_service.get_project_nodes(project_id=project.id, node_type="chapter")
        chapter_summaries = "\n".join([
            f"第{n.order_index + 1}章 {n.title}: {n.content_summary}"
            for n in nodes if n.content_summary
        ])

        prompt = self.EXTRACT_CHARACTERS_PROMPT.format(
            logline=project.logline or project.premise,
            chapter_summaries=chapter_summaries,
        )

        if self.llm_service:
            response = await self.llm_service.generate(
                prompt=prompt, api_key_id=api_key_id, response_format="json",
            )
            parsed = json.loads(response)
            # 处理不同的JSON响应格式
            if isinstance(parsed, list):
                characters_data = parsed
            elif isinstance(parsed, dict):
                # 可能是 {"characters": [...]} 或其他格式
                characters_data = parsed.get("characters") or parsed.get("data") or list(parsed.values())[0] if parsed else []
                if not isinstance(characters_data, list):
                    characters_data = [parsed]
            else:
                characters_data = []
        else:
            characters_data = [{"name": "主角", "role": "protagonist", "age": "20-25",
                               "background": "待定", "personality_traits": ["勇敢"],
                               "goal_long_term": "待定", "speech_style": "待定", "visual_description": "待定"}]

        role_mapping = {
            "protagonist": AgentRole.PROTAGONIST, "antagonist": AgentRole.ANTAGONIST,
            "supporting": AgentRole.SUPPORTING, "mentor": AgentRole.MENTOR,
            "love_interest": AgentRole.LOVE_INTEREST,
        }

        created_agents = []
        for char_data in characters_data:
            if not isinstance(char_data, dict):
                logger.warning(f"跳过无效角色数据: {char_data}")
                continue
            agent = CharacterAgent(
                project_id=project.id,
                name=char_data.get("name"),
                role=role_mapping.get(char_data.get("role"), AgentRole.SUPPORTING),
                age=char_data.get("age"), gender=char_data.get("gender"),
                occupation=char_data.get("occupation"), background=char_data.get("background"),
                personality_traits=char_data.get("personality_traits"),
                goal_short_term=char_data.get("goal_short_term"),
                goal_long_term=char_data.get("goal_long_term"),
                fears=char_data.get("fears"), desires=char_data.get("desires"),
                speech_style=char_data.get("speech_style"),
                visual_description=char_data.get("visual_description"),
            )
            self.db.add(agent)
            created_agents.append(agent)

        await self.db.commit()
        for agent in created_agents:
            await self.db.refresh(agent)

        logger.info(f"Extracted {len(created_agents)} characters for project {project.id}")
        return created_agents

    async def snowflake_expand(
        self,
        project: NovelProject,
        target_level: str = "chapter",
        chapter_count: int = 20,
        api_key_id: Optional[UUID] = None,
        model: Optional[str] = None,
        premise_override: Optional[str] = None,
        language: str = "简体中文",
        style_prompt: str = "",
    ) -> Dict[str, Any]:
        """完整的雪花算法扩展流程"""
        results = {
            "premise_expanded": False, "structure_generated": False,
            "characters_extracted": False, "nodes_created": 0, "characters_created": 0,
            "model_used": model,
        }

        # 如果提供了premise_override，更新项目梗概
        if premise_override and premise_override != project.premise:
            project.premise = premise_override
            await self.db.commit()

        if project.premise and not project.logline:
            await self.expand_premise(project, api_key_id, model=model)
            results["premise_expanded"] = True

        if target_level == "premise":
            return results

        existing_chapters = await self.graph_service.get_project_nodes(project_id=project.id, node_type="chapter")
        if not existing_chapters:
            chapters = await self.generate_structure(project, chapter_count, api_key_id, model=model, language=language, style_prompt=style_prompt)
            results["structure_generated"] = True
            results["nodes_created"] = len(chapters)

        from sqlalchemy import select
        char_query = select(CharacterAgent).where(CharacterAgent.project_id == project.id)
        char_result = await self.db.execute(char_query)
        existing_chars = list(char_result.scalars().all())

        if not existing_chars:
            characters = await self.extract_characters(project, api_key_id)
            results["characters_extracted"] = True
            results["characters_created"] = len(characters)

        return results
