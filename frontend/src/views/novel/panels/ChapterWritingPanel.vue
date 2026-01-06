<template>
  <div class="chapter-writing-panel">
    <div class="panel-layout">
      <!-- 左侧：章节列表 -->
      <div class="panel-left">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>📚 章节进度</span>
              <el-progress 
                :percentage="completionRate" 
                :stroke-width="6" 
                style="width: 80px"
              />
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
                <div class="chapter-status">
                  <el-icon v-if="chapter.status === 'completed'" color="#67c23a"><Check /></el-icon>
                  <el-icon v-else-if="chapter.status === 'writing'" color="#e6a23c"><Edit /></el-icon>
                  <el-icon v-else color="#c0c4cc"><Document /></el-icon>
                </div>
                <div class="chapter-info">
                  <span class="chapter-title">{{ chapter.title }}</span>
                  <span class="chapter-words">{{ chapter.wordCount || 0 }} / 2500字</span>
                </div>
              </div>
            </div>
          </el-scrollbar>
        </el-card>
      </div>

      <!-- 中间：写作区 -->
      <div class="panel-center">
        <el-card v-if="selectedChapter">
          <template #header>
            <div class="card-header">
              <div class="title-edit">
                <el-input v-model="selectedChapter.title" style="width: 200px" />
              </div>
              <div class="header-actions">
                <el-button size="small" @click="generateChapter" :loading="generating">
                  <el-icon><MagicStick /></el-icon> AI生成
                </el-button>
                <el-button size="small" @click="continueWriting" :loading="continuing">
                  <el-icon><Right /></el-icon> 续写
                </el-button>
              </div>
            </div>
          </template>

          <!-- 章节大纲提示 -->
          <div class="chapter-outline" v-if="selectedChapter.summary">
            <el-alert type="info" :closable="false">
              <strong>本章要点：</strong>{{ selectedChapter.summary }}
            </el-alert>
          </div>

          <!-- 写作区域 -->
          <div class="writing-area">
            <el-input
              v-model="selectedChapter.content"
              type="textarea"
              :autosize="{ minRows: 25, maxRows: 35 }"
              placeholder="开始创作..."
              @input="onContentChange"
            />
          </div>

          <div class="writing-footer">
            <div class="stats">
              <span>字数: {{ selectedChapter.content?.length || 0 }}</span>
              <span v-if="lastSaved">上次保存: {{ lastSaved }}</span>
            </div>
            <el-button type="primary" @click="saveChapter" :loading="saving">
              保存章节
            </el-button>
          </div>
        </el-card>
      </div>

      <!-- 右侧：辅助工具 -->
      <div class="panel-right">
        <!-- 角色提示 -->
        <el-card>
          <template #header>
            <span>👥 本章角色</span>
          </template>
          <div class="character-hints">
            <div v-for="char in chapterCharacters" :key="char.id" class="char-hint">
              <div class="char-name">{{ char.name }}</div>
              <div class="char-traits">{{ char.traits?.join('、') }}</div>
            </div>
            <el-empty v-if="chapterCharacters.length === 0" description="暂无角色" :image-size="40" />
          </div>
        </el-card>

        <!-- 约束检查 -->
        <el-card>
          <template #header>
            <span>⚠️ 约束检查</span>
          </template>
          <div class="constraint-checks">
            <div v-for="(check, index) in constraintChecks" :key="index" class="check-item">
              <el-icon :color="check.passed ? '#67c23a' : '#f56c6c'">
                <Check v-if="check.passed" />
                <Close v-else />
              </el-icon>
              <span>{{ check.description }}</span>
            </div>
          </div>
        </el-card>

        <!-- 写作建议 -->
        <el-card>
          <template #header>
            <div class="card-header">
              <span>💡 写作建议</span>
              <el-button text size="small" @click="refreshSuggestions">
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </template>
          <div class="writing-suggestions">
            <div v-for="(sug, index) in suggestions" :key="index" class="suggestion-item">
              {{ sug }}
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
import { Check, Edit, Document, MagicStick, Right, Close, Refresh } from '@element-plus/icons-vue'

const props = defineProps({
  chapters: Array,
  characters: Array,
  constraints: Array
})

const emit = defineEmits(['update', 'generate'])

const localChapters = ref([...props.chapters])
const selectedIndex = ref(0)
const selectedChapter = ref(localChapters.value[0] || null)
const generating = ref(false)
const continuing = ref(false)
const saving = ref(false)
const lastSaved = ref('')

const completionRate = computed(() => {
  const completed = localChapters.value.filter(c => c.status === 'completed').length
  return Math.round((completed / localChapters.value.length) * 100) || 0
})

const chapterCharacters = computed(() => {
  return props.characters?.slice(0, 3) || []
})

const constraintChecks = ref([
  { description: '角色名称一致', passed: true },
  { description: '时间线正确', passed: true },
  { description: '伏笔连贯', passed: false }
])

const suggestions = ref([
  '建议增加更多对话',
  '可以添加环境描写',
  '注意节奏变化'
])

const selectChapter = (index) => {
  selectedIndex.value = index
  selectedChapter.value = localChapters.value[index]
}

const onContentChange = () => {
  if (selectedChapter.value) {
    selectedChapter.value.wordCount = selectedChapter.value.content?.length || 0
    selectedChapter.value.status = 'writing'
  }
}

const generateChapter = async () => {
  generating.value = true
  try {
    emit('generate', selectedIndex.value)
    await new Promise(r => setTimeout(r, 3000))
    ElMessage.success('章节生成完成')
  } finally {
    generating.value = false
  }
}

const continueWriting = async () => {
  continuing.value = true
  try {
    await new Promise(r => setTimeout(r, 2000))
    ElMessage.success('续写完成')
  } finally {
    continuing.value = false
  }
}

const saveChapter = async () => {
  saving.value = true
  try {
    await new Promise(r => setTimeout(r, 500))
    lastSaved.value = new Date().toLocaleTimeString()
    ElMessage.success('保存成功')
  } finally {
    saving.value = false
  }
}

const refreshSuggestions = () => {
  ElMessage.info('刷新建议中...')
}
</script>

<style scoped>
.chapter-writing-panel { height: 100%; }
.panel-layout { display: grid; grid-template-columns: 250px 1fr 280px; gap: 16px; height: 100%; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.header-actions { display: flex; gap: 8px; }
.chapter-list { display: flex; flex-direction: column; gap: 8px; }
.chapter-item { display: flex; align-items: center; gap: 12px; padding: 12px; background: #f5f7fa; border-radius: 8px; cursor: pointer; }
.chapter-item:hover { background: #ecf5ff; }
.chapter-item.selected { background: #ecf5ff; border: 1px solid #409eff; }
.chapter-info { display: flex; flex-direction: column; gap: 4px; }
.chapter-title { font-weight: 500; font-size: 14px; }
.chapter-words { font-size: 12px; color: #909399; }
.chapter-outline { margin-bottom: 16px; }
.writing-area :deep(.el-textarea__inner) { font-size: 15px; line-height: 1.8; }
.writing-footer { display: flex; justify-content: space-between; align-items: center; margin-top: 16px; }
.stats { font-size: 13px; color: #909399; display: flex; gap: 16px; }
.character-hints { display: flex; flex-direction: column; gap: 12px; }
.char-hint { padding: 8px; background: #f5f7fa; border-radius: 4px; }
.char-name { font-weight: 500; margin-bottom: 4px; }
.char-traits { font-size: 12px; color: #909399; }
.constraint-checks { display: flex; flex-direction: column; gap: 8px; }
.check-item { display: flex; align-items: center; gap: 8px; font-size: 13px; }
.writing-suggestions { display: flex; flex-direction: column; gap: 8px; }
.suggestion-item { padding: 8px; background: #fdf6ec; border-radius: 4px; font-size: 13px; color: #e6a23c; }
</style>
