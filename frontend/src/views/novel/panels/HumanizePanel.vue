<template>
  <div class="humanize-panel">
    <div class="panel-layout">
      <!-- 左侧：章节列表 -->
      <div class="panel-left">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>📚 章节列表</span>
              <el-button size="small" @click="batchHumanize" :loading="batchProcessing">
                <el-icon><MagicStick /></el-icon> 批量洗练
              </el-button>
            </div>
          </template>

          <el-scrollbar height="600px">
            <div class="chapter-list">
              <div 
                v-for="(chapter, index) in localChapters" 
                :key="index"
                class="chapter-item"
                :class="{ selected: selectedIndex === index }"
                @click="selectChapter(index)"
              >
                <div class="chapter-info">
                  <span class="chapter-title">{{ chapter.title }}</span>
                  <span class="chapter-words">{{ chapter.wordCount || 0 }}字</span>
                </div>
                <div class="chapter-score">
                  <el-tag 
                    :type="getScoreType(chapter.aiScore)" 
                    size="small"
                  >
                    AI: {{ chapter.aiScore || '--' }}%
                  </el-tag>
                </div>
              </div>
            </div>
          </el-scrollbar>
        </el-card>
      </div>

      <!-- 中间：内容编辑 -->
      <div class="panel-center">
        <el-card v-if="selectedChapter">
          <template #header>
            <div class="card-header">
              <span>{{ selectedChapter.title }}</span>
              <div class="header-actions">
                <el-button size="small" @click="checkAIScore" :loading="checking">
                  <el-icon><Search /></el-icon> 检测AI
                </el-button>
                <el-button size="small" type="primary" @click="humanizeContent" :loading="humanizing">
                  <el-icon><MagicStick /></el-icon> 洗练
                </el-button>
              </div>
            </div>
          </template>

          <div class="content-editor">
            <el-input
              v-model="selectedChapter.content"
              type="textarea"
              :autosize="{ minRows: 20, maxRows: 30 }"
              placeholder="章节内容..."
              @input="markDirty"
            />
          </div>

          <div class="editor-footer">
            <div class="word-count">
              字数: {{ selectedChapter.content?.length || 0 }}
            </div>
            <el-button 
              :disabled="!isDirty" 
              @click="saveContent"
            >
              保存修改
            </el-button>
          </div>
        </el-card>
      </div>

      <!-- 右侧：洗练工具 -->
      <div class="panel-right">
        <el-card>
          <template #header>
            <span>🔧 洗练工具箱</span>
          </template>

          <!-- AI检测结果 -->
          <div class="score-section" v-if="aiDetectionResult">
            <h4>AI检测结果</h4>
            <div class="score-display">
              <el-progress 
                type="dashboard" 
                :percentage="aiDetectionResult.score"
                :color="getProgressColor"
                :width="120"
              >
                <template #default>
                  <span class="score-value">{{ aiDetectionResult.score }}%</span>
                  <span class="score-label">AI概率</span>
                </template>
              </el-progress>
            </div>
            <div class="score-details">
              <div class="detail-item">
                <span>重复模式</span>
                <el-rate v-model="aiDetectionResult.repetition" disabled />
              </div>
              <div class="detail-item">
                <span>句式单一</span>
                <el-rate v-model="aiDetectionResult.monotony" disabled />
              </div>
              <div class="detail-item">
                <span>词汇生硬</span>
                <el-rate v-model="aiDetectionResult.rigidity" disabled />
              </div>
            </div>
          </div>

          <el-divider />

          <!-- 洗练选项 -->
          <div class="humanize-options">
            <h4>洗练策略</h4>
            <el-checkbox-group v-model="humanizeOptions">
              <el-checkbox label="variation">句式变化</el-checkbox>
              <el-checkbox label="colloquial">口语化处理</el-checkbox>
              <el-checkbox label="emotion">情感增强</el-checkbox>
              <el-checkbox label="detail">细节补充</el-checkbox>
              <el-checkbox label="metaphor">比喻修辞</el-checkbox>
              <el-checkbox label="rhythm">节奏调整</el-checkbox>
            </el-checkbox-group>
          </div>

          <el-divider />

          <!-- 快捷操作 -->
          <div class="quick-actions">
            <h4>快捷操作</h4>
            <div class="action-buttons">
              <el-button size="small" @click="applyQuickFix('shorten')">
                精简长句
              </el-button>
              <el-button size="small" @click="applyQuickFix('expand')">
                扩展描写
              </el-button>
              <el-button size="small" @click="applyQuickFix('dialogue')">
                优化对话
              </el-button>
              <el-button size="small" @click="applyQuickFix('transition')">
                改善转折
              </el-button>
              <el-button size="small" @click="applyQuickFix('opening')">
                重写开头
              </el-button>
              <el-button size="small" @click="applyQuickFix('ending')">
                重写结尾
              </el-button>
            </div>
          </div>

          <el-divider />

          <!-- 替换建议 -->
          <div class="suggestions" v-if="suggestions.length > 0">
            <h4>替换建议</h4>
            <div class="suggestion-list">
              <div 
                v-for="(sug, index) in suggestions" 
                :key="index"
                class="suggestion-item"
              >
                <div class="sug-original">
                  <span class="label">原文:</span>
                  <span class="text">{{ sug.original }}</span>
                </div>
                <div class="sug-replacement">
                  <span class="label">建议:</span>
                  <span class="text">{{ sug.replacement }}</span>
                </div>
                <div class="sug-actions">
                  <el-button size="small" type="primary" @click="applySuggestion(sug)">
                    应用
                  </el-button>
                  <el-button size="small" @click="ignoreSuggestion(index)">
                    忽略
                  </el-button>
                </div>
              </div>
            </div>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { MagicStick, Search } from '@element-plus/icons-vue'

const props = defineProps({
  chapters: Array
})

const emit = defineEmits(['humanize', 'check'])

const localChapters = ref([...props.chapters])
const selectedIndex = ref(-1)
const selectedChapter = ref(null)
const isDirty = ref(false)
const checking = ref(false)
const humanizing = ref(false)
const batchProcessing = ref(false)

const humanizeOptions = ref(['variation', 'colloquial', 'emotion'])
const aiDetectionResult = ref(null)
const suggestions = ref([])

const selectChapter = (index) => {
  selectedIndex.value = index
  selectedChapter.value = localChapters.value[index]
  aiDetectionResult.value = null
  suggestions.value = []
}

const markDirty = () => {
  isDirty.value = true
}

const saveContent = () => {
  if (selectedChapter.value) {
    selectedChapter.value.wordCount = selectedChapter.value.content?.length || 0
    isDirty.value = false
    ElMessage.success('保存成功')
  }
}

const getScoreType = (score) => {
  if (!score) return 'info'
  if (score < 30) return 'success'
  if (score < 60) return 'warning'
  return 'danger'
}

const getProgressColor = (percentage) => {
  if (percentage < 30) return '#67c23a'
  if (percentage < 60) return '#e6a23c'
  return '#f56c6c'
}

const checkAIScore = async () => {
  if (!selectedChapter.value?.content) {
    ElMessage.warning('章节内容为空')
    return
  }
  
  checking.value = true
  try {
    emit('check', selectedIndex.value)
    // 模拟AI检测
    await new Promise(r => setTimeout(r, 2000))
    aiDetectionResult.value = {
      score: Math.floor(Math.random() * 40) + 40, // 40-80
      repetition: Math.floor(Math.random() * 3) + 2,
      monotony: Math.floor(Math.random() * 3) + 2,
      rigidity: Math.floor(Math.random() * 3) + 2
    }
    
    // 生成替换建议
    suggestions.value = [
      { original: '他感到非常高兴', replacement: '一股喜悦涌上心头，嘴角不自觉地上扬' },
      { original: '她说道', replacement: '她轻声开口' },
      { original: '然后', replacement: '随即' }
    ]
  } finally {
    checking.value = false
  }
}

const humanizeContent = async () => {
  if (!selectedChapter.value?.content) {
    ElMessage.warning('章节内容为空')
    return
  }
  
  humanizing.value = true
  try {
    emit('humanize', selectedIndex.value)
    // 模拟洗练处理
    await new Promise(r => setTimeout(r, 3000))
    
    // 更新AI分数
    if (selectedChapter.value.aiScore) {
      selectedChapter.value.aiScore = Math.max(10, selectedChapter.value.aiScore - 20)
    }
    
    ElMessage.success('洗练完成，AI痕迹已降低')
  } finally {
    humanizing.value = false
  }
}

const batchHumanize = async () => {
  batchProcessing.value = true
  try {
    for (let i = 0; i < localChapters.value.length; i++) {
      if (localChapters.value[i].content) {
        await new Promise(r => setTimeout(r, 500))
        localChapters.value[i].aiScore = Math.max(10, (localChapters.value[i].aiScore || 50) - 15)
      }
    }
    ElMessage.success('批量洗练完成')
  } finally {
    batchProcessing.value = false
  }
}

const applyQuickFix = (type) => {
  ElMessage.info(`正在应用: ${type}`)
}

const applySuggestion = (sug) => {
  if (selectedChapter.value?.content) {
    selectedChapter.value.content = selectedChapter.value.content.replace(sug.original, sug.replacement)
    ElMessage.success('已应用替换')
  }
}

const ignoreSuggestion = (index) => {
  suggestions.value.splice(index, 1)
}
</script>

<style scoped>
.humanize-panel {
  height: 100%;
}

.panel-layout {
  display: grid;
  grid-template-columns: 280px 1fr 350px;
  gap: 16px;
  height: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.chapter-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.chapter-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.chapter-item:hover {
  background: #ecf5ff;
}

.chapter-item.selected {
  background: #ecf5ff;
  border: 1px solid #409eff;
}

.chapter-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.chapter-title {
  font-weight: 500;
}

.chapter-words {
  font-size: 12px;
  color: #909399;
}

.content-editor {
  margin-bottom: 16px;
}

.content-editor :deep(.el-textarea__inner) {
  font-size: 15px;
  line-height: 1.8;
}

.editor-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.word-count {
  font-size: 13px;
  color: #909399;
}

.score-section {
  text-align: center;
}

.score-section h4 {
  margin: 0 0 16px 0;
  text-align: left;
}

.score-display {
  display: flex;
  justify-content: center;
  margin-bottom: 16px;
}

.score-value {
  font-size: 24px;
  font-weight: 600;
  display: block;
}

.score-label {
  font-size: 12px;
  color: #909399;
}

.score-details {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 13px;
}

.humanize-options h4,
.quick-actions h4,
.suggestions h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
}

.humanize-options :deep(.el-checkbox-group) {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.action-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.suggestion-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.suggestion-item {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.sug-original, .sug-replacement {
  margin-bottom: 8px;
}

.sug-original .label, .sug-replacement .label {
  font-size: 12px;
  color: #909399;
  margin-right: 8px;
}

.sug-original .text {
  text-decoration: line-through;
  color: #909399;
}

.sug-replacement .text {
  color: #67c23a;
}

.sug-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}
</style>
