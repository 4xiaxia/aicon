<template>
  <div class="novel-workflow">
    <!-- 顶部导航 -->
    <header class="workflow-header">
      <div class="header-left">
        <el-button text @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
        </el-button>
        <div class="project-info">
          <h2>{{ project?.title || '小说工作室' }}</h2>
          <el-tag :type="getStepStatus(currentStep)" size="small">
            {{ steps[currentStep]?.title }}
          </el-tag>
        </div>
      </div>
      <div class="header-center">
        <el-progress 
          :percentage="(currentStep + 1) / steps.length * 100" 
          :stroke-width="6"
          :show-text="false"
          style="width: 300px"
        />
        <span class="progress-text">{{ currentStep + 1 }} / {{ steps.length }}</span>
      </div>
      <div class="header-right">
        <el-button @click="saveProgress">
          <el-icon><Folder /></el-icon> 保存进度
        </el-button>
        <el-button type="primary" @click="exportNovel">
          <el-icon><Download /></el-icon> 导出小说
        </el-button>
      </div>
    </header>

    <!-- 工作流步骤条 -->
    <div class="workflow-steps">
      <div 
        v-for="(step, index) in steps" 
        :key="step.id"
        class="step-item"
        :class="{ 
          active: currentStep === index,
          completed: index < currentStep,
          disabled: index > currentStep + 1
        }"
        @click="goToStep(index)"
      >
        <div class="step-icon">
          <el-icon v-if="index < currentStep"><Check /></el-icon>
          <span v-else>{{ index + 1 }}</span>
        </div>
        <div class="step-info">
          <span class="step-title">{{ step.title }}</span>
          <span class="step-desc">{{ step.description }}</span>
        </div>
      </div>
    </div>

    <!-- 主内容区域 -->
    <main class="workflow-content" v-loading="loading">
      <!-- Step 1: 故事大纲 -->
      <div v-if="currentStep === 0" class="step-panel">
        <OutlinePanel 
          :project="project"
          :outline="outline"
          @update="updateOutline"
          @generate="generateOutline"
        />
      </div>

      <!-- Step 2: 角色塑造 -->
      <div v-else-if="currentStep === 1" class="step-panel">
        <CharacterPanel 
          :characters="characters"
          :relationships="relationships"
          @update="updateCharacters"
          @generate="generateCharacters"
        />
      </div>

      <!-- Step 3: 故事线管理 -->
      <div v-else-if="currentStep === 2" class="step-panel">
        <StorylinePanel 
          :storylines="storylines"
          :constraints="constraints"
          @update="updateStorylines"
        />
      </div>

      <!-- Step 4: 章节填充 -->
      <div v-else-if="currentStep === 3" class="step-panel">
        <ChapterWritingPanel 
          :chapters="chapters"
          :characters="characters"
          :constraints="constraints"
          @update="updateChapter"
          @generate="generateChapter"
        />
      </div>

      <!-- Step 5: 格式规范 -->
      <div v-else-if="currentStep === 4" class="step-panel">
        <FormatPanel 
          :chapters="chapters"
          @format="formatChapter"
          @proofread="proofreadChapter"
        />
      </div>

      <!-- Step 6: 反AI洗练 -->
      <div v-else-if="currentStep === 5" class="step-panel">
        <HumanizePanel 
          :chapters="chapters"
          @humanize="humanizeChapter"
          @check="checkAIScore"
        />
      </div>

      <!-- Step 7: 终审发布 -->
      <div v-else-if="currentStep === 6" class="step-panel">
        <FinalReviewPanel 
          :project="project"
          :chapters="chapters"
          :statistics="statistics"
          @export="exportNovel"
        />
      </div>
    </main>

    <!-- 底部导航 -->
    <footer class="workflow-footer">
      <el-button 
        :disabled="currentStep === 0" 
        @click="prevStep"
      >
        <el-icon><ArrowLeft /></el-icon> 上一步
      </el-button>
      <div class="step-actions">
        <el-button @click="showHelp = true">
          <el-icon><QuestionFilled /></el-icon> 帮助
        </el-button>
      </div>
      <el-button 
        type="primary"
        :disabled="!canProceed"
        @click="nextStep"
      >
        {{ currentStep === steps.length - 1 ? '完成' : '下一步' }}
        <el-icon><ArrowRight /></el-icon>
      </el-button>
    </footer>

    <!-- 帮助对话框 -->
    <el-dialog v-model="showHelp" title="创作指南" width="600px">
      <div class="help-content">
        <h4>{{ steps[currentStep]?.title }}</h4>
        <p>{{ steps[currentStep]?.helpText }}</p>
        <el-divider />
        <h5>创作技巧</h5>
        <ul>
          <li v-for="tip in steps[currentStep]?.tips" :key="tip">{{ tip }}</li>
        </ul>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { 
  ArrowLeft, ArrowRight, Check, Folder, Download, QuestionFilled 
} from '@element-plus/icons-vue'

// 子组件 (后续创建)
import OutlinePanel from './panels/OutlinePanel.vue'
import CharacterPanel from './panels/CharacterPanel.vue'
import StorylinePanel from './panels/StorylinePanel.vue'
import ChapterWritingPanel from './panels/ChapterWritingPanel.vue'
import FormatPanel from './panels/FormatPanel.vue'
import HumanizePanel from './panels/HumanizePanel.vue'
import FinalReviewPanel from './panels/FinalReviewPanel.vue'

const props = defineProps({
  projectId: { type: String, required: true }
})

const route = useRoute()
const router = useRouter()

// 状态
const loading = ref(false)
const currentStep = ref(0)
const showHelp = ref(false)
const project = ref(null)
const outline = ref({
  premise: '',
  theme: '',
  genre: '',
  targetWords: 50000,
  chapterCount: 20,
  structure: []
})
const characters = ref([])
const relationships = ref([])
const storylines = ref([])
const constraints = ref([])
const chapters = ref([])

// 工作流步骤定义
const steps = ref([
  {
    id: 'outline',
    title: '故事大纲',
    description: '构建故事骨架',
    helpText: '在这一步，你需要确定故事的核心主题、类型和基本结构。AI会帮助你扩展一句话梗概为完整的故事框架。',
    tips: [
      '一句话梗概要包含主角、目标和核心冲突',
      '明确故事的类型有助于AI生成更符合风格的内容',
      '20章短篇建议每章2000-3000字'
    ]
  },
  {
    id: 'characters',
    title: '角色塑造',
    description: '创建人物关系网',
    helpText: '设计主要角色的性格特点、背景故事和人物关系。人物关系网会帮助AI在创作时保持角色一致性。',
    tips: [
      '每个角色需要有明确的动机和目标',
      '性格特点要具体可感，避免标签化',
      '人物关系要有张力，推动剧情发展'
    ]
  },
  {
    id: 'storylines',
    title: '故事线管理',
    description: '设定剧情约束',
    helpText: '管理主线和支线故事，设置剧情约束确保内容逻辑一致。',
    tips: [
      '主线要贯穿全文，支线要服务主线',
      '设置伏笔和回收点',
      '标记关键转折点'
    ]
  },
  {
    id: 'chapters',
    title: '章节填充',
    description: 'AI辅助创作',
    helpText: 'AI会根据大纲、角色设定和故事线约束生成各章节内容。你可以编辑和调整生成的内容。',
    tips: [
      '生成后仔细检查角色行为是否一致',
      '注意场景转换的流畅性',
      '保持叙事视角统一'
    ]
  },
  {
    id: 'format',
    title: '格式规范',
    description: '排版与校对',
    helpText: '规范化章节格式，包括段落缩进、对话标点、错别字检查等。',
    tips: [
      '对话要用引号，注意中英文标点',
      '段落首行缩进两个字符',
      '避免重复用词和病句'
    ]
  },
  {
    id: 'humanize',
    title: '反AI洗练',
    description: '去除AI痕迹',
    helpText: '使用多种技术降低AI检测分数，使文本更加自然、人性化。',
    tips: [
      '增加个性化表达和口语化用词',
      '调整句式结构，避免模板化',
      '添加细节描写和情感表达'
    ]
  },
  {
    id: 'review',
    title: '终审发布',
    description: '最终检查',
    helpText: '全面检查小说的一致性，预览最终效果，导出成品。',
    tips: [
      '检查人物名称是否统一',
      '确认时间线逻辑正确',
      '核对伏笔是否全部回收'
    ]
  }
])

// 计算属性
const canProceed = computed(() => {
  switch (currentStep.value) {
    case 0: return outline.value.premise && outline.value.structure.length > 0
    case 1: return characters.value.length >= 2
    case 2: return storylines.value.length >= 1
    case 3: return chapters.value.filter(c => c.content).length > 0
    case 4: return true
    case 5: return true
    case 6: return true
    default: return false
  }
})

const statistics = computed(() => ({
  totalWords: chapters.value.reduce((sum, c) => sum + (c.wordCount || 0), 0),
  completedChapters: chapters.value.filter(c => c.status === 'completed').length,
  totalChapters: chapters.value.length,
  characterCount: characters.value.length,
  avgAIScore: chapters.value.length 
    ? chapters.value.reduce((sum, c) => sum + (c.aiScore || 0), 0) / chapters.value.length 
    : 0
}))

// 方法
const goBack = () => router.push('/novel')

const getStepStatus = (index) => {
  if (index < currentStep.value) return 'success'
  if (index === currentStep.value) return 'primary'
  return 'info'
}

const goToStep = (index) => {
  if (index <= currentStep.value + 1) {
    currentStep.value = index
  }
}

const prevStep = () => {
  if (currentStep.value > 0) currentStep.value--
}

const nextStep = () => {
  if (currentStep.value < steps.value.length - 1) {
    currentStep.value++
  } else {
    exportNovel()
  }
}

const saveProgress = async () => {
  ElMessage.success('进度已保存')
}

const exportNovel = () => {
  ElMessage.info('导出功能开发中')
}

// 各步骤的操作方法
const updateOutline = (data) => { outline.value = { ...outline.value, ...data } }
const generateOutline = async () => { /* AI生成大纲 */ }
const updateCharacters = (data) => { characters.value = data }
const generateCharacters = async () => { /* AI生成角色 */ }
const updateStorylines = (data) => { storylines.value = data }
const updateChapter = (index, data) => { chapters.value[index] = { ...chapters.value[index], ...data } }
const generateChapter = async (index) => { /* AI生成章节 */ }
const formatChapter = async (index) => { /* 格式化章节 */ }
const proofreadChapter = async (index) => { /* 校对章节 */ }
const humanizeChapter = async (index) => { /* 洗练章节 */ }
const checkAIScore = async (index) => { /* 检测AI分数 */ }

// 初始化
onMounted(async () => {
  loading.value = true
  try {
    // 加载项目数据
    // await loadProject()
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.novel-workflow {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: #f5f7fa;
}

.workflow-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 24px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.project-info h2 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}

.header-center {
  display: flex;
  align-items: center;
  gap: 12px;
}

.progress-text {
  font-size: 14px;
  color: #606266;
}

.header-right {
  display: flex;
  gap: 8px;
}

/* 步骤条 */
.workflow-steps {
  display: flex;
  padding: 16px 24px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  overflow-x: auto;
}

.step-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  flex-shrink: 0;
}

.step-item:hover {
  background: #f5f7fa;
}

.step-item.active {
  background: #ecf5ff;
}

.step-item.completed .step-icon {
  background: #67c23a;
  color: #fff;
}

.step-item.disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.step-icon {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #e4e7ed;
  color: #606266;
  font-weight: 600;
}

.step-item.active .step-icon {
  background: #409eff;
  color: #fff;
}

.step-info {
  display: flex;
  flex-direction: column;
}

.step-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.step-desc {
  font-size: 12px;
  color: #909399;
}

/* 主内容 */
.workflow-content {
  flex: 1;
  overflow: auto;
  padding: 24px;
}

.step-panel {
  height: 100%;
}

/* 底部导航 */
.workflow-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 24px;
  background: #fff;
  border-top: 1px solid #e4e7ed;
}

.step-actions {
  display: flex;
  gap: 8px;
}

/* 帮助内容 */
.help-content h4 {
  margin: 0 0 12px 0;
  color: #303133;
}

.help-content h5 {
  margin: 12px 0 8px 0;
  color: #606266;
}

.help-content ul {
  padding-left: 20px;
  margin: 0;
}

.help-content li {
  margin: 4px 0;
  color: #606266;
}
</style>
