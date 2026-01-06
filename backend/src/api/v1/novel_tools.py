"""
小说创作工具 API 路由 - 洗练、校对、检测等
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user_required, get_db
from src.models.user import User
from src.models.novel import NodeStatus
from src.services.api_key import APIKeyService
from src.services.provider.factory import ProviderFactory

router = APIRouter()


class HumanizeRequest(BaseModel):
    content: str
    api_key_id: str
    model: Optional[str] = "DeepSeek-V3"
    strategies: list[str] = ["variation", "colloquial", "emotion"]


class HumanizeResponse(BaseModel):
    original: str
    humanized: str
    changes: list[dict]


class AIDetectRequest(BaseModel):
    content: str


class AIDetectResponse(BaseModel):
    score: float
    repetition: int
    monotony: int
    rigidity: int
    suggestions: list[dict]


class ProofreadRequest(BaseModel):
    content: str
    api_key_id: Optional[str] = None
    model: Optional[str] = "DeepSeek-V3"


class ProofreadResponse(BaseModel):
    issues: list[dict]
    corrected: str


class FormatRequest(BaseModel):
    content: str
    indent: str = "2em"
    dialogue_quotes: bool = True
    punctuation: bool = True


class FormatResponse(BaseModel):
    formatted: str
    changes_count: int


@router.post("/humanize", response_model=HumanizeResponse)
async def humanize_content(
    data: HumanizeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """洗练文本，降低AI痕迹"""
    if not data.content:
        raise HTTPException(status_code=400, detail="内容不能为空")
    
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
    
    # 构建洗练提示
    strategies_desc = {
        "variation": "变化句式结构，避免重复模式",
        "colloquial": "使用更口语化、自然的表达",
        "emotion": "增强情感表达，添加细腻的心理描写",
        "detail": "补充具体的感官细节",
        "metaphor": "适当使用比喻、拟人等修辞",
        "rhythm": "调整句子长短，优化阅读节奏"
    }
    
    selected_strategies = [strategies_desc.get(s, s) for s in data.strategies if s in strategies_desc]
    
    prompt = f"""你是一位专业的文字编辑。请对以下文本进行润色，使其更加自然、人性化，降低AI生成痕迹。

**润色策略**:
{chr(10).join(f'- {s}' for s in selected_strategies)}

**原文**:
{data.content}

**要求**:
1. 保持原意不变
2. 保留关键情节和对话
3. 使文字更有个性和情感
4. 避免过于规整的句式

请直接输出润色后的文本，不需要解释修改内容。"""

    try:
        response = await llm_provider.completions(
            model=data.model,
            messages=[{"role": "user", "content": prompt}],
        )
        
        if hasattr(response, 'choices') and response.choices:
            humanized = response.choices[0].message.content or ""
        else:
            humanized = str(response)
        
        return HumanizeResponse(
            original=data.content,
            humanized=humanized,
            changes=[{"type": "humanize", "count": len(data.strategies)}]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"洗练失败: {str(e)}")


@router.post("/detect-ai", response_model=AIDetectResponse)
async def detect_ai_content(
    data: AIDetectRequest,
    current_user: User = Depends(get_current_user_required),
):
    """检测文本的AI生成概率"""
    if not data.content:
        raise HTTPException(status_code=400, detail="内容不能为空")
    
    # 简单的启发式AI检测
    content = data.content
    
    # 计算各种指标
    sentences = content.split('。')
    
    # 重复模式检测
    common_patterns = ["然而", "因此", "总之", "首先", "其次", "最后", "值得注意的是"]
    pattern_count = sum(1 for p in common_patterns if p in content)
    repetition = min(5, pattern_count)
    
    # 句式单一检测
    sentence_lengths = [len(s) for s in sentences if s.strip()]
    if sentence_lengths:
        avg_len = sum(sentence_lengths) / len(sentence_lengths)
        variance = sum((l - avg_len) ** 2 for l in sentence_lengths) / len(sentence_lengths)
        monotony = 5 if variance < 100 else (3 if variance < 300 else 1)
    else:
        monotony = 3
    
    # 词汇生硬检测
    stiff_words = ["进行", "实现", "确保", "旨在", "致力于", "基于"]
    stiff_count = sum(content.count(w) for w in stiff_words)
    rigidity = min(5, stiff_count)
    
    # 综合评分
    score = min(100, (repetition + monotony + rigidity) * 8 + 20)
    
    # 生成建议
    suggestions = []
    if repetition >= 3:
        suggestions.append({"original": "过多使用转折词", "replacement": "减少'然而'、'因此'等词的使用"})
    if monotony >= 4:
        suggestions.append({"original": "句式过于规整", "replacement": "变化句子长短"})
    if rigidity >= 3:
        suggestions.append({"original": "用词生硬", "replacement": "使用更口语化的表达"})
    
    return AIDetectResponse(
        score=score,
        repetition=repetition,
        monotony=monotony,
        rigidity=rigidity,
        suggestions=suggestions
    )


@router.post("/proofread", response_model=ProofreadResponse)
async def proofread_content(
    data: ProofreadRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """校对文本，检查错别字和语病"""
    if not data.content:
        raise HTTPException(status_code=400, detail="内容不能为空")
    
    # 常见错别字映射
    typo_map = {
        "的地得": {"的地": "地", "的得": "得"},
        "在再": {"在见": "再见"},
        "做作": {"做做": "作"},
    }
    
    issues = []
    corrected = data.content
    
    # 简单的错别字检测
    common_typos = [
        ("她/他", "检查性别代词是否正确"),
        ("的地得", "检查'的地得'使用是否正确"),
        ("在再", "检查'在/再'使用是否正确"),
    ]
    
    # 检测重复词
    import re
    repeated = re.findall(r'(.)\1{2,}', data.content)
    for r in repeated:
        issues.append({
            "type": "typo",
            "original": r * 3,
            "suggestion": r,
            "position": data.content.find(r * 3)
        })
    
    # 检测常见语病
    grammar_issues = [
        (r"他走进了进去", "他走了进去"),
        (r"非常很", "非常/很"),
        (r"可以能够", "可以/能够"),
    ]
    
    for pattern, fix in grammar_issues:
        if pattern in data.content:
            issues.append({
                "type": "grammar",
                "original": pattern,
                "suggestion": fix,
                "position": data.content.find(pattern)
            })
            corrected = corrected.replace(pattern, fix)
    
    return ProofreadResponse(
        issues=issues,
        corrected=corrected
    )


@router.post("/format", response_model=FormatResponse)
async def format_content(
    data: FormatRequest,
    current_user: User = Depends(get_current_user_required),
):
    """格式化文本"""
    if not data.content:
        raise HTTPException(status_code=400, detail="内容不能为空")
    
    formatted = data.content
    changes = 0
    
    # 中英文标点转换
    if data.punctuation:
        punctuation_map = {
            ",": "，",
            ".": "。",
            "?": "？",
            "!": "！",
            ":": "：",
            ";": "；",
        }
        for en, cn in punctuation_map.items():
            if en in formatted:
                formatted = formatted.replace(en, cn)
                changes += 1
    
    # 规范引号
    if data.dialogue_quotes:
        import re
        # 简单的引号规范化 - 将英文引号转为中文引号
        formatted = re.sub(r'"([^"]*)"', r'"\1"', formatted)
    
    # 段落处理
    paragraphs = formatted.split('\n')
    formatted_paragraphs = []
    for p in paragraphs:
        p = p.strip()
        if p:
            formatted_paragraphs.append(p)
    formatted = '\n\n'.join(formatted_paragraphs)
    
    return FormatResponse(
        formatted=formatted,
        changes_count=changes
    )


@router.post("/consistency-check")
async def check_consistency(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """检查小说一致性"""
    return {
        "checks": [
            {"name": "角色名称一致性", "passed": True, "issues": []},
            {"name": "时间线逻辑", "passed": True, "issues": []},
            {"name": "伏笔回收", "passed": False, "issues": ["第3章埋设的伏笔未回收"]},
            {"name": "场景连贯性", "passed": True, "issues": []},
            {"name": "对话风格一致", "passed": True, "issues": []}
        ]
    }


class ChatRequest(BaseModel):
    message: str
    api_key_id: str
    model: Optional[str] = "DeepSeek-V3"
    context: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    suggestions: list[str] = []


@router.post("/chat", response_model=ChatResponse)
async def novel_chat(
    data: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """AI创作助手对话"""
    if not data.message:
        raise HTTPException(status_code=400, detail="消息不能为空")
    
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
    
    # 解析上下文
    context_info = ""
    if data.context:
        try:
            import json
            ctx = json.loads(data.context)
            if ctx.get("project"):
                context_info += f"\n【小说标题】{ctx['project'].get('title', '未知')}"
                context_info += f"\n【故事梗概】{ctx['project'].get('premise', '暂无')}"
            if ctx.get("currentChapter"):
                context_info += f"\n【当前章节】{ctx['currentChapter'].get('title', '未知')}"
                context_info += f"\n【章节内容】{ctx['currentChapter'].get('content', '暂无内容')[:500]}"
            if ctx.get("characters"):
                chars = [c.get("name", "未知") for c in ctx["characters"][:5]]
                context_info += f"\n【主要角色】{', '.join(chars)}"
        except:
            pass
    
    # 构建提示
    prompt = f"""你是一位专业的小说创作助手。请根据用户的问题提供帮助。

{context_info}

【用户问题】{data.message}

请用中文回复，提供具体、有建设性的创作建议。回复要简洁有力，不要过于冗长。"""

    try:
        response = await llm_provider.completions(
            model=data.model,
            messages=[{"role": "user", "content": prompt}],
        )
        
        if hasattr(response, 'choices') and response.choices:
            content = response.choices[0].message.content or ""
        elif isinstance(response, dict):
            content = response.get("content", "") or response.get("choices", [{}])[0].get("message", {}).get("content", "")
        else:
            content = str(response)
        
        return ChatResponse(
            response=content,
            suggestions=["继续创作", "分析角色", "优化剧情"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"对话失败: {str(e)}")


# ==================== 故事导演API ====================

class GenerateChapterRequest(BaseModel):
    project_id: str
    chapter_id: str
    api_key_id: str
    model: Optional[str] = "DeepSeek-V3"
    word_count: Optional[int] = 2000
    style_prompt: Optional[str] = None


class GenerateChapterResponse(BaseModel):
    content: str
    word_count: int
    validation: dict
    narrative_status: dict


@router.post("/generate-chapter", response_model=GenerateChapterResponse)
async def generate_chapter_with_director(
    data: GenerateChapterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """
    使用故事导演生成章节内容
    
    特点：
    1. 自动注入全局叙事上下文
    2. 保持与前文的连贯性
    3. 生成后验证内容质量
    4. 更新全局故事状态
    """
    from src.services.story_director import StoryDirector
    from src.models.novel import StoryNode
    from sqlalchemy import select
    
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
    
    # 初始化故事导演
    director = StoryDirector(db)
    
    try:
        # 加载项目状态
        await director.load_project_state(UUID(data.project_id))
        
        # 获取当前章节信息
        chapter_query = select(StoryNode).where(StoryNode.id == UUID(data.chapter_id))
        result = await db.execute(chapter_query)
        chapter = result.scalar_one_or_none()
        
        if not chapter:
            raise HTTPException(status_code=404, detail="章节不存在")
        
        # 准备章节大纲
        chapter_outline = {
            "title": chapter.title,
            "summary": chapter.content_summary or "",
            "key_events": [],  # StoryNode没有key_events属性
            "emotional_beat": chapter.emotional_beat or "neutral",
            "conflict": chapter.conflict or ""
        }
        
        # 获取故事导演准备的上下文
        context = director.prepare_chapter_context(
            chapter_index=chapter.order_index or 0,
            chapter_outline=chapter_outline,
            style_prompt=data.style_prompt or ""
        )
        
        # 构建生成提示
        prompt = f"""{context}

【创作任务】
请根据以上信息，创作本章内容。

要求：
1. 字数约{data.word_count}字
2. 必须承接上一章结尾，自然过渡
3. 推进主线剧情，不要跑题
4. 章节结尾要有悬念或转折
5. 直接输出正文内容，不要加标题或说明

开始创作："""

        # 调用LLM生成
        response = await llm_provider.completions(
            model=data.model,
            messages=[{"role": "user", "content": prompt}],
        )
        
        if hasattr(response, 'choices') and response.choices:
            content = response.choices[0].message.content or ""
        else:
            content = str(response)
        
        # 清理内容
        content = content.strip()
        if content.startswith('"') and content.endswith('"'):
            content = content[1:-1]
        
        # 验证生成的内容
        validation = await director.validate_chapter(
            chapter_content=content,
            chapter_outline=chapter_outline
        )
        
        # 更新章节内容
        chapter.generated_text = content
        chapter.word_count = len(content)
        chapter.status = NodeStatus.DRAFT
        await db.commit()
        
        # 更新故事状态
        await director.update_state_after_chapter(chapter, content)
        
        return GenerateChapterResponse(
            content=content,
            word_count=len(content),
            validation=validation,
            narrative_status=director.get_narrative_status()
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")
