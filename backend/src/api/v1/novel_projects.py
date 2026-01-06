"""
小说项目 API 路由

遵循原项目架构: 直接在 api/v1/ 下，与 movie_characters.py 等同级
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user_required, get_db
from src.api.schemas.novel import (
    NovelProjectCreate,
    NovelProjectUpdate,
    NovelProjectResponse,
    NovelProjectProgressResponse,
    SnowflakeExpandRequest,
    StructureTemplateRequest,
    StoryGraphResponse,
    ExportToStudioResponse,
)
from src.models.user import User
from src.models.novel import NovelStatus
from src.services.novel_project import NovelProjectService
from src.services.novel_architect import ArchitectService
from src.services.novel_graph import StoryGraphService
from src.services.api_key import APIKeyService
from src.services.provider.factory import ProviderFactory

router = APIRouter()


@router.post("", response_model=NovelProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_novel_project(
    data: NovelProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """创建新的小说项目"""
    service = NovelProjectService(db)
    project = await service.create_project(
        user_id=current_user.id,
        title=data.title,
        premise=data.premise,
        genre=data.genre,
        sub_genres=data.sub_genres,
        world_setting=data.world_setting,
        style_matrix=data.style_matrix,
        target_word_count=data.target_word_count,
        structure_type=data.structure_type,
    )
    return NovelProjectResponse.model_validate(project)


@router.get("", response_model=List[NovelProjectResponse])
async def list_novel_projects(
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取小说项目列表"""
    service = NovelProjectService(db)
    status_enum = NovelStatus(status) if status else None
    projects = await service.list_projects(
        user_id=current_user.id,
        status=status_enum,
        skip=skip,
        limit=limit,
    )
    return [NovelProjectResponse.model_validate(p) for p in projects]


@router.get("/{project_id}", response_model=NovelProjectResponse)
async def get_novel_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取小说项目详情"""
    service = NovelProjectService(db)
    project = await service.get_project(project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return NovelProjectResponse.model_validate(project)


@router.patch("/{project_id}", response_model=NovelProjectResponse)
async def update_novel_project(
    project_id: UUID,
    data: NovelProjectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """更新小说项目"""
    service = NovelProjectService(db)
    project = await service.update_project(
        project_id=project_id,
        user_id=current_user.id,
        **data.model_dump(exclude_unset=True),
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return NovelProjectResponse.model_validate(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_novel_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """删除小说项目"""
    service = NovelProjectService(db)
    success = await service.delete_project(project_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")


@router.get("/{project_id}/progress", response_model=NovelProjectProgressResponse)
async def get_novel_project_progress(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取项目进度统计"""
    service = NovelProjectService(db)
    project = await service.get_project(project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return await service.get_project_progress(project_id)


@router.get("/{project_id}/graph", response_model=StoryGraphResponse)
async def get_novel_project_graph(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取项目的完整节点图 (Vue Flow格式)"""
    project_service = NovelProjectService(db)
    project = await project_service.get_project(project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    graph_service = StoryGraphService(db)
    return await graph_service.get_full_graph(project_id)


@router.post("/{project_id}/snowflake-expand")
async def snowflake_expand_novel(
    project_id: UUID,
    data: SnowflakeExpandRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """雪花算法扩展 - 从premise逐步扩展到完整大纲"""
    project_service = NovelProjectService(db)
    project = await project_service.get_project(project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # 创建LLM服务包装器
    llm_service = None
    if data.api_key_id:
        try:
            api_key_service = APIKeyService(db)
            api_key = await api_key_service.get_api_key_by_id(data.api_key_id, str(current_user.id))
            llm_provider = ProviderFactory.create(
                provider=api_key.provider,
                api_key=api_key.get_api_key(),
                base_url=api_key.base_url,
                max_concurrency=5
            )
            llm_service = NovelLLMService(llm_provider)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"API密钥无效: {str(e)}")

    architect = ArchitectService(db, llm_service=llm_service)
    result = await architect.snowflake_expand(
        project=project,
        target_level=data.target_level,
        chapter_count=data.chapter_count,
        api_key_id=UUID(data.api_key_id) if data.api_key_id else None,
        model=data.model,
        premise_override=data.premise,
        language=data.language,
    )
    return result


class NovelLLMService:
    """小说创作LLM服务包装器"""
    
    def __init__(self, provider):
        self.provider = provider
    
    async def generate(self, prompt: str, api_key_id=None, response_format=None, model="gpt-4o-mini"):
        """调用LLM生成内容"""
        messages = [{"role": "user", "content": prompt}]
        kwargs = {}
        if response_format == "json":
            kwargs["response_format"] = {"type": "json_object"}
        
        response = await self.provider.completions(model=model, messages=messages, **kwargs)
        
        # 提取响应内容
        if hasattr(response, 'choices') and response.choices:
            content = response.choices[0].message.content
        elif isinstance(response, dict):
            content = response.get('choices', [{}])[0].get('message', {}).get('content', '')
        else:
            content = str(response)
        
        if not content:
            raise ValueError("LLM返回空响应")
        
        return content


@router.post("/{project_id}/create-structure")
async def create_novel_structure(
    project_id: UUID,
    data: StructureTemplateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """从模板创建故事结构 (三幕式/英雄之旅等)"""
    project_service = NovelProjectService(db)
    project = await project_service.get_project(project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    graph_service = StoryGraphService(db)
    nodes = await graph_service.create_structure_from_template(
        project_id=project_id,
        structure_type=data.structure_type,
    )
    return {
        "message": f"Created {len(nodes)} nodes from {data.structure_type} template",
        "node_count": len(nodes),
    }


@router.post("/{project_id}/export-to-studio", response_model=ExportToStudioResponse)
async def export_novel_to_studio(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """导出到Movie Studio - 将StoryNode转换为Chapter"""
    service = NovelProjectService(db)
    try:
        result = await service.export_to_movie_studio(project_id, current_user.id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
