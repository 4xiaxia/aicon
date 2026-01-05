# AICON 项目思维导图 (Mindmap)

> 📅 创建日期: 2026-01-05
> 🎯 用途: AI助手索引追踪 & 项目扩展规划

---

## 🏗️ 项目概述

```
AICON - AI驱动的智能内容创作与分发平台
├── 核心定位: 灵感 → 小说 → 视频 全自动内容生产闭环
├── 技术栈: FastAPI + Vue 3 + PostgreSQL + Redis + MinIO + Celery
└── 三大核心产品线:
    ├── 📝 StoryAlchemist (故事炼金术师) - 灵感 → 完整小说 [NEW]
    ├── 🎬 AI电影工作室 (Movie Studio) - 小说/剧本 → 电影短片
    └── 🎨 AI图文说生成器 (Picture Narration) - 文本 → 短视频

完整闭环: 5字脑洞 → 100万字小说 → 60分钟连续剧
```

---

## 📁 项目结构索引

### 根目录结构
```
aicon/
├── backend/          # 后端服务 (FastAPI)
├── frontend/         # 前端应用 (Vue 3 + Element Plus)
├── docs/             # 项目文档
├── scripts/          # 部署脚本
├── specs/            # 规格说明
├── docker-compose.yml
└── CLAUDE.md         # AI开发指南
```

### 后端核心目录 (`backend/src/`)
```
src/
├── api/              # API路由层
│   ├── v1/           # v1版本API (23个路由文件)
│   ├── schemas/      # Pydantic数据模式
│   ├── dependencies.py
│   └── websocket.py  # WebSocket实时通信
├── core/             # 核心配置
│   └── config, database, security, logging
├── models/           # SQLAlchemy数据模型 (12个)
├── services/         # 业务逻辑层 (37个服务)
│   └── provider/     # AI供应商适配器
├── tasks/            # Celery异步任务
├── middleware/       # 中间件
├── utils/            # 工具函数
└── main.py           # 应用入口
```

### 前端核心目录 (`frontend/src/`)
```
src/
├── views/            # 页面组件 (18个视图)
│   ├── studio/       # 工作室页面
│   │   ├── ContentStudio.vue   # 图文说工作室
│   │   ├── DirectorEngine.vue  # 导演引擎
│   │   └── MovieStudio.vue     # 电影工作室
│   └── settings/     # 设置页面
├── components/       # 通用组件 (42个)
├── composables/      # Vue组合式函数 (11个)
├── services/         # API服务层 (15个)
├── stores/           # Pinia状态管理 (5个)
├── router/           # 路由配置
└── utils/            # 工具函数
```

---

## 🎬 核心功能模块

### 0. StoryAlchemist - 智能小说创作系统 [NEW]

> 位于AICON系统最上游，可独立运作也可与Movie Studio联动

#### 系统定位
```
输入: 灵感碎片 / 风格参考 / 融合指令
     ↓
StoryAlchemist (4大引擎协同)
     ↓
输出: 结构完整、经过评分验证的小说文本
     ↓
可选: → Movie Studio 视频化 / → 小说平台发布
```

#### 四大核心引擎

| 引擎 | 名称 | 功能 | 服务文件 |
|------|------|------|----------|
| A | The Architect (建筑师) | 灵感扩充、雪花算法、大纲生成 | `architect_service.py` |
| B | The Blender (融合器) | 剧情洗练、风格迁移、DNA重组 | `blender_service.py` |
| C | The Simulator (演练器) | 角色互博、自主演练、OOC检测 | `simulator_service.py` |
| D | The Critic (评审官) | 多维评分、自动拒稿、修改建议 | `critic_service.py` |

#### 雪花算法流程
```
Step 1: Premise (一句话) → Logline (故事线)
Step 2: Logline → Structure (章节大纲)
Step 3: Structure → Characters (角色提取)
Step 4: Chapter → Scenes (场景分解)
Step 5: Scene → Generated Text (正文生成)
Step 6: Text → Critique → Revision Loop (评审迭代)
```

#### 数据模型 (`models/novel.py`)

| 模型 | 用途 |
|------|------|
| `NovelProject` | 小说项目 (含premise, world_setting, style_matrix) |
| `StoryNode` | 故事节点 - ComfyUI风格节点流 (支持分支剧情) |
| `NodeConnection` | 节点连接 (sequence/branch/merge) |
| `CharacterAgent` | 角色智能体 (含心理模型、记忆系统) |
| `PlotTemplate` | 剧情模板 (洗练后的Beat Sheet) |
| `SimulationLog` | 演练日志 |
| `NodeCritique` | 节点评分 |
| `NovelPlatformAccount` | 小说平台账号 (起点/番茄/晋江等) |
| `NovelPublication` | 发布记录 |
| `ChapterPublishRecord` | 章节发布追踪 |
| `NovelExport` | 本地导出 (TXT/EPUB/PDF) |

#### API端点 (`api/v1/novel/`)

**项目管理 (`projects.py`)**
- `POST /novel/projects` - 创建项目
- `GET /novel/projects/{id}/graph` - 获取Vue Flow节点图
- `POST /novel/projects/{id}/snowflake-expand` - 雪花算法扩展
- `POST /novel/projects/{id}/create-structure` - 从模板创建结构
- `POST /novel/projects/{id}/export-to-studio` - 导出到Movie Studio

**节点操作 (`nodes.py`)**
- `POST /novel/nodes` - 创建节点
- `POST /novel/nodes/batch-positions` - 批量更新位置
- `POST /novel/nodes/{id}/branch` - 创建分支 (A/B测试)
- `POST /novel/nodes/{id}/critique` - AI评审
- `GET /novel/nodes/{id}/suggestions` - 获取修改建议

**角色管理 (`characters.py`)**
- `GET /novel/characters/{id}/full-profile` - 获取完整档案 (Agent扮演用)
- `POST /novel/characters/{id}/update-state` - 更新角色状态
- `POST /novel/characters/{id}/add-memory` - 添加角色记忆

#### 前端页面规划
```
frontend/src/views/workshop/
├── NovelWorkshop.vue      # 小说工作坊主页
├── StoryCanvas.vue        # Vue Flow 节点画布
├── CharacterPanel.vue     # 角色管理面板
└── CritiquePanel.vue      # 评审结果面板
```

#### 评分维度
- **Pacing** - 节奏感
- **Logic** - 逻辑性
- **Conflict** - 冲突强度
- **Character Arc** - 人物弧光
- **Dialogue** - 对话质量
- **Hook** - 钩子/悬念
- **Emotion** - 情感调动

#### 支持的发布平台
- 起点中文网 (qidian)
- 番茄小说 (fanqie)
- 纵横中文网 (zongheng)
- 晋江文学城 (jjwxc)
- 本地导出 (TXT/EPUB/PDF/DOCX)

---

### 1. AI电影工作室 (Movie Studio)

#### 完整生成流程 (7步骤)
```
章节内容 → Step 0: 角色提取 → Step 1: 场景提取 → Step 2: 分镜提取
                                                          ↓
完整电影 ← Step 6: 最终合成 ← Step 5: 过渡视频 ← Step 3/4: 场景图/关键帧
```

#### 核心服务文件
| 步骤 | 服务文件 | 功能 |
|------|----------|------|
| 角色提取 | `movie_character_service.py` | 从文本提取角色，生成定妆照 |
| 场景提取 | `scene_service.py` | 拆分场景，标注角色 |
| 分镜提取 | `storyboard_service.py` | 场景→分镜头 |
| 场景图 | `scene_image_service.py` | 环境建立镜头 |
| 关键帧 | `visual_identity_service.py` | 接力式关键帧生成 |
| 过渡视频 | `transition_service.py` | 分镜间视频过渡 |
| 最终合成 | `movie_video_service.py` | FFmpeg拼接+BGM |

#### 数据模型
- `MovieScript` - 剧本
- `MovieScene` - 场景 (含scene_image_url)
- `MovieShot` - 分镜 (含keyframe_url, dialogue)
- `MovieCharacter` - 角色 (含avatar_url, visual_traits)
- `MovieShotTransition` - 过渡视频

### 2. AI图文说生成器 (Picture Narration)

#### 生成流程
```
文本导入 → 章节识别 → 段落分割 → 句子提取
                                    ↓
视频输出 ← 视频合成 ← 批量生成(提示词/图片/音频)
```

#### 核心服务文件
| 服务 | 文件 | 功能 |
|------|------|------|
| 项目处理 | `project_processing.py` | 文本解析、章节识别 |
| 章节管理 | `chapter.py` | 章节CRUD、状态管理 |
| 段落服务 | `paragraph.py` | 段落管理 |
| 句子服务 | `sentence.py` | 句子级素材管理 |
| 提示词生成 | `prompt.py` | LLM生成图片提示词 |
| 图片生成 | `image.py` | 调用图片生成API |
| 音频生成 | `audio.py` | TTS语音合成 |
| 视频合成 | `video_synthesis.py` | FFmpeg合成 |

#### 数据模型
- `Project` - 项目
- `Chapter` - 章节 (status: pending/confirmed/materials_prepared/video_generated)
- `Paragraph` - 段落
- `Sentence` - 句子 (含image_url, audio_url, prompt)

### 3. 发布与分发

#### B站集成
- `bilibili.py` (服务) - B站API封装
- `BilibiliAccounts.vue` - 账号管理
- `Publish.vue` - 稿件发布

#### 剪映导出
- `jianying_export.py` - 导出剪映草稿格式

---

## 🤖 AI服务供应商

### Provider架构 (`services/provider/`)
```
base.py                 # 基类定义
├── openai_provider.py      # OpenAI兼容
├── deepseek_provider.py    # DeepSeek
├── siliconflow_provider.py # 硅基流动
├── volcengine_provider.py  # 火山引擎
├── vector_engine_provider.py # 视频生成
└── custom_provider.py      # 自定义供应商
```

### 支持的AI能力
| 能力 | 供应商 | 用途 |
|------|--------|------|
| LLM | OpenAI/Claude/DeepSeek | 文本理解、提示词生成 |
| 图像生成 | Flux/SDXL/Sora_Image | 场景图、关键帧 |
| TTS | 硅基流动 index-tts2 | 语音合成 |
| 视频生成 | VectorEngine | 过渡视频 |

---

## 🗄️ 数据库模型总览

### Models索引 (`models/`)
| 模型 | 文件 | 用途 |
|------|------|------|
| User | `user.py` | 用户认证、时区偏好 |
| Project | `project.py` | 项目管理 |
| Chapter | `chapter.py` | 章节 |
| Paragraph | `paragraph.py` | 段落 |
| Sentence | `sentence.py` | 句子+素材 |
| Movie* | `movie.py` | 电影相关(Script/Scene/Shot/Character/Transition) |
| ApiKey | `api_key.py` | API密钥管理 |
| BGM | `bgm.py` | 背景音乐 |
| VideoTask | `video_task.py` | 视频任务 |
| PublishTask | `publish_task.py` | 发布任务 |

---

## 🔌 API端点索引

### 认证 (`auth.py`)
- POST `/api/v1/auth/login` - 登录
- POST `/api/v1/auth/register` - 注册
- GET `/api/v1/auth/me` - 当前用户

### 项目 (`projects.py`)
- CRUD `/api/v1/projects`
- POST `/api/v1/projects/{id}/upload` - 上传文档

### 章节 (`chapters.py`)
- CRUD `/api/v1/chapters`
- POST `/api/v1/chapters/{id}/confirm` - 确认章节

### 电影API (`movie_*.py`)
- POST `/api/v1/movie/extract-characters` - 角色提取
- POST `/api/v1/movie/extract-scenes` - 场景提取
- POST `/api/v1/movie/extract-shots` - 分镜提取
- POST `/api/v1/movie/generate-*` - 各类生成任务

### 视频任务 (`video_tasks.py`)
- POST `/api/v1/video-tasks/create` - 创建合成任务
- GET `/api/v1/video-tasks/{id}` - 查询状态

---

## 🛠️ 开发命令速查

### 后端
```bash
cd backend
uv sync                                    # 安装依赖
alembic upgrade head                       # 数据库迁移
uvicorn src.main:app --reload --port 8000  # 开发服务器
pytest                                     # 运行测试
```

### 前端
```bash
cd frontend
npm install                   # 安装依赖
npm run dev                   # 开发服务器 (3000/3001)
npm run build                 # 生产构建
npm run test:e2e             # E2E测试
```

### 基础设施
```bash
./scripts/start.sh            # 启动PostgreSQL/Redis/MinIO
docker-compose up -d          # Docker启动
```

---

## 🚀 扩展规划: 强化学习 (Reinforcement Learning)

### 潜在应用场景

#### 1. 内容质量优化
```
目标: 通过用户反馈学习生成更优质的内容
├── 提示词优化 Agent
│   ├── State: 原始文本 + 生成的提示词
│   ├── Action: 调整提示词参数/风格/关键词
│   ├── Reward: 用户对生成图片的评分/点击率
│   └── 实现位置: services/prompt.py
├── 视频合成参数优化
│   ├── State: 视频参数配置
│   ├── Action: 调整Ken Burns效果/转场时长/字幕样式
│   ├── Reward: 观看完成率/点赞数
│   └── 实现位置: services/video_synthesis.py
```

#### 2. 智能分镜决策
```
目标: 学习最佳的分镜拆分策略
├── State: 场景描述 + 角色信息
├── Action: 分镜数量/景别选择/镜头运动
├── Reward: 视频流畅度评分/观众留存
└── 实现位置: services/storyboard_service.py
```

#### 3. 角色一致性强化
```
目标: 提升角色在不同场景中的视觉一致性
├── State: 角色定妆照 + 当前场景
├── Action: 参考图权重/提示词侧重
├── Reward: 角色识别准确率(人脸相似度)
└── 实现位置: services/visual_identity_service.py
```

#### 4. 发布策略优化
```
目标: 学习最佳的内容发布时间/标签策略
├── State: 视频内容特征 + 历史发布数据
├── Action: 发布时间/标签选择/标题优化
├── Reward: 播放量/互动率
└── 实现位置: services/bilibili.py
```

### 建议的技术栈
```
强化学习框架:
├── 推荐: Stable-Baselines3 / RLlib
├── 环境: Gymnasium (自定义Env)
└── 算法: PPO / DQN / A2C

数据收集:
├── 用户反馈: 评分/点赞/观看时长
├── A/B测试: 不同策略对比
└── 日志系统: 记录所有生成参数与结果

模型存储:
├── 检查点: MinIO存储RL模型
└── 版本管理: MLflow / Weights & Biases
```

### 新增文件规划
```
backend/src/
├── rl/                          # 强化学习模块 (新建)
│   ├── __init__.py
│   ├── envs/                    # 自定义环境
│   │   ├── prompt_env.py        # 提示词优化环境
│   │   ├── video_env.py         # 视频参数环境
│   │   └── publish_env.py       # 发布策略环境
│   ├── agents/                  # RL代理
│   │   ├── prompt_agent.py
│   │   └── video_agent.py
│   ├── rewards/                 # 奖励函数
│   │   ├── quality_reward.py    # 质量评估
│   │   └── engagement_reward.py # 互动评估
│   └── training/                # 训练脚本
│       └── train_prompt_agent.py
├── services/
│   └── feedback_service.py      # 用户反馈收集 (新建)
└── models/
    └── feedback.py              # 反馈数据模型 (新建)
```

---

## 📊 关键指标追踪

### 当前功能完成度
- [x] 项目/章节管理
- [x] 图文说生成流程
- [x] 电影工作室完整流程
- [x] 角色一致性 (接力式关键帧)
- [x] B站发布集成
- [x] 剪映导出
- [ ] 强化学习优化 (规划中)
- [ ] 多语言支持
- [ ] 移动端适配

### 性能参数
- 分镜提取并发: 3
- 关键帧生成并发: 5 (场景级)
- API调用并发: 20
- 视频合成: 去重帧裁剪35帧

---

## 📝 快速跳转

| 需求 | 文件路径 |
|------|----------|
| 添加新API | `backend/src/api/v1/` |
| 添加新服务 | `backend/src/services/` |
| 添加数据模型 | `backend/src/models/` |
| 添加Celery任务 | `backend/src/tasks/` |
| 添加前端页面 | `frontend/src/views/` |
| 修改提示词模板 | `backend/src/services/movie_prompts.py` |
| 添加AI供应商 | `backend/src/services/provider/` |

---

*此文件由AI助手自动生成，用于项目索引和扩展规划追踪*
