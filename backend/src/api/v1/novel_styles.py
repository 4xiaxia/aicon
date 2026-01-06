"""
小说写作风格 API 路由
"""

from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user_required, get_db
from src.models.user import User
from src.services.api_key import APIKeyService
from src.services.provider.factory import ProviderFactory
from src.services.novel_style import StyleAnalysisService, ProjectStyleService, PRESET_STYLES

router = APIRouter()


# ==================== Request/Response Models ====================

class StyleFeatures(BaseModel):
    narrative_voice: Optional[str] = None
    sentence_style: Optional[str] = None
    dialogue_style: Optional[str] = None
    description_style: Optional[str] = None
    pacing: Optional[str] = None
    emotional_tone: Optional[str] = None


class WritingTechnique(BaseModel):
    name: str
    description: str


class StyleCreateRequest(BaseModel):
    name: str = Field(..., description="风格名称")
    category: str = Field(..., description="分类：武侠/言情/悬疑/科幻等")
    source_author: Optional[str] = Field(None, description="原作者")
    source_works: Optional[List[str]] = Field(None, description="参考作品")
    samples: List[str] = Field(..., description="样本文本列表")
    api_key_id: Optional[str] = None
    model: Optional[str] = "DeepSeek-V3"


class StyleResponse(BaseModel):
    id: str
    name: str
    category: str
    source_author: Optional[str]
    source_works: Optional[List[str]]
    style_features: Optional[dict]
    writing_techniques: Optional[List[dict]]
    system_prompt: Optional[str]
    is_public: bool
    is_system: bool
    use_count: int
    rating: float

    class Config:
        from_attributes = True


class ProtagonistFocus(BaseModel):
    main_protagonist: str = Field(..., description="主要主角名称")
    focus_level: float = Field(0.7, ge=0, le=1, description="主角出镜率 0-1")
    pov_type: str = Field("limited", description="视角类型: limited/omniscient")
    allowed_povs: List[str] = Field(default_factory=list, description="允许的视角人物")


class DirectionConstraints(BaseModel):
    main_plot: str = Field(..., description="主线剧情")
    key_milestones: List[str] = Field(default_factory=list, description="关键里程碑")
    forbidden_elements: List[str] = Field(default_factory=list, description="禁止元素")
    required_elements: List[str] = Field(default_factory=list, description="必要元素")
    tone_consistency: str = Field("保持一致", description="基调一致性")


class ConsistencyRule(BaseModel):
    rule: str
    weight: float = 1.0


class ProjectStyleConfigRequest(BaseModel):
    style_id: Optional[str] = None
    protagonist_focus: Optional[ProtagonistFocus] = None
    direction_constraints: Optional[DirectionConstraints] = None
    consistency_rules: Optional[List[ConsistencyRule]] = None


class ProjectStyleConfigResponse(BaseModel):
    id: str
    project_id: str
    style_id: Optional[str]
    protagonist_focus: Optional[dict]
    direction_constraints: Optional[dict]
    consistency_rules: Optional[List[dict]]

    class Config:
        from_attributes = True


class AnalyzeStyleRequest(BaseModel):
    sample_text: str = Field(..., min_length=100, description="样本文本（至少100字）")
    api_key_id: str
    model: Optional[str] = "DeepSeek-V3"


# ==================== API Endpoints ====================

@router.get("/presets")
async def get_preset_styles():
    """获取预设风格列表"""
    return {
        "styles": [
            {
                "name": s["name"],
                "category": s["category"],
                "source_author": s["source_author"],
                "source_works": s["source_works"],
                "description": s["system_prompt"][:100] + "..."
            }
            for s in PRESET_STYLES
        ]
    }


@router.get("/")
async def list_styles(
    category: Optional[str] = None,
    include_system: bool = True,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取风格列表"""
    service = StyleAnalysisService(db)
    styles = await service.get_styles(
        user_id=current_user.id,
        category=category,
        include_system=include_system
    )
    return {
        "styles": [
            {
                "id": str(s.id),
                "name": s.name,
                "category": s.category,
                "source_author": s.source_author,
                "is_system": s.is_system,
                "use_count": s.use_count
            }
            for s in styles
        ]
    }


@router.get("/{style_id}")
async def get_style(
    style_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取风格详情"""
    service = StyleAnalysisService(db)
    style = await service.get_style(style_id)
    if not style:
        raise HTTPException(status_code=404, detail="风格不存在")
    
    return {
        "id": str(style.id),
        "name": style.name,
        "category": style.category,
        "source_author": style.source_author,
        "source_works": style.source_works,
        "style_features": style.style_features,
        "writing_techniques": style.writing_techniques,
        "system_prompt": style.system_prompt,
        "is_public": style.is_public,
        "is_system": style.is_system,
        "use_count": style.use_count,
        "rating": style.rating
    }


@router.post("/analyze")
async def analyze_style(
    data: AnalyzeStyleRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """分析文本样本，提取风格特征"""
    # 获取LLM服务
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

    # 创建LLM服务包装器
    class LLMWrapper:
        def __init__(self, provider):
            self.provider = provider
        
        async def generate(self, prompt, api_key_id=None, response_format=None, model=None):
            response = await self.provider.completions(
                model=model or "DeepSeek-V3",
                messages=[{"role": "user", "content": prompt}]
            )
            if hasattr(response, 'choices') and response.choices:
                return response.choices[0].message.content
            return str(response)

    service = StyleAnalysisService(db, llm_service=LLMWrapper(llm_provider))
    
    try:
        result = await service.analyze_sample(
            data.sample_text,
            data.api_key_id,
            data.model
        )
        return {"analysis": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/")
async def create_style(
    data: StyleCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """创建自定义风格"""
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
            
            class LLMWrapper:
                def __init__(self, provider):
                    self.provider = provider
                
                async def generate(self, prompt, api_key_id=None, response_format=None, model=None):
                    response = await self.provider.completions(
                        model=model or "DeepSeek-V3",
                        messages=[{"role": "user", "content": prompt}]
                    )
                    if hasattr(response, 'choices') and response.choices:
                        return response.choices[0].message.content
                    return str(response)
            
            llm_service = LLMWrapper(llm_provider)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"API密钥无效: {str(e)}")

    service = StyleAnalysisService(db, llm_service=llm_service)
    
    try:
        style = await service.create_style_from_samples(
            name=data.name,
            category=data.category,
            samples=data.samples,
            source_author=data.source_author,
            source_works=data.source_works,
            user_id=current_user.id,
            api_key_id=data.api_key_id,
            model=data.model
        )
        return {
            "id": str(style.id),
            "name": style.name,
            "message": "风格创建成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建失败: {str(e)}")


# ==================== Project Style Config ====================

@router.get("/project/{project_id}/config")
async def get_project_style_config(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """获取项目风格配置"""
    service = ProjectStyleService(db)
    config = await service.get_or_create_config(project_id)
    
    return {
        "id": str(config.id),
        "project_id": str(config.project_id),
        "style_id": str(config.style_id) if config.style_id else None,
        "protagonist_focus": config.protagonist_focus,
        "direction_constraints": config.direction_constraints,
        "consistency_rules": config.consistency_rules
    }


@router.put("/project/{project_id}/config")
async def update_project_style_config(
    project_id: UUID,
    data: ProjectStyleConfigRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """更新项目风格配置"""
    service = ProjectStyleService(db)
    
    config = await service.update_config(
        project_id=project_id,
        style_id=UUID(data.style_id) if data.style_id else None,
        protagonist_focus=data.protagonist_focus.dict() if data.protagonist_focus else None,
        direction_constraints=data.direction_constraints.dict() if data.direction_constraints else None,
        consistency_rules=[r.dict() for r in data.consistency_rules] if data.consistency_rules else None
    )
    
    return {
        "id": str(config.id),
        "message": "配置更新成功"
    }


@router.post("/init-presets")
async def init_preset_styles(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """初始化预设风格（管理员功能）"""
    service = StyleAnalysisService(db)
    await service.init_preset_styles()
    return {"message": "预设风格初始化完成"}
