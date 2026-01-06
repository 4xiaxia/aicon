<template>
  <div class="novel-studio-layout">
    <!-- 左侧边栏：章节大纲 -->
    <aside class="sidebar-left">
      <div class="sidebar-header">
        <el-button text @click="goBack" class="back-btn">
          <el-icon><ArrowLeft /></el-icon>
        </el-button>
        <h3>{{ project?.title || '小说工作室' }}</h3>
      </div>
      
      <!-- 项目状态 -->
      <div class="project-stats" v-if="project">
        <div class="stat-item">
          <span class="stat-value">{{ formatWordCount(totalWords) }}</span>
          <span class="stat-label">总字数</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">{{ chapters.length }}</span>
          <span class="stat-label">章节</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">{{ characters.length }}</span>
          <span class="stat-label">角色</span>
        </div>
      </div>
      
      <el-divider />
      
      <!-- 章节列表 -->
      <div class="chapter-list">
        <div class="chapter-list-header">
          <span>章节大纲</span>
          <el-button text size="small" @click="showOutlineDialog = true">
            <el-icon><Plus /></el-icon>
          </el-button>
        </div>
        
        <div v-if="chapters.length === 0" class="empty-chapters">
          <el-empty description="暂无章节" :image-size="60">
            <el-button type="primary" size="small" @click="handleGenerateOutline">
              <el-icon><MagicStick /></el-icon> AI生成大纲
            </el-button>
          </el-empty>
        </div>
        
        <el-scrollbar v-else height="calc(100vh - 320px)">
          <div 
            v-for="chapter in chapters" 
            :key="chapter.id"
            class="chapter-item"
            :class="{ active: selectedChapterId === chapter.id }"
            @click="selectChapter(chapter.id)"
          >
            <div class="chapter-title">
              <el-icon v-if="chapter.status === 'completed'" color="#67c23a"><Check /></el-icon>
              <el-icon v-else-if="chapter.status === 'writing'" color="#e6a23c"><Edit /></el-icon>
              <el-icon v-else color="#909399"><Document /></el-icon>
              <span>{{ chapter.title }}</span>
            </div>
            <div class="chapter-meta">
              <span>{{ chapter.wordCount || 0 }}字</span>
            </div>
          </div>
        </el-scrollbar>
      </div>
      
      <!-- 角色快捷入口 -->
      <div class="character-quick">
        <div class="section-header" @click="showCharacterPanel = !showCharacterPanel">
          <span><el-icon><User /></el-icon> 角色 ({{ characters.length }})</span>
          <el-icon><ArrowDown v-if="!showCharacterPanel" /><ArrowUp v-else /></el-icon>
        </div>
        <el-collapse-transition>
          <div v-show="showCharacterPanel" class="character-list">
            <div 
              v-for="char in characters.slice(0, 5)" 
              :key="char.id" 
              class="character-tag"
            >
              {{ char.name }}
            </div>
            <el-button v-if="characters.length > 5" text size="small">
              查看全部 {{ characters.length }} 个角色
            </el-button>
          </div>
        </el-collapse-transition>
      </div>
    </aside>

    <!-- 中间主内容区：阅读/写作 -->
    <main class="main-content">
      <!-- 顶部工具栏 -->
      <div class="content-toolbar">
        <div class="toolbar-left">
          <el-button-group>
            <el-button :type="viewMode === 'read' ? 'primary' : 'default'" @click="viewMode = 'read'">
              <el-icon><Reading /></el-icon> 阅读
            </el-button>
            <el-button :type="viewMode === 'write' ? 'primary' : 'default'" @click="viewMode = 'write'">
              <el-icon><Edit /></el-icon> 编辑
            </el-button>
          </el-button-group>
        </div>
        <div class="toolbar-center">
          <span v-if="selectedChapter" class="current-chapter">
            {{ selectedChapter.title }}
          </span>
        </div>
        <div class="toolbar-right">
          <el-button @click="handleSave" :loading="saving" :disabled="!hasChanges">
            <el-icon><Folder /></el-icon> 保存
          </el-button>
          <el-button type="success" @click="handleContinueWrite" :loading="isGenerating">
            <el-icon><MagicStick /></el-icon> AI续写
          </el-button>
        </div>
      </div>
      
      <!-- 内容区域 -->
      <div class="content-area" v-loading="isGenerating" element-loading-text="AI创作中...">
        <template v-if="selectedChapter">
          <!-- 阅读模式 -->
          <div v-if="viewMode === 'read'" class="read-view" @mouseup="handleTextSelection">
            <article class="novel-content" ref="contentRef">
              <h1>{{ selectedChapter.title }}</h1>
              <div class="chapter-summary" v-if="selectedChapter.summary">
                <el-alert type="info" :closable="false">
                  <strong>本章简介：</strong>{{ selectedChapter.summary }}
                </el-alert>
              </div>
              <div class="chapter-text" v-html="formatContent(currentContent)"></div>
              <div v-if="!currentContent" class="empty-content">
                <el-empty description="本章暂无内容">
                  <el-button type="primary" @click="handleGenerateChapter">
                    <el-icon><MagicStick /></el-icon> AI生成本章
                  </el-button>
                </el-empty>
              </div>
            </article>
          </div>
          
          <!-- 文本选中快捷操作弹窗 -->
          <Teleport to="body">
            <div 
              v-if="showSelectionPopup && selectedText" 
              class="selection-popup"
              :style="{ top: popupPosition.y + 'px', left: popupPosition.x + 'px' }"
            >
              <div class="popup-actions">
                <el-button size="small" @click="handleSelectionAction('chat')">
                  <el-icon><ChatDotRound /></el-icon> 发送到AI
                </el-button>
                <el-button size="small" @click="handleSelectionAction('continue')">
                  <el-icon><Right /></el-icon> 从此续写
                </el-button>
                <el-button size="small" @click="handleSelectionAction('optimize')">
                  <el-icon><MagicStick /></el-icon> 优化润色
                </el-button>
                <el-button size="small" @click="handleSelectionAction('explain')">
                  <el-icon><QuestionFilled /></el-icon> 解释分析
                </el-button>
              </div>
            </div>
          </Teleport>
          
          <!-- 编辑模式 -->
          <div v-else class="write-view">
            <el-input
              v-model="currentContent"
              type="textarea"
              :autosize="{ minRows: 20 }"
              placeholder="开始创作你的故事..."
              class="content-editor"
              @input="handleContentChange"
            />
            <div class="editor-stats">
              <span>字数：{{ currentContent.length }}</span>
              <span v-if="hasChanges" class="unsaved">未保存</span>
            </div>
          </div>
        </template>
        
        <!-- 未选择章节 -->
        <div v-else class="no-selection">
          <el-empty description="请从左侧选择章节，或生成新大纲">
            <el-button type="primary" @click="handleGenerateOutline">
              <el-icon><MagicStick /></el-icon> AI生成故事大纲
            </el-button>
          </el-empty>
        </div>
      </div>
    </main>

    <!-- 右侧边栏：AI助手 & 风格配置 -->
    <aside class="sidebar-right">
      <el-tabs v-model="rightPanelTab" class="right-panel-tabs">
        <el-tab-pane label="AI助手" name="assistant">
          <div class="ai-assistant">
            <div class="ai-config">
              <el-select v-model="selectedApiKeyId" placeholder="选择API密钥" size="small" @change="handleApiKeyChange">
                <el-option v-for="key in apiKeys" :key="key.id" :label="key.name" :value="key.id" />
              </el-select>
              <el-select v-model="selectedModel" placeholder="选择模型" size="small" filterable :loading="loadingModels">
                <el-option v-for="model in models" :key="model" :label="model" :value="model" />
              </el-select>
            </div>
            
            <!-- 快捷操作 -->
        <div class="quick-actions">
          <el-button size="small" @click="sendQuickChat('帮我分析当前剧情')">
            <el-icon><TrendCharts /></el-icon> 剧情分析
          </el-button>
          <el-button size="small" @click="sendQuickChat('给我一些创作建议')">
            <el-icon><Sunny /></el-icon> 创作建议
          </el-button>
          <el-button size="small" @click="sendQuickChat('检查角色一致性')">
            <el-icon><User /></el-icon> 角色检查
          </el-button>
        </div>
        
        <!-- 对话历史 -->
        <div class="chat-history" ref="chatHistoryRef">
          <el-scrollbar height="calc(100vh - 400px)">
            <div v-if="chatHistory.length === 0" class="chat-empty">
              <p>👋 你好！我是你的AI创作助手</p>
              <p>我可以帮你：</p>
              <ul>
                <li>📝 生成故事大纲和章节</li>
                <li>👥 设计和管理角色</li>
                <li>✨ 续写和优化内容</li>
                <li>🔍 分析剧情和建议</li>
              </ul>
            </div>
            <div v-for="(msg, idx) in chatHistory" :key="idx" class="chat-message" :class="msg.role">
              <div class="message-avatar">
                <el-icon v-if="msg.role === 'user'"><UserFilled /></el-icon>
                <el-icon v-else><ChatDotRound /></el-icon>
              </div>
              <div class="message-content">
                <div class="message-text" v-html="formatMarkdown(msg.content)"></div>
                <div class="message-time">{{ formatTime(msg.timestamp) }}</div>
              </div>
            </div>
            <div v-if="isChatting" class="chat-message assistant typing">
              <div class="message-avatar"><el-icon><ChatDotRound /></el-icon></div>
              <div class="message-content">
                <div class="typing-indicator">
                  <span></span><span></span><span></span>
                </div>
              </div>
            </div>
          </el-scrollbar>
        </div>
        
        <!-- 输入框 -->
        <div class="chat-input">
          <el-input
            v-model="chatInput"
            type="textarea"
            :rows="2"
            placeholder="输入问题或指令..."
            @keydown.enter.ctrl="handleSendChat"
          />
          <el-button type="primary" @click="handleSendChat" :loading="isChatting" :disabled="!chatInput.trim()">
            <el-icon><Promotion /></el-icon>
          </el-button>
        </div>
          </div>
        </el-tab-pane>
        
        <el-tab-pane label="风格约束" name="style">
          <StylePanel
            :project-id="projectId"
            :characters="characters"
            :api-key-id="selectedApiKeyId"
            :model="selectedModel"
            @config-saved="handleStyleConfigSaved"
          />
        </el-tab-pane>
      </el-tabs>
    </aside>

    <!-- 大纲生成对话框 -->
    <el-dialog v-model="showOutlineDialog" title="生成故事大纲" width="500px">
      <el-form label-width="100px">
        <el-form-item label="故事梗概">
          <el-input v-model="outlineForm.premise" type="textarea" :rows="3" placeholder="一句话描述你的故事..." />
        </el-form-item>
        <el-form-item label="目标章节数">
          <el-slider v-model="outlineForm.chapterCount" :min="5" :max="100" show-input />
        </el-form-item>
        <el-form-item label="故事类型">
          <el-select v-model="outlineForm.genre" placeholder="选择类型">
            <el-option label="奇幻" value="fantasy" />
            <el-option label="科幻" value="sci-fi" />
            <el-option label="言情" value="romance" />
            <el-option label="悬疑" value="mystery" />
            <el-option label="历史" value="historical" />
            <el-option label="都市" value="urban" />
          </el-select>
        </el-form-item>
        <el-form-item label="生成语言">
          <el-select v-model="outlineForm.language" placeholder="选择语言">
            <el-option label="简体中文" value="简体中文" />
            <el-option label="繁體中文" value="繁體中文" />
            <el-option label="English" value="English" />
            <el-option label="日本語" value="日本語" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showOutlineDialog = false">取消</el-button>
        <el-button type="primary" @click="confirmGenerateOutline" :loading="isGenerating">
          <el-icon><MagicStick /></el-icon> 开始生成
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  ArrowLeft, ArrowDown, ArrowUp, Plus, Check, Edit, Document, 
  User, Reading, Folder, MagicStick, ChatDotRound, UserFilled,
  Promotion, TrendCharts, Sunny, Right, QuestionFilled
} from '@element-plus/icons-vue'
import { useNovelWorkflow } from '@/composables/useNovelWorkflow'
import StylePanel from './panels/StylePanel.vue'

const props = defineProps({
  projectId: { type: String, required: true }
})

const rightPanelTab = ref('assistant')

const {
  project,
  loading,
  saving,
  chapters,
  selectedChapterId,
  selectedChapter,
  characters,
  apiKeys,
  selectedApiKeyId,
  selectedModel,
  models,
  loadingModels,
  currentContent,
  isGenerating,
  chatHistory,
  chatInput,
  isChatting,
  loadModels,
  generateOutline,
  generateChapterContent,
  saveChapterContent,
  sendChat,
  goBack,
  init
} = useNovelWorkflow()

// 本地状态
const viewMode = ref('read')
const showCharacterPanel = ref(true)
const showOutlineDialog = ref(false)
const hasChanges = ref(false)
const chatHistoryRef = ref(null)
const contentRef = ref(null)

// 文本选中相关状态
const selectedText = ref('')
const showSelectionPopup = ref(false)
const popupPosition = ref({ x: 0, y: 0 })

const outlineForm = ref({
  premise: '',
  chapterCount: 20,
  genre: 'fantasy',
  language: '简体中文'
})

// 计算属性
const totalWords = computed(() => {
  return chapters.value.reduce((sum, c) => sum + (c.wordCount || 0), 0)
})

// 方法
const formatWordCount = (count) => {
  if (!count) return '0'
  if (count >= 10000) return (count / 10000).toFixed(1) + '万'
  return count.toString()
}

const formatContent = (content) => {
  if (!content) return ''
  return content.split('\n').map(p => `<p>${p}</p>`).join('')
}

const formatMarkdown = (text) => {
  if (!text) return ''
  return text
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br>')
}

const formatTime = (timestamp) => {
  if (!timestamp) return ''
  const date = new Date(timestamp)
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

const selectChapter = async (chapterId) => {
  if (chapterId === selectedChapterId.value) return
  
  if (hasChanges.value) {
    // 提示用户是否放弃更改
    try {
      await ElMessageBox.confirm('当前章节有未保存的更改，是否放弃？', '提示', {
        confirmButtonText: '放弃更改',
        cancelButtonText: '继续编辑',
        type: 'warning'
      })
      hasChanges.value = false
    } catch {
      return // 用户选择继续编辑
    }
  }
  
  selectedChapterId.value = chapterId
  // 强制更新内容
  const chapter = chapters.value.find(c => c.id === chapterId)
  if (chapter) {
    currentContent.value = chapter.content || ''
  }
}

const handleContentChange = () => {
  hasChanges.value = true
}

const handleSave = async () => {
  if (!selectedChapterId.value) return
  await saveChapterContent(selectedChapterId.value, currentContent.value)
  hasChanges.value = false
}

const handleApiKeyChange = async (keyId) => {
  await loadModels(keyId)
}

const handleGenerateOutline = () => {
  outlineForm.value.premise = project.value?.premise || ''
  showOutlineDialog.value = true
}

const confirmGenerateOutline = async () => {
  if (!outlineForm.value.premise) {
    ElMessage.warning('请输入故事梗概')
    return
  }
  await generateOutline(outlineForm.value.premise, outlineForm.value.chapterCount, outlineForm.value.language)
  showOutlineDialog.value = false
}

const handleGenerateChapter = async () => {
  if (!selectedChapterId.value) return
  await generateChapterContent(selectedChapterId.value)
}

const handleContinueWrite = async () => {
  const prompt = `请基于以下内容继续创作：\n\n${currentContent.value.slice(-500)}\n\n要求：保持文风一致，自然衔接，约300-500字。`
  await sendChat(prompt)
}

const handleSendChat = async () => {
  if (!chatInput.value.trim()) return
  const message = chatInput.value
  chatInput.value = ''
  await sendChat(message)
  await nextTick()
  scrollChatToBottom()
}

const sendQuickChat = async (message) => {
  chatInput.value = message
  await handleSendChat()
}

const handleStyleConfigSaved = (config) => {
  ElMessage.success('风格约束已保存，将应用于后续内容生成')
}

// 文本选中处理
const handleTextSelection = (event) => {
  const selection = window.getSelection()
  const text = selection.toString().trim()
  
  if (text && text.length > 0) {
    selectedText.value = text
    // 计算弹窗位置
    const range = selection.getRangeAt(0)
    const rect = range.getBoundingClientRect()
    popupPosition.value = {
      x: rect.left + (rect.width / 2) - 100,
      y: rect.top - 50 + window.scrollY
    }
    showSelectionPopup.value = true
  } else {
    showSelectionPopup.value = false
    selectedText.value = ''
  }
}

// 处理选中文本操作
const handleSelectionAction = async (action) => {
  const text = selectedText.value
  showSelectionPopup.value = false
  rightPanelTab.value = 'assistant' // 切换到AI助手面板
  
  let prompt = ''
  switch (action) {
    case 'chat':
      prompt = `请针对以下选中的文本内容进行分析或回答问题：\n\n"${text}"\n\n请问您想了解什么？`
      chatInput.value = `关于这段内容："${text.slice(0, 100)}${text.length > 100 ? '...' : ''}"`
      break
    case 'continue':
      prompt = `请基于以下内容继续创作，保持文风一致，自然衔接：\n\n"${text}"\n\n要求：约300-500字，承接上文风格。`
      await sendChat(prompt)
      break
    case 'optimize':
      prompt = `请对以下文本进行优化润色，保持原意不变，提升文学性和可读性：\n\n"${text}"\n\n请给出优化后的版本。`
      await sendChat(prompt)
      break
    case 'explain':
      prompt = `请分析以下文本的写作技巧和特点：\n\n"${text}"\n\n从叙事手法、人物刻画、氛围营造等角度进行分析。`
      await sendChat(prompt)
      break
  }
  
  selectedText.value = ''
  window.getSelection()?.removeAllRanges()
}

// 点击其他地方关闭弹窗
const handleClickOutside = (event) => {
  if (showSelectionPopup.value && !event.target.closest('.selection-popup')) {
    showSelectionPopup.value = false
  }
}

const scrollChatToBottom = () => {
  if (chatHistoryRef.value) {
    const el = chatHistoryRef.value.$el || chatHistoryRef.value
    el.scrollTop = el.scrollHeight
  }
}

// 监听聊天历史变化，自动滚动
watch(chatHistory, () => {
  nextTick(scrollChatToBottom)
}, { deep: true })

// 初始化
onMounted(() => {
  init()
  document.addEventListener('click', handleClickOutside)
})

onUnmounted(() => {
  document.removeEventListener('click', handleClickOutside)
})
</script>

<style scoped>
.novel-studio-layout {
  display: flex;
  height: 100vh;
  background: #f5f7fa;
}

/* 左侧边栏 */
.sidebar-left {
  width: 280px;
  background: #fff;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.sidebar-header {
  padding: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
  border-bottom: 1px solid #e4e7ed;
}

.sidebar-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.back-btn {
  padding: 4px;
}

.project-stats {
  display: flex;
  padding: 12px 16px;
  gap: 16px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.stat-value {
  font-size: 18px;
  font-weight: 600;
  color: #409eff;
}

.stat-label {
  font-size: 12px;
  color: #909399;
}

.chapter-list {
  flex: 1;
  overflow: hidden;
}

.chapter-list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 16px;
  font-weight: 500;
  color: #606266;
}

.empty-chapters {
  padding: 20px;
}

.chapter-item {
  padding: 12px 16px;
  cursor: pointer;
  border-left: 3px solid transparent;
  transition: all 0.2s;
}

.chapter-item:hover {
  background: #f5f7fa;
}

.chapter-item.active {
  background: #ecf5ff;
  border-left-color: #409eff;
}

.chapter-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}

.chapter-meta {
  margin-top: 4px;
  margin-left: 24px;
  font-size: 12px;
  color: #909399;
}

.character-quick {
  border-top: 1px solid #e4e7ed;
  padding: 12px 16px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  cursor: pointer;
  font-size: 14px;
  color: #606266;
}

.character-list {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.character-tag {
  padding: 4px 8px;
  background: #f0f2f5;
  border-radius: 4px;
  font-size: 12px;
}

/* 主内容区 */
.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.content-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 20px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
}

.toolbar-center {
  font-size: 16px;
  font-weight: 500;
}

.current-chapter {
  color: #303133;
}

.content-area {
  flex: 1;
  overflow: auto;
  padding: 20px;
}

.read-view, .write-view {
  max-width: 800px;
  margin: 0 auto;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.read-view {
  padding: 40px;
}

.novel-content h1 {
  text-align: center;
  font-size: 24px;
  margin-bottom: 24px;
  color: #303133;
}

.chapter-summary {
  margin-bottom: 24px;
}

.chapter-text {
  font-size: 16px;
  line-height: 2;
  color: #303133;
}

.chapter-text p {
  text-indent: 2em;
  margin-bottom: 16px;
}

.empty-content {
  padding: 60px 0;
  text-align: center;
}

.write-view {
  padding: 20px;
}

.content-editor :deep(.el-textarea__inner) {
  font-size: 16px;
  line-height: 2;
  border: none;
  padding: 20px;
  min-height: 500px;
}

.editor-stats {
  display: flex;
  justify-content: space-between;
  padding: 8px 20px;
  font-size: 12px;
  color: #909399;
  border-top: 1px solid #e4e7ed;
}

.unsaved {
  color: #e6a23c;
}

.no-selection {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}

/* 右侧AI助手 */
.sidebar-right {
  width: 360px;
  background: #fff;
  border-left: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
}

.ai-assistant {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.assistant-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 16px;
  font-size: 16px;
  font-weight: 600;
  border-bottom: 1px solid #e4e7ed;
}

.ai-config {
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  border-bottom: 1px solid #e4e7ed;
}

.quick-actions {
  padding: 12px 16px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  border-bottom: 1px solid #e4e7ed;
}

.chat-history {
  flex: 1;
  overflow: hidden;
}

.chat-empty {
  padding: 20px;
  color: #606266;
  font-size: 14px;
  line-height: 1.8;
}

.chat-empty ul {
  padding-left: 20px;
  margin: 8px 0;
}

.chat-message {
  display: flex;
  gap: 12px;
  padding: 12px 16px;
}

.chat-message.user {
  background: #f5f7fa;
}

.message-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #e4e7ed;
  flex-shrink: 0;
}

.chat-message.user .message-avatar {
  background: #409eff;
  color: #fff;
}

.chat-message.assistant .message-avatar {
  background: #67c23a;
  color: #fff;
}

.message-content {
  flex: 1;
  min-width: 0;
}

.message-text {
  font-size: 14px;
  line-height: 1.6;
  color: #303133;
}

.message-time {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.typing-indicator {
  display: flex;
  gap: 4px;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  background: #c0c4cc;
  border-radius: 50%;
  animation: typing 1s infinite;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%, 100% { opacity: 0.3; }
  50% { opacity: 1; }
}

.chat-input {
  padding: 12px 16px;
  border-top: 1px solid #e4e7ed;
  display: flex;
  gap: 8px;
  align-items: flex-end;
}

.chat-input .el-textarea {
  flex: 1;
}

.chat-input .el-button {
  flex-shrink: 0;
}

.right-panel-tabs {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.right-panel-tabs :deep(.el-tabs__content) {
  flex: 1;
  overflow: auto;
}

.right-panel-tabs :deep(.el-tab-pane) {
  height: 100%;
}

/* 文本选中弹窗样式 */
.selection-popup {
  position: fixed;
  z-index: 9999;
  background: white;
  border-radius: 8px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
  padding: 8px;
  animation: popupFadeIn 0.15s ease-out;
}

.selection-popup::after {
  content: '';
  position: absolute;
  bottom: -6px;
  left: 50%;
  transform: translateX(-50%);
  border-left: 6px solid transparent;
  border-right: 6px solid transparent;
  border-top: 6px solid white;
}

.popup-actions {
  display: flex;
  gap: 4px;
}

.popup-actions .el-button {
  padding: 6px 10px;
  font-size: 12px;
}

@keyframes popupFadeIn {
  from {
    opacity: 0;
    transform: translateY(5px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
