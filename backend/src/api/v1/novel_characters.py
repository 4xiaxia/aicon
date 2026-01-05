"""
角色智能体 API 路由

遵循原项目架构: 直接在 api/v1/ 下
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user_required, get_db
from src.api.schemas.novel import (
    CharacterAgentCreate,
    CharacterAgentUpdate,
    CharacterAgentResponse,
    CharacterFullProfileResponse,
    CharacterStateUpdate,
    CharacterMemoryAdd,
)
from src.models.user import User
from src.models.novel import CharacterAgent, AgentRole

router = APIRouter()


@router.post("/characters", response_model=CharacterAgentResponse, status_code=status.HTTP_201_CREATED)
async def create_character_agent(
    data: CharacterAgentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """创建角色智能体"""
    role_mapping = {
        "protagonist": AgentRole.PROTAGONIST,
        "antagonist": AgentRole.ANTAGONIST,
        "supporting": AgentRole.SUPPORTING,
        "mentor": AgentRole.MENTOR,
        "love_interest": AgentRole.LOVE_INTEREST,
    }
    
    character = CharacterAgent(
        project_id=UUID(data.project_id),
        name=data.name,
        role=role_mapping.get(data.role, AgentRole.SUPPORTING),
        aliases=data.aliases,
        age=data.age,
        gender=data.gender,
        occupation=data.occupation,
        background=data.background,
        personality_traits=data.personality_traits,
        personality_prompt=data.personality_prompt,
        values=data.values,
        fears=data.fears,
        desires=data.desires,
        speech_style=data.speech_style,
        behavior_patterns=data.behavior_patterns,
        goal_short_term=data.goal_short_term,
        goal_long_term=data.goal_long_term,
        visual_description=data.visual_description,
        visual_traits=data.visual_traits,
    )
    db.add(character)
    await db.commit()
    await db.refresh(character)
    return CharacterAgentResponse.model_validate(character)


@router.get("/characters/project/{project_id}", response_model=List[CharacterAgentResponse])
async def list_project_characters(
    project_id: UUID,
    role: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取项目的所有角色"""
    query = select(CharacterAgent).where(CharacterAgent.project_id == project_id)
    if role:
        role_mapping = {
            "protagonist": AgentRole.PROTAGONIST,
            "antagonist": AgentRole.ANTAGONIST,
            "supporting": AgentRole.SUPPORTING,
            "mentor": AgentRole.MENTOR,
            "love_interest": AgentRole.LOVE_INTEREST,
        }
        if role in role_mapping:
            query = query.where(CharacterAgent.role == role_mapping[role])
    query = query.order_by(CharacterAgent.created_at)
    
    result = await db.execute(query)
    characters = result.scalars().all()
    return [CharacterAgentResponse.model_validate(c) for c in characters]


@router.get("/characters/{character_id}", response_model=CharacterAgentResponse)
async def get_character_agent(
    character_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取角色详情"""
    query = select(CharacterAgent).where(CharacterAgent.id == character_id)
    result = await db.execute(query)
    character = result.scalar_one_or_none()
    
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    return CharacterAgentResponse.model_validate(character)


@router.patch("/characters/{character_id}", response_model=CharacterAgentResponse)
async def update_character_agent(
    character_id: UUID,
    data: CharacterAgentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """更新角色"""
    query = select(CharacterAgent).where(CharacterAgent.id == character_id)
    result = await db.execute(query)
    character = result.scalar_one_or_none()
    
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    
    update_data = data.model_dump(exclude_unset=True)
    
    # 处理role字段转换
    if "role" in update_data:
        role_mapping = {
            "protagonist": AgentRole.PROTAGONIST,
            "antagonist": AgentRole.ANTAGONIST,
            "supporting": AgentRole.SUPPORTING,
            "mentor": AgentRole.MENTOR,
            "love_interest": AgentRole.LOVE_INTEREST,
        }
        update_data["role"] = role_mapping.get(update_data["role"], AgentRole.SUPPORTING)
    
    for key, value in update_data.items():
        setattr(character, key, value)
    
    await db.commit()
    await db.refresh(character)
    return CharacterAgentResponse.model_validate(character)


@router.delete("/characters/{character_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_character_agent(
    character_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """删除角色"""
    query = select(CharacterAgent).where(CharacterAgent.id == character_id)
    result = await db.execute(query)
    character = result.scalar_one_or_none()
    
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    
    await db.delete(character)
    await db.commit()


@router.get("/characters/{character_id}/full-profile", response_model=CharacterFullProfileResponse)
async def get_character_full_profile(
    character_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取角色完整档案 (用于Agent扮演)"""
    query = select(CharacterAgent).where(CharacterAgent.id == character_id)
    result = await db.execute(query)
    character = result.scalar_one_or_none()
    
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    
    return CharacterFullProfileResponse(
        id=str(character.id),
        name=character.name,
        aliases=character.aliases,
        role=character.role.value,
        basic_info={
            "age": character.age,
            "gender": character.gender,
            "occupation": character.occupation,
        },
        background=character.background,
        psychology={
            "personality_traits": character.personality_traits,
            "personality_prompt": character.personality_prompt,
            "values": character.values,
            "fears": character.fears,
            "desires": character.desires,
        },
        behavior={
            "speech_style": character.speech_style,
            "behavior_patterns": character.behavior_patterns,
        },
        goals={
            "short_term": character.goal_short_term,
            "long_term": character.goal_long_term,
        },
        current_state=character.current_state,
        inventory=character.inventory,
        relationships=character.relationships,
        memory={
            "short_term": character.memory_buffer,
            "long_term": character.memory_long_term,
        },
        secrets=character.secrets,
        visual={
            "description": character.visual_description,
            "traits": character.visual_traits,
        },
        statistics={
            "appearance_count": character.appearance_count,
            "dialogue_count": character.dialogue_count,
        },
    )


@router.post("/characters/{character_id}/update-state")
async def update_character_state(
    character_id: UUID,
    data: CharacterStateUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """更新角色状态 (章节进行后调用)"""
    query = select(CharacterAgent).where(CharacterAgent.id == character_id)
    result = await db.execute(query)
    character = result.scalar_one_or_none()
    
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    
    current_state = character.current_state or {}
    current_state.update(data.state_update)
    character.current_state = current_state
    
    await db.commit()
    return {"message": "State updated", "current_state": current_state}


@router.post("/characters/{character_id}/add-memory")
async def add_character_memory(
    character_id: UUID,
    data: CharacterMemoryAdd,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """添加角色记忆"""
    query = select(CharacterAgent).where(CharacterAgent.id == character_id)
    result = await db.execute(query)
    character = result.scalar_one_or_none()
    
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    
    if data.memory_type == "short_term":
        buffer = character.memory_buffer or []
        buffer.append(data.memory)
        if len(buffer) > 10:
            buffer = buffer[-10:]
        character.memory_buffer = buffer
    else:
        long_term = character.memory_long_term or []
        long_term.append(data.memory)
        character.memory_long_term = long_term
    
    await db.commit()
    return {"message": "Memory added"}
