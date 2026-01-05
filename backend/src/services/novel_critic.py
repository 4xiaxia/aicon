"""
CriticService - 评分与反馈体系 (The Critic)

遵循原项目架构: 直接在 services/ 下
"""

import logging
import json
from typing import List, Optional, Dict, Any, Tuple
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.novel import (
    StoryNode, NodeStatus, NodeCritique, CritiqueType, CharacterAgent
)

logger = logging.getLogger(__name__)


class CriticService:
    """评分与反馈体系"""

    PASS_THRESHOLD = 7.0
    
    SCORE_WEIGHTS = {
        CritiqueType.LOGIC: 0.2,
        CritiqueType.PACING: 0.15,
        CritiqueType.CONFLICT: 0.2,
        CritiqueType.CHARACTER_ARC: 0.15,
        CritiqueType.DIALOGUE: 0.1,
        CritiqueType.HOOK: 0.1,
        CritiqueType.EMOTION: 0.1,
    }

    COMPREHENSIVE_PROMPT = """你是一位资深网文编辑。请对以下章节进行全面评估。

【章节标题】{title}
【章节内容】
{content}

【前情提要】{context}
【角色信息】{characters}

请从以下维度评分（0-10分）并给出综合意见：
1. 逻辑性 (logic), 2. 节奏感 (pacing), 3. 冲突强度 (conflict)
4. 人物塑造 (character), 5. 可读性 (readability), 6. 爽感 (satisfaction)

请输出JSON格式：
{{"scores": {{"logic": 分数, "pacing": 分数, "conflict": 分数, "character": 分数, "readability": 分数, "satisfaction": 分数}}, "overall_score": 综合分数, "passed": true/false, "verdict": "通过/需要小修/需要大改/建议重写", "summary": "一句话总结", "strengths": ["优点"], "weaknesses": ["缺点"], "priority_fixes": ["最需要修改的地方"], "detailed_feedback": "详细修改意见(200字内)"}}"""

    def __init__(self, db: AsyncSession, llm_service=None):
        self.db = db
        self.llm_service = llm_service

    async def comprehensive_review(
        self,
        node: StoryNode,
        context: Optional[str] = None,
        characters: Optional[List[CharacterAgent]] = None,
        api_key_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """综合评审 - 一次性完成所有维度评分"""
        char_info = ""
        if characters:
            char_info = "\n".join([
                f"- {c.name} ({c.role.value}): {c.background or '无背景'}"
                for c in characters
            ])

        prompt = self.COMPREHENSIVE_PROMPT.format(
            title=node.title or f"章节{node.order_index + 1}",
            content=node.generated_text[:8000] if node.generated_text else "无内容",
            context=context or "无前情提要",
            characters=char_info or "无角色信息",
        )

        if self.llm_service:
            response = await self.llm_service.generate(
                prompt=prompt, api_key_id=api_key_id, response_format="json",
            )
            result = json.loads(response)
        else:
            result = {
                "scores": {"logic": 7, "pacing": 7, "conflict": 7, "character": 7, "readability": 8, "satisfaction": 7},
                "overall_score": 7.2, "passed": True, "verdict": "通过",
                "summary": "测试评审", "strengths": ["测试优点"], "weaknesses": ["测试缺点"],
                "priority_fixes": [], "detailed_feedback": "这是测试反馈",
            }

        scores = result.get("scores", {})
        overall = result.get("overall_score", 0)
        passed = result.get("passed", False)

        node.scores = scores
        node.overall_score = overall
        node.critique_comments = result.get("detailed_feedback", "")
        node.status = NodeStatus.APPROVED if passed else NodeStatus.REVISION_NEEDED
        node.revision_count += 1

        await self.db.commit()
        await self.db.refresh(node)

        return result

    async def get_revision_suggestions(
        self,
        node: StoryNode,
        api_key_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """获取详细的修改建议"""
        if not node.critique_comments:
            await self.comprehensive_review(node, api_key_id=api_key_id)

        query = select(NodeCritique).where(NodeCritique.node_id == node.id)
        result = await self.db.execute(query)
        critiques = list(result.scalars().all())

        suggestions = {"priority": [], "recommended": [], "optional": []}

        for critique in critiques:
            if critique.suggestions:
                if critique.score < 5:
                    suggestions["priority"].extend(critique.suggestions)
                elif critique.score < 7:
                    suggestions["recommended"].extend(critique.suggestions)
                else:
                    suggestions["optional"].extend(critique.suggestions)

        return {
            "node_id": str(node.id),
            "current_score": node.overall_score,
            "status": node.status.value,
            "suggestions": suggestions,
            "critique_summary": node.critique_comments,
        }

    async def batch_critique(
        self,
        project_id: UUID,
        node_status: str = "draft",
        api_key_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """批量评审项目中的节点"""
        query = select(StoryNode).where(
            StoryNode.project_id == project_id,
            StoryNode.status == NodeStatus(node_status),
            StoryNode.generated_text.isnot(None),
        )
        result = await self.db.execute(query)
        nodes = list(result.scalars().all())

        char_query = select(CharacterAgent).where(CharacterAgent.project_id == project_id)
        char_result = await self.db.execute(char_query)
        characters = list(char_result.scalars().all())

        results = {"total": len(nodes), "passed": 0, "failed": 0, "scores": []}

        prev_summary = None
        for node in nodes:
            review = await self.comprehensive_review(
                node=node, context=prev_summary,
                characters=characters, api_key_id=api_key_id,
            )
            
            if review.get("passed"):
                results["passed"] += 1
            else:
                results["failed"] += 1
            
            results["scores"].append({
                "node_id": str(node.id), "title": node.title,
                "score": review.get("overall_score"), "verdict": review.get("verdict"),
            })
            prev_summary = node.content_summary

        return results
