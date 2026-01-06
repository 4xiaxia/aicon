"""
小说风格分析服务 - 分析提炼作者风格，生成风格提示词
"""

import json
import logging
from typing import Optional, List, Dict, Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.novel_style import WritingStyle, StyleSample, ProjectStyleConfig

logger = logging.getLogger(__name__)


# 预设风格模板
PRESET_STYLES = [
    {
        "name": "金庸武侠风",
        "category": "武侠",
        "source_author": "金庸",
        "source_works": ["天龙八部", "射雕英雄传", "笑傲江湖"],
        "style_features": {
            "narrative_voice": "第三人称全知视角，偶尔切入人物内心",
            "sentence_style": "长短句交替，富有韵律感，善用排比",
            "dialogue_style": "简洁有力，人物语言个性鲜明",
            "description_style": "意境优美，善用诗词典故",
            "pacing": "张弛有度，武打与文戏交替",
            "emotional_tone": "豪迈大气，侠义情怀"
        },
        "writing_techniques": [
            {"name": "武功描写", "description": "招式名称诗意化，动作如电影分镜"},
            {"name": "人物塑造", "description": "性格鲜明，正邪分明又有灰色地带"},
            {"name": "伏笔铺设", "description": "多线埋设，草蛇灰线"}
        ],
        "system_prompt": """你是一位精通金庸武侠风格的作家。写作时请遵循以下风格：
1. 使用第三人称全知视角，但保持适度的距离感
2. 武打场面要有电影感，招式名称富有诗意
3. 对话简洁有力，体现人物性格
4. 善用诗词典故增添文化底蕴
5. 注重侠义精神的传达
6. 情节要有张力，武戏文戏交替进行"""
    },
    {
        "name": "东野圭吾悬疑风",
        "category": "悬疑",
        "source_author": "东野圭吾",
        "source_works": ["白夜行", "嫌疑人X的献身", "解忧杂货店"],
        "style_features": {
            "narrative_voice": "多视角叙事，悬念层层递进",
            "sentence_style": "简洁精准，不拖泥带水",
            "dialogue_style": "暗藏机锋，言外之意丰富",
            "description_style": "冷静客观，细节精准",
            "pacing": "节奏紧凑，反转出人意料",
            "emotional_tone": "冷峻中带温情，人性深度探讨"
        },
        "writing_techniques": [
            {"name": "叙事诡计", "description": "利用叙事视角制造误导"},
            {"name": "线索埋设", "description": "关键线索隐藏在日常细节中"},
            {"name": "人性刻画", "description": "探讨善恶边界，动机复杂"}
        ],
        "system_prompt": """你是一位精通东野圭吾悬疑风格的作家。写作时请遵循以下风格：
1. 采用多视角叙事，制造信息差
2. 语言简洁精准，避免冗余描写
3. 对话暗藏玄机，读者可以反复品味
4. 情节设置反转，但反转要合理
5. 注重人性深度探讨，动机要真实可信
6. 结局要有余韵，引人深思"""
    },
    {
        "name": "刘慈欣科幻风",
        "category": "科幻",
        "source_author": "刘慈欣",
        "source_works": ["三体", "流浪地球", "球状闪电"],
        "style_features": {
            "narrative_voice": "宏大叙事，宇宙视角",
            "sentence_style": "理性冷静，科技感强",
            "dialogue_style": "思辨性强，探讨深刻问题",
            "description_style": "硬科幻细节，想象力恢宏",
            "pacing": "时间跨度大，史诗感强",
            "emotional_tone": "悲壮崇高，末日美学"
        },
        "writing_techniques": [
            {"name": "科学设定", "description": "基于真实科学理论进行推演"},
            {"name": "宏大叙事", "description": "个人命运与文明存亡交织"},
            {"name": "思想实验", "description": "通过极端情境探讨人性"}
        ],
        "system_prompt": """你是一位精通刘慈欣科幻风格的作家。写作时请遵循以下风格：
1. 保持宏大的宇宙视角，个人命运与文明存亡交织
2. 科学设定要有依据，硬科幻元素丰富
3. 语言理性冷静，避免过于抒情
4. 探讨深刻的哲学和伦理问题
5. 场景描写要有史诗感和电影感
6. 展现末日美学和崇高感"""
    },
    {
        "name": "网文爽文风",
        "category": "网文",
        "source_author": "综合",
        "source_works": ["斗破苍穹", "完美世界", "遮天"],
        "style_features": {
            "narrative_voice": "主角视角，代入感强",
            "sentence_style": "节奏明快，爽点密集",
            "dialogue_style": "装逼打脸，快意恩仇",
            "description_style": "战斗热血，升级清晰",
            "pacing": "节奏快，高潮连续",
            "emotional_tone": "爽快热血，逆袭成长"
        },
        "writing_techniques": [
            {"name": "金手指", "description": "主角有合理的外挂和机遇"},
            {"name": "打脸套路", "description": "装逼-被嘲-反杀-收服"},
            {"name": "升级体系", "description": "清晰的等级和力量体系"}
        ],
        "system_prompt": """你是一位精通网文爽文风格的作家。写作时请遵循以下风格：
1. 保持主角视角，增强代入感
2. 爽点密集，每章都有小高潮
3. 装逼打脸要自然，不要太刻意
4. 升级体系清晰，读者能感受到成长
5. 对话要有气势，展现主角魅力
6. 节奏要快，不要拖沓"""
    }
]


class StyleAnalysisService:
    """风格分析服务"""

    ANALYZE_STYLE_PROMPT = """你是一位专业的文学评论家和写作教练。请分析以下文本样本，提炼出作者的写作风格特征。

【文本样本】
{sample_text}

请以JSON格式输出分析结果：
{{
    "style_features": {{
        "narrative_voice": "叙事视角和语气",
        "sentence_style": "句式特点",
        "dialogue_style": "对话风格",
        "description_style": "描写风格",
        "pacing": "节奏特点",
        "emotional_tone": "情感基调"
    }},
    "writing_techniques": [
        {{"name": "技巧名称", "description": "具体描述"}}
    ],
    "vocabulary_features": "词汇特点",
    "unique_elements": "独特元素"
}}"""

    GENERATE_STYLE_PROMPT_TEMPLATE = """你是一位专业的写作风格分析师。请根据以下风格特征，生成一个用于指导AI创作的系统提示词。

【风格名称】{style_name}
【风格特征】{style_features}
【写作技巧】{writing_techniques}

请生成一个简洁有力的系统提示词（200-300字），用于指导AI按照这种风格进行创作。"""

    def __init__(self, db: AsyncSession, llm_service=None):
        self.db = db
        self.llm_service = llm_service

    async def analyze_sample(
        self, 
        sample_text: str, 
        api_key_id: str,
        model: str = "DeepSeek-V3"
    ) -> Dict[str, Any]:
        """分析文本样本，提取风格特征"""
        if not self.llm_service:
            raise ValueError("LLM service not configured")

        prompt = self.ANALYZE_STYLE_PROMPT.format(sample_text=sample_text[:5000])
        
        response = await self.llm_service.generate(
            prompt=prompt,
            api_key_id=api_key_id,
            response_format="json",
            model=model
        )
        
        return json.loads(response)

    async def create_style_from_samples(
        self,
        name: str,
        category: str,
        samples: List[str],
        source_author: Optional[str] = None,
        source_works: Optional[List[str]] = None,
        user_id: Optional[UUID] = None,
        api_key_id: Optional[str] = None,
        model: str = "DeepSeek-V3"
    ) -> WritingStyle:
        """从样本文本创建写作风格"""
        
        # 合并样本进行分析
        combined_sample = "\n\n---\n\n".join(samples[:3])  # 取前3个样本
        
        # 分析风格
        if self.llm_service and api_key_id:
            analysis = await self.analyze_sample(combined_sample, api_key_id, model)
            style_features = analysis.get("style_features", {})
            writing_techniques = analysis.get("writing_techniques", [])
        else:
            style_features = {}
            writing_techniques = []

        # 生成系统提示词
        system_prompt = await self._generate_system_prompt(
            name, style_features, writing_techniques, api_key_id, model
        )

        # 创建风格记录
        style = WritingStyle(
            user_id=user_id,
            name=name,
            category=category,
            source_author=source_author,
            source_works=source_works or [],
            style_features=style_features,
            writing_techniques=writing_techniques,
            system_prompt=system_prompt,
            is_public=False,
            is_system=False
        )
        
        self.db.add(style)
        await self.db.commit()
        await self.db.refresh(style)

        # 保存样本
        for i, sample in enumerate(samples):
            sample_record = StyleSample(
                style_id=style.id,
                title=f"样本 {i+1}",
                content=sample,
                word_count=len(sample)
            )
            self.db.add(sample_record)
        
        await self.db.commit()
        
        return style

    async def _generate_system_prompt(
        self,
        style_name: str,
        style_features: Dict,
        writing_techniques: List[Dict],
        api_key_id: Optional[str],
        model: str
    ) -> str:
        """生成风格系统提示词"""
        if not self.llm_service or not api_key_id:
            # 默认模板
            return f"你是一位精通{style_name}风格的作家。请按照这种风格进行创作。"

        prompt = self.GENERATE_STYLE_PROMPT_TEMPLATE.format(
            style_name=style_name,
            style_features=json.dumps(style_features, ensure_ascii=False),
            writing_techniques=json.dumps(writing_techniques, ensure_ascii=False)
        )
        
        response = await self.llm_service.generate(
            prompt=prompt,
            api_key_id=api_key_id,
            model=model
        )
        
        return response

    async def get_preset_styles(self) -> List[Dict]:
        """获取预设风格列表"""
        return PRESET_STYLES

    async def init_preset_styles(self, user_id: Optional[UUID] = None):
        """初始化预设风格到数据库"""
        for preset in PRESET_STYLES:
            # 检查是否已存在
            query = select(WritingStyle).where(
                WritingStyle.name == preset["name"],
                WritingStyle.is_system == True
            )
            result = await self.db.execute(query)
            if result.scalar_one_or_none():
                continue

            style = WritingStyle(
                name=preset["name"],
                category=preset["category"],
                source_author=preset["source_author"],
                source_works=preset["source_works"],
                style_features=preset["style_features"],
                writing_techniques=preset["writing_techniques"],
                system_prompt=preset["system_prompt"],
                is_public=True,
                is_system=True
            )
            self.db.add(style)
        
        await self.db.commit()

    async def get_styles(
        self, 
        user_id: Optional[UUID] = None,
        category: Optional[str] = None,
        include_system: bool = True
    ) -> List[WritingStyle]:
        """获取风格列表"""
        query = select(WritingStyle)
        
        conditions = []
        if include_system:
            conditions.append(WritingStyle.is_system == True)
            conditions.append(WritingStyle.is_public == True)
        if user_id:
            conditions.append(WritingStyle.user_id == user_id)
        
        if conditions:
            from sqlalchemy import or_
            query = query.where(or_(*conditions))
        
        if category:
            query = query.where(WritingStyle.category == category)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_style(self, style_id: UUID) -> Optional[WritingStyle]:
        """获取单个风格"""
        return await self.db.get(WritingStyle, style_id)


class ProjectStyleService:
    """项目风格配置服务"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create_config(self, project_id: UUID) -> ProjectStyleConfig:
        """获取或创建项目风格配置"""
        query = select(ProjectStyleConfig).where(
            ProjectStyleConfig.project_id == project_id
        )
        result = await self.db.execute(query)
        config = result.scalar_one_or_none()
        
        if not config:
            config = ProjectStyleConfig(
                project_id=project_id,
                protagonist_focus={},
                direction_constraints={},
                consistency_rules=[]
            )
            self.db.add(config)
            await self.db.commit()
            await self.db.refresh(config)
        
        return config

    async def update_config(
        self,
        project_id: UUID,
        style_id: Optional[UUID] = None,
        protagonist_focus: Optional[Dict] = None,
        direction_constraints: Optional[Dict] = None,
        consistency_rules: Optional[List] = None
    ) -> ProjectStyleConfig:
        """更新项目风格配置"""
        config = await self.get_or_create_config(project_id)
        
        if style_id is not None:
            config.style_id = style_id
        if protagonist_focus is not None:
            config.protagonist_focus = protagonist_focus
        if direction_constraints is not None:
            config.direction_constraints = direction_constraints
        if consistency_rules is not None:
            config.consistency_rules = consistency_rules
        
        await self.db.commit()
        await self.db.refresh(config)
        return config

    def build_style_prompt(
        self,
        style: Optional[WritingStyle],
        config: ProjectStyleConfig,
        chapter_context: Optional[Dict] = None
    ) -> str:
        """构建完整的风格提示词，包含主角约束和方向约束"""
        parts = []
        
        # 1. 基础风格提示
        if style and style.system_prompt:
            parts.append(f"【写作风格】\n{style.system_prompt}")
        
        # 2. 主角约束
        if config.protagonist_focus:
            pf = config.protagonist_focus
            protagonist_prompt = f"""
【主角约束】
- 主要主角：{pf.get('main_protagonist', '未设定')}
- 主角出镜率要求：{int(pf.get('focus_level', 0.7) * 100)}%以上
- 视角类型：{pf.get('pov_type', 'limited')}（限制视角/全知视角）
- 允许的视角人物：{', '.join(pf.get('allowed_povs', []))}

**重要**：每个章节必须以主角为核心展开，主角必须参与或推动主要情节。即使切换视角，也要与主角的故事线紧密关联。"""
            parts.append(protagonist_prompt)
        
        # 3. 方向约束
        if config.direction_constraints:
            dc = config.direction_constraints
            direction_prompt = f"""
【方向约束】
- 主线剧情：{dc.get('main_plot', '未设定')}
- 关键里程碑：{', '.join(dc.get('key_milestones', []))}
- 禁止元素：{', '.join(dc.get('forbidden_elements', []))}
- 必要元素：{', '.join(dc.get('required_elements', []))}
- 基调一致性：{dc.get('tone_consistency', '保持一致')}

**重要**：每个章节都必须推进主线剧情，不能偏离核心故事方向。配角和支线情节必须服务于主线发展。"""
            parts.append(direction_prompt)
        
        # 4. 一致性规则
        if config.consistency_rules:
            rules_text = "\n".join([f"- {r.get('rule', '')}" for r in config.consistency_rules])
            parts.append(f"【一致性规则】\n{rules_text}")
        
        # 5. 章节上下文
        if chapter_context:
            context_prompt = f"""
【当前章节上下文】
- 前一章摘要：{chapter_context.get('previous_summary', '无')}
- 当前进度：第{chapter_context.get('chapter_number', '?')}章 / 共{chapter_context.get('total_chapters', '?')}章
- 本章目标：{chapter_context.get('chapter_goal', '推进剧情')}"""
            parts.append(context_prompt)
        
        return "\n\n".join(parts)
