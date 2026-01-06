"""
故事节点 API 路由

遵循原项目架构: 直接在 api/v1/ 下
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user_required, get_db
from src.api.schemas.novel import (
    StoryNodeCreate,
    StoryNodeUpdate,
    StoryNodeResponse,
    NodeConnectionCreate,
    NodeConnectionResponse,
    BatchPositionUpdate,
    BranchCreateRequest,
    CritiqueRequest,
    CritiqueResultResponse,
    RevisionSuggestionsResponse,
)
from src.models.user import User
from src.services.novel_graph import StoryGraphService
from src.services.novel_critic import CriticService

router = APIRouter()


@router.post("/nodes", response_model=StoryNodeResponse, status_code=status.HTTP_201_CREATED)
async def create_story_node(
    data: StoryNodeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """创建故事节点"""
    service = StoryGraphService(db)
    node = await service.create_node(
        project_id=UUID(data.project_id),
        node_type=data.node_type,
        title=data.title,
        content_summary=data.content_summary,
        order_index=data.order_index,
        position_x=data.position_x,
        position_y=data.position_y,
        parent_node_ids=[UUID(pid) for pid in data.parent_node_ids] if data.parent_node_ids else None,
        characters_involved=data.characters_involved,
        location=data.location,
        time_setting=data.time_setting,
        conflict=data.conflict,
        goal=data.goal,
        emotional_beat=data.emotional_beat,
    )
    return StoryNodeResponse.model_validate(node)


@router.get("/nodes/{node_id}", response_model=StoryNodeResponse)
async def get_story_node(
    node_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取故事节点详情"""
    service = StoryGraphService(db)
    node = await service.get_node(node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    return StoryNodeResponse.model_validate(node)


@router.patch("/nodes/{node_id}", response_model=StoryNodeResponse)
async def update_story_node(
    node_id: UUID,
    data: StoryNodeUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """更新故事节点"""
    service = StoryGraphService(db)
    node = await service.update_node(node_id, **data.model_dump(exclude_unset=True))
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    return StoryNodeResponse.model_validate(node)


@router.delete("/nodes/{node_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_story_node(
    node_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """删除故事节点"""
    service = StoryGraphService(db)
    success = await service.delete_node(node_id)
    if not success:
        raise HTTPException(status_code=404, detail="Node not found")


@router.post("/nodes/batch-positions")
async def batch_update_node_positions(
    data: BatchPositionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """批量更新节点位置 (Vue Flow拖拽后)"""
    service = StoryGraphService(db)
    count = await service.batch_update_positions(data.updates)
    return {"updated": count}


@router.post("/connections", response_model=NodeConnectionResponse, status_code=status.HTTP_201_CREATED)
async def create_node_connection(
    data: NodeConnectionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """创建节点连接"""
    service = StoryGraphService(db)
    connection = await service.create_connection(
        project_id=UUID(data.project_id),
        from_node_id=UUID(data.from_node_id),
        to_node_id=UUID(data.to_node_id),
        connection_type=data.connection_type,
        condition=data.condition,
        label=data.label,
    )
    return NodeConnectionResponse.model_validate(connection)


@router.delete("/connections/{connection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_node_connection(
    connection_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """删除节点连接"""
    service = StoryGraphService(db)
    success = await service.delete_connection(connection_id)
    if not success:
        raise HTTPException(status_code=404, detail="Connection not found")


@router.post("/nodes/{node_id}/branch")
async def create_story_branch(
    node_id: UUID,
    data: BranchCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """从节点创建分支 (A/B测试不同剧情)"""
    service = StoryGraphService(db)
    try:
        branches = await service.create_branch(node_id, data.branch_count)
        return {
            "message": f"Created {len(branches)} branch nodes",
            "branches": [{"id": str(b.id), "title": b.title} for b in branches],
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/nodes/{node_id}/select-branch")
async def select_story_branch(
    node_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """选择分支作为激活分支"""
    service = StoryGraphService(db)
    try:
        node = await service.select_branch(node_id)
        return {"message": "Branch selected", "node_id": str(node.id)}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/nodes/{node_id}/chain")
async def get_story_node_chain(
    node_id: UUID,
    direction: str = "forward",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取节点链 (用于生成连续文本)"""
    service = StoryGraphService(db)
    chain = await service.get_node_chain(node_id, direction)
    return {
        "chain": [
            {"id": str(n.id), "title": n.title, "order": n.order_index}
            for n in chain
        ]
    }


@router.post("/nodes/{node_id}/generate")
async def generate_node_content(
    node_id: UUID,
    data: CritiqueRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """AI生成节点内容"""
    from src.models.novel import NovelProject
    from src.services.api_key import APIKeyService
    from src.services.provider.factory import ProviderFactory
    
    graph_service = StoryGraphService(db)
    node = await graph_service.get_node(node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    
    # 获取项目信息
    project = await db.get(NovelProject, node.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # 创建LLM服务
    if not data.api_key_id:
        raise HTTPException(status_code=400, detail="API密钥不能为空")
    
    try:
        api_key_service = APIKeyService(db)
        api_key = await api_key_service.get_api_key_by_id(data.api_key_id, str(current_user.id))
        llm_provider = ProviderFactory.create(
            provider=api_key.provider,
            api_key=api_key.get_api_key(),
            base_url=api_key.base_url,
            max_concurrency=5
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"API密钥无效: {str(e)}")
    
    # 构建生成提示
    prompt = f"""你是一位专业小说作家。请为以下章节生成精彩的内容：

**小说标题**: {project.title}
**故事梗概**: {project.premise or '暂无'}
**章节标题**: {node.title}
**章节简介**: {node.content_summary or '暂无'}

要求：
1. 内容生动有趣，符合故事风格
2. 字数约800-1500字
3. 包含场景描写、人物对话、心理活动
4. 推动剧情发展

请直接输出章节内容，不需要额外的标题或说明。"""

    try:
        model = getattr(data, 'model', None) or 'DeepSeek-V3'
        response = await llm_provider.completions(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )
        # 提取内容 - 处理各种响应格式
        content = ""
        if hasattr(response, 'choices') and response.choices:
            # OpenAI 风格响应对象
            content = response.choices[0].message.content or ""
        elif isinstance(response, dict):
            content = response.get("content", "") or response.get("choices", [{}])[0].get("message", {}).get("content", "")
        else:
            content = str(response)
        
        # 清理内容（移除可能的标题标记）
        if content.startswith("**章节内容**："):
            content = content[len("**章节内容**："):].strip()
        
        # 更新节点内容
        node.generated_text = content
        node.word_count = len(content)
        node.status = 'draft'
        await db.commit()
        
        return {
            "success": True,
            "content": content,
            "word_count": len(content)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post("/nodes/{node_id}/critique", response_model=CritiqueResultResponse)
async def critique_story_node(
    node_id: UUID,
    data: CritiqueRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """对节点进行AI评审"""
    graph_service = StoryGraphService(db)
    node = await graph_service.get_node(node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    
    if not node.generated_text:
        raise HTTPException(status_code=400, detail="Node has no content to critique")

    critic = CriticService(db)
    result = await critic.comprehensive_review(
        node=node,
        api_key_id=UUID(data.api_key_id) if data.api_key_id else None,
    )
    return result


@router.get("/nodes/{node_id}/suggestions", response_model=RevisionSuggestionsResponse)
async def get_node_suggestions(
    node_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取节点的修改建议"""
    graph_service = StoryGraphService(db)
    node = await graph_service.get_node(node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")

    critic = CriticService(db)
    return await critic.get_revision_suggestions(node)
