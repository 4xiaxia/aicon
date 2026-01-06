"""
NovelProjectService - 小说项目管理服务

遵循原项目架构: 直接在 services/ 下，与 project.py 等同级
"""

import logging
from typing import List, Optional, Dict, Any
from uuid import UUID

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.novel import (
    NovelProject, NovelStatus, StoryNode, NodeStatus,
    CharacterAgent, PlotTemplate, NovelPublication
)

logger = logging.getLogger(__name__)


class NovelProjectService:
    """小说项目管理服务"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_project(
        self,
        user_id: UUID,
        title: str,
        premise: Optional[str] = None,
        genre: Optional[str] = None,
        sub_genres: Optional[List[str]] = None,
        world_setting: Optional[Dict] = None,
        style_matrix: Optional[Dict] = None,
        target_word_count: int = 100000,
        structure_type: str = "three_act",
    ) -> NovelProject:
        """创建新的小说项目"""
        project = NovelProject(
            user_id=user_id,
            title=title,
            premise=premise,
            genre=genre,
            sub_genres=sub_genres,
            world_setting=world_setting,
            style_matrix=style_matrix,
            target_word_count=target_word_count,
            structure_type=structure_type,
            status=NovelStatus.DRAFT,
        )
        self.db.add(project)
        await self.db.commit()
        await self.db.refresh(project)
        logger.info(f"Created novel project: {project.id} - {title}")
        return project

    async def get_project(self, project_id: UUID, user_id: Optional[UUID] = None) -> Optional[NovelProject]:
        """获取项目详情"""
        query = select(NovelProject).where(NovelProject.id == project_id)
        if user_id:
            query = query.where(NovelProject.user_id == user_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_project_with_relations(self, project_id: UUID) -> Optional[NovelProject]:
        """获取项目及其关联数据"""
        query = (
            select(NovelProject)
            .where(NovelProject.id == project_id)
            .options(
                selectinload(NovelProject.story_nodes),
                selectinload(NovelProject.character_agents),
                selectinload(NovelProject.plot_templates),
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def list_projects(
        self,
        user_id: UUID,
        status: Optional[NovelStatus] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[NovelProject]:
        """获取用户的项目列表"""
        query = select(NovelProject).where(NovelProject.user_id == user_id)
        if status:
            query = query.where(NovelProject.status == status)
        query = query.order_by(NovelProject.updated_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update_project(
        self,
        project_id: UUID,
        user_id: UUID,
        **kwargs
    ) -> Optional[NovelProject]:
        """更新项目"""
        project = await self.get_project(project_id, user_id)
        if not project:
            return None
        
        allowed_fields = {
            'title', 'premise', 'logline', 'world_setting', 'genre', 
            'sub_genres', 'target_word_count', 'style_matrix', 
            'reference_novels', 'structure_type', 'status'
        }
        
        for key, value in kwargs.items():
            if key in allowed_fields and value is not None:
                if key == 'status' and isinstance(value, str):
                    value = NovelStatus(value)
                setattr(project, key, value)
        
        await self.db.commit()
        await self.db.refresh(project)
        return project

    async def delete_project(self, project_id: UUID, user_id: UUID) -> bool:
        """删除项目及其关联数据"""
        project = await self.get_project(project_id, user_id)
        if not project:
            return False
        
        # 删除关联的风格配置（手动处理外键约束）
        try:
            from src.models.novel_style import ProjectStyleConfig
            style_config_query = select(ProjectStyleConfig).where(ProjectStyleConfig.project_id == project_id)
            result = await self.db.execute(style_config_query)
            style_configs = result.scalars().all()
            for config in style_configs:
                await self.db.delete(config)
        except Exception as e:
            logger.warning(f"Error deleting style configs for project {project_id}: {e}")
        
        # 删除项目（cascade会处理story_nodes, character_agents等）
        await self.db.delete(project)
        await self.db.commit()
        logger.info(f"Deleted novel project: {project_id}")
        return True

    async def update_statistics(self, project_id: UUID) -> NovelProject:
        """更新项目统计信息"""
        project = await self.get_project(project_id)
        if not project:
            raise ValueError(f"Project {project_id} not found")

        stats_query = select(
            func.count(StoryNode.id).label('chapter_count'),
            func.coalesce(func.sum(StoryNode.word_count), 0).label('total_words'),
            func.avg(StoryNode.overall_score).label('avg_score')
        ).where(
            and_(
                StoryNode.project_id == project_id,
                StoryNode.node_type == 'chapter',
                StoryNode.status != NodeStatus.EMPTY
            )
        )
        result = await self.db.execute(stats_query)
        stats = result.one()

        project.chapter_count = stats.chapter_count or 0
        project.total_words = stats.total_words or 0
        project.avg_chapter_score = float(stats.avg_score) if stats.avg_score else None

        await self.db.commit()
        await self.db.refresh(project)
        return project

    async def export_to_movie_studio(self, project_id: UUID, user_id: UUID) -> Dict[str, Any]:
        """导出到Movie Studio"""
        project = await self.get_project_with_relations(project_id)
        if not project or project.user_id != user_id:
            raise ValueError("Project not found or access denied")

        chapters_data = []
        for node in project.story_nodes:
            if node.node_type.value == 'chapter' and node.status == NodeStatus.FINAL:
                chapters_data.append({
                    'title': node.title,
                    'content': node.generated_text,
                    'order_index': node.order_index,
                })

        characters_data = []
        for agent in project.character_agents:
            characters_data.append({
                'name': agent.name,
                'role_description': agent.background,
                'visual_traits': agent.visual_description,
                'dialogue_traits': agent.speech_style,
            })

        return {
            'title': project.title,
            'premise': project.premise,
            'world_setting': project.world_setting,
            'chapters': chapters_data,
            'characters': characters_data,
        }

    async def get_project_progress(self, project_id: UUID) -> Dict[str, Any]:
        """获取项目进度统计"""
        project = await self.get_project(project_id)
        if not project:
            return {}

        status_query = select(
            StoryNode.status,
            func.count(StoryNode.id)
        ).where(
            StoryNode.project_id == project_id
        ).group_by(StoryNode.status)
        
        result = await self.db.execute(status_query)
        status_counts = {row[0].value: row[1] for row in result.all()}

        char_query = select(func.count(CharacterAgent.id)).where(
            CharacterAgent.project_id == project_id
        )
        char_result = await self.db.execute(char_query)
        character_count = char_result.scalar() or 0

        return {
            'project_id': str(project_id),
            'status': project.status.value,
            'total_words': project.total_words,
            'target_word_count': project.target_word_count,
            'progress_percentage': round(project.total_words / project.target_word_count * 100, 2) if project.target_word_count > 0 else 0,
            'chapter_count': project.chapter_count,
            'character_count': character_count,
            'avg_score': project.avg_chapter_score,
            'node_status_counts': status_counts,
        }
