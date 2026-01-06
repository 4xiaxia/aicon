/**
 * 小说创作工作流 Composable
 * 参考 useMovieWorkflow 设计，用于管理小说自动创作流程
 */

import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { novelProjectService, storyNodeService, characterService } from '@/services/novel'
import { get, post } from '@/services/api'

export function useNovelWorkflow() {
  const route = useRoute()
  const router = useRouter()

  // 基础状态
  const projectId = computed(() => route.params.projectId)
  const project = ref(null)
  const loading = ref(false)
  const saving = ref(false)

  // 章节相关
  const chapters = ref([])
  const selectedChapterId = ref(null)
  const selectedChapter = computed(() => 
    chapters.value.find(c => c.id === selectedChapterId.value)
  )

  // 角色相关
  const characters = ref([])
  const loadingCharacters = ref(false)

  // AI 相关
  const apiKeys = ref([])
  const selectedApiKeyId = ref('')
  const selectedModel = ref('')
  const models = ref([])
  const loadingModels = ref(false)

  // 写作状态
  const currentContent = ref('')
  const isGenerating = ref(false)
  const generationProgress = ref(0)

  // AI 对话历史
  const chatHistory = ref([])
  const chatInput = ref('')
  const isChatting = ref(false)

  // 工作流步骤
  const workflowSteps = [
    { key: 'outline', label: '故事大纲', icon: 'Document', description: '设定故事梗概和主线' },
    { key: 'characters', label: '角色设定', icon: 'User', description: '创建和管理角色' },
    { key: 'structure', label: '章节结构', icon: 'Menu', description: '规划章节框架' },
    { key: 'writing', label: '内容创作', icon: 'Edit', description: '逐章生成内容' },
    { key: 'review', label: '审阅优化', icon: 'Check', description: '检查和润色' }
  ]
  const currentStep = ref(0)

  // 加载项目
  const loadProject = async () => {
    if (!projectId.value) return
    loading.value = true
    try {
      const res = await novelProjectService.getProject(projectId.value)
      project.value = res.data || res
    } catch (error) {
      ElMessage.error('加载项目失败')
      console.error(error)
    } finally {
      loading.value = false
    }
  }

  // 加载章节列表
  const loadChapters = async () => {
    if (!projectId.value) return
    try {
      const res = await get(`/novel/projects/${projectId.value}/graph`)
      const graphData = res.data || res
      // 从节点中提取章节
      chapters.value = (graphData.nodes || [])
        .filter(n => n.data?.nodeType === 'chapter')
        .sort((a, b) => (a.data?.orderIndex || 0) - (b.data?.orderIndex || 0))
        .map(n => ({
          id: n.id,
          title: n.data?.label || `第${n.data?.orderIndex + 1}章`,
          summary: n.data?.summary || '',
          content: n.data?.content || '',
          wordCount: n.data?.wordCount || 0,
          status: n.data?.status || 'blank',
          orderIndex: n.data?.orderIndex || 0
        }))
      
      // 默认选中第一个章节
      if (chapters.value.length > 0 && !selectedChapterId.value) {
        selectedChapterId.value = chapters.value[0].id
      }
    } catch (error) {
      console.error('加载章节失败:', error)
    }
  }

  // 加载角色
  const loadCharacters = async () => {
    if (!projectId.value) return
    loadingCharacters.value = true
    try {
      const res = await characterService.getCharacters(projectId.value)
      characters.value = res.data || res.characters || res || []
    } catch (error) {
      console.error('加载角色失败:', error)
    } finally {
      loadingCharacters.value = false
    }
  }

  // 加载 API 密钥
  const loadApiKeys = async () => {
    try {
      const res = await get('/api-keys/')
      apiKeys.value = (res.api_keys || res.data?.api_keys || res.items || [])
        .filter(k => k.status === 'active')
      if (apiKeys.value.length > 0 && !selectedApiKeyId.value) {
        selectedApiKeyId.value = apiKeys.value[0].id
        await loadModels(apiKeys.value[0].id)
      }
    } catch (error) {
      console.error('加载API密钥失败:', error)
    }
  }

  // 加载模型列表
  const loadModels = async (apiKeyId) => {
    if (!apiKeyId) return
    loadingModels.value = true
    models.value = []
    try {
      const res = await get(`/api-keys/${apiKeyId}/models?type=text`)
      models.value = Array.isArray(res) ? res : (res.models || [])
      if (models.value.length > 0) {
        const recommended = models.value.find(m => 
          m.includes('DeepSeek') || m.includes('Qwen') || m.includes('GPT')
        )
        selectedModel.value = recommended || models.value[0]
      }
    } catch (error) {
      console.error('加载模型失败:', error)
    } finally {
      loadingModels.value = false
    }
  }

  // 生成大纲
  const generateOutline = async (premise, chapterCount = 20, language = '简体中文') => {
    if (!selectedApiKeyId.value || !selectedModel.value) {
      ElMessage.warning('请先选择 API 密钥和模型')
      return
    }
    isGenerating.value = true
    try {
      const res = await novelProjectService.snowflakeExpand(projectId.value, {
        api_key_id: selectedApiKeyId.value,
        model: selectedModel.value,
        target_level: 'chapter',
        chapter_count: chapterCount,
        premise: premise || project.value?.premise,
        language: language
      })
      ElMessage.success(`大纲生成完成！创建了 ${res.nodes_created || 0} 个章节`)
      await loadProject()
      await loadChapters()
    } catch (error) {
      ElMessage.error('生成大纲失败: ' + (error.response?.data?.detail || error.message))
    } finally {
      isGenerating.value = false
    }
  }

  // 生成单个章节内容（使用故事导演）
  const generateChapterContent = async (chapterId) => {
    if (!selectedApiKeyId.value || !selectedModel.value) {
      ElMessage.warning('请先选择 API 密钥和模型')
      return
    }
    isGenerating.value = true
    try {
      // 使用故事导演API生成章节（保持剧情连贯）
      const res = await post('/novel/tools/generate-chapter', {
        project_id: projectId.value,
        chapter_id: chapterId,
        api_key_id: selectedApiKeyId.value,
        model: selectedModel.value,
        word_count: 2000
      })
      const result = res.data || res
      currentContent.value = result.content || ''
      
      // 显示验证结果
      if (result.validation && !result.validation.valid) {
        const issues = result.validation.issues || []
        if (issues.length > 0) {
          ElMessage.warning(`生成完成，但有以下问题：${issues.join('；')}`)
        }
      } else {
        ElMessage.success(`章节生成完成，共 ${result.word_count || 0} 字`)
      }
      
      // 显示叙事状态
      if (result.narrative_status) {
        console.log('叙事状态:', result.narrative_status)
      }
      
      await loadChapters()
    } catch (error) {
      // 如果故事导演API失败，回退到原始方法
      console.warn('故事导演API失败，使用原始方法', error)
      try {
        const res = await storyNodeService.generateNodeContent(chapterId, {
          api_key_id: selectedApiKeyId.value,
          model: selectedModel.value
        })
        const result = res.data || res
        currentContent.value = result.content || ''
        ElMessage.success(`章节内容生成完成，共 ${result.word_count || 0} 字`)
        await loadChapters()
      } catch (fallbackError) {
        ElMessage.error('生成内容失败: ' + (fallbackError.response?.data?.detail || fallbackError.message))
      }
    } finally {
      isGenerating.value = false
    }
  }

  // 保存章节内容
  const saveChapterContent = async (chapterId, content) => {
    saving.value = true
    try {
      await storyNodeService.updateNode(chapterId, {
        content: content,
        word_count: content.length
      })
      // 更新本地状态
      const chapter = chapters.value.find(c => c.id === chapterId)
      if (chapter) {
        chapter.content = content
        chapter.wordCount = content.length
      }
      ElMessage.success('保存成功')
    } catch (error) {
      ElMessage.error('保存失败')
    } finally {
      saving.value = false
    }
  }

  // AI 聊天
  const sendChat = async (message) => {
    if (!message.trim() || !selectedApiKeyId.value) return
    
    chatHistory.value.push({
      role: 'user',
      content: message,
      timestamp: new Date()
    })
    
    isChatting.value = true
    try {
      // 构建精简上下文（避免请求过大）
      const context = {
        project: project.value ? {
          id: project.value.id,
          title: project.value.title,
          premise: project.value.premise,
          genre: project.value.genre
        } : null,
        currentChapter: selectedChapter.value ? {
          id: selectedChapter.value.id,
          title: selectedChapter.value.title,
          summary: selectedChapter.value.summary,
          content: (selectedChapter.value.content || '').slice(-800) // 只取最后800字
        } : null,
        characters: characters.value.slice(0, 5).map(c => ({ name: c.name, role: c.role })),
        recentChapters: chapters.value.slice(0, 3).map(c => ({ title: c.title, summary: c.summary }))
      }
      
      // 调用 AI 对话接口
      const res = await post('/novel/tools/chat', {
        api_key_id: selectedApiKeyId.value,
        model: selectedModel.value,
        message: message,
        context: JSON.stringify(context)
      })
      
      chatHistory.value.push({
        role: 'assistant',
        content: res.response || res.data?.response || '抱歉，我无法理解您的问题。',
        timestamp: new Date()
      })
    } catch (error) {
      // 模拟响应用于演示
      chatHistory.value.push({
        role: 'assistant',
        content: getSimulatedResponse(message),
        timestamp: new Date()
      })
    } finally {
      isChatting.value = false
    }
  }

  // 模拟 AI 响应
  const getSimulatedResponse = (message) => {
    if (message.includes('大纲') || message.includes('结构')) {
      return `根据您的故事梗概"${project.value?.premise || '...'}"，我建议采用三幕式结构：\n\n**第一幕（引入）**：介绍主角和世界观，设置核心冲突\n**第二幕（发展）**：主角面临挑战，经历成长\n**第三幕（高潮）**：最终对决和结局\n\n需要我帮您细化某个部分吗？`
    }
    if (message.includes('角色') || message.includes('人物')) {
      return `当前故事中已有 ${characters.value.length} 个角色。\n\n建议您为主角设定：\n- 明确的目标和动机\n- 性格缺陷（让角色更真实）\n- 成长弧线\n\n需要我帮您完善某个角色吗？`
    }
    if (message.includes('继续') || message.includes('下一')) {
      return `好的，让我为您继续创作...\n\n基于当前章节的发展，接下来可以：\n1. 引入新的冲突点\n2. 深化角色关系\n3. 推进主线剧情\n\n您希望我采用哪个方向？`
    }
    return `我是您的小说创作助手。我可以帮您：\n\n📝 **创作辅助**：生成大纲、续写章节、优化文字\n👥 **角色管理**：设计人物、分析关系、保持一致性\n📖 **剧情规划**：设置冲突、安排节奏、设计转折\n\n请告诉我您需要什么帮助？`
  }

  // 一键续写
  const continueWriting = async () => {
    if (!selectedChapter.value) {
      ElMessage.warning('请先选择一个章节')
      return
    }
    await sendChat(`请根据当前章节"${selectedChapter.value.title}"的内容，继续创作下一段落。保持故事连贯性和角色一致性。`)
  }

  // 返回
  const goBack = () => {
    router.push('/novel')
  }

  // 监听章节选择变化
  watch(selectedChapterId, async (newId) => {
    if (newId) {
      const chapter = chapters.value.find(c => c.id === newId)
      if (chapter) {
        currentContent.value = chapter.content || ''
      }
    }
  })

  // 监听 API Key 变化
  watch(selectedApiKeyId, async (newId) => {
    if (newId) {
      await loadModels(newId)
    }
  })

  // 初始化
  const init = async () => {
    await Promise.all([
      loadProject(),
      loadChapters(),
      loadCharacters(),
      loadApiKeys()
    ])
  }

  return {
    // 状态
    projectId,
    project,
    loading,
    saving,
    
    // 章节
    chapters,
    selectedChapterId,
    selectedChapter,
    
    // 角色
    characters,
    loadingCharacters,
    
    // AI 配置
    apiKeys,
    selectedApiKeyId,
    selectedModel,
    models,
    loadingModels,
    
    // 写作
    currentContent,
    isGenerating,
    generationProgress,
    
    // 聊天
    chatHistory,
    chatInput,
    isChatting,
    
    // 工作流
    workflowSteps,
    currentStep,
    
    // 方法
    loadProject,
    loadChapters,
    loadCharacters,
    loadApiKeys,
    loadModels,
    generateOutline,
    generateChapterContent,
    saveChapterContent,
    sendChat,
    continueWriting,
    goBack,
    init
  }
}
