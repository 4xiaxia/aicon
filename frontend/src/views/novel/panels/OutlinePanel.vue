<template>
  <div class="outline-panel">
    <div class="panel-layout">
      <!-- 左侧：基础信息 -->
      <div class="panel-left">
        <el-card class="info-card">
          <template #header>
            <div class="card-header">
              <span>📖 故事基础</span>
              <el-button type="primary" size="small" @click="generateWithAI" :loading="generating">
                <el-icon><MagicStick /></el-icon> AI扩展
              </el-button>
            </div>
          </template>
          
          <el-form label-position="top">
            <el-form-item label="一句话梗概">
              <el-input 
                v-model="localOutline.premise"
                type="textarea"
                :rows="3"
                placeholder="用一句话描述你的故事核心..."
                @input="emitUpdate"
              />
            </el-form-item>
            
            <el-row :gutter="16">
              <el-col :span="12">
                <el-form-item label="故事类型">
                  <el-select v-model="localOutline.genre" placeholder="选择类型" @change="emitUpdate">
                    <el-option label="奇幻" value="fantasy" />
                    <el-option label="科幻" value="sci-fi" />
                    <el-option label="言情" value="romance" />
                    <el-option label="悬疑" value="mystery" />
                    <el-option label="历史" value="historical" />
                    <el-option label="都市" value="urban" />
                    <el-option label="武侠" value="wuxia" />
                    <el-option label="仙侠" value="xianxia" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="核心主题">
                  <el-input v-model="localOutline.theme" placeholder="成长、救赎、爱情..." @input="emitUpdate" />
                </el-form-item>
              </el-col>
            </el-row>
            
            <el-row :gutter="16">
              <el-col :span="12">
                <el-form-item label="目标字数">
                  <el-input-number 
                    v-model="localOutline.targetWords" 
                    :min="10000" 
                    :max="500000" 
                    :step="10000"
                    @change="emitUpdate"
                  />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="章节数量">
                  <el-input-number 
                    v-model="localOutline.chapterCount" 
                    :min="5" 
                    :max="100"
                    @change="emitUpdate"
                  />
                </el-form-item>
              </el-col>
            </el-row>
          </el-form>
        </el-card>

        <!-- 扩展信息 -->
        <el-card class="info-card" v-if="localOutline.expanded">
          <template #header>
            <span>✨ AI扩展结果</span>
          </template>
          <div class="expanded-info">
            <div class="info-item">
              <label>故事简介</label>
              <p>{{ localOutline.expanded.logline }}</p>
            </div>
            <div class="info-item">
              <label>独特卖点</label>
              <p>{{ localOutline.expanded.uniqueSellingPoint }}</p>
            </div>
            <div class="info-item">
              <label>目标读者</label>
              <p>{{ localOutline.expanded.targetAudience }}</p>
            </div>
            <div class="info-item">
              <label>基调</label>
              <el-tag>{{ localOutline.expanded.tone }}</el-tag>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 右侧：章节大纲 -->
      <div class="panel-right">
        <el-card class="structure-card">
          <template #header>
            <div class="card-header">
              <span>📑 章节大纲 ({{ localOutline.structure.length }}章)</span>
              <el-button size="small" @click="generateStructure" :loading="generatingStructure">
                <el-icon><Refresh /></el-icon> 重新生成
              </el-button>
            </div>
          </template>
          
          <div v-if="localOutline.structure.length === 0" class="empty-structure">
            <el-empty description="暂无章节大纲">
              <el-button type="primary" @click="generateStructure" :loading="generatingStructure">
                <el-icon><MagicStick /></el-icon> AI生成大纲
              </el-button>
            </el-empty>
          </div>
          
          <el-scrollbar v-else height="500px">
            <div class="chapter-list">
              <div 
                v-for="(chapter, index) in localOutline.structure" 
                :key="index"
                class="chapter-item"
                :class="{ editing: editingIndex === index }"
              >
                <div class="chapter-header">
                  <span class="chapter-number">第{{ index + 1 }}章</span>
                  <div class="chapter-actions">
                    <el-button text size="small" @click="editChapter(index)">
                      <el-icon><Edit /></el-icon>
                    </el-button>
                    <el-button text size="small" @click="deleteChapter(index)">
                      <el-icon><Delete /></el-icon>
                    </el-button>
                  </div>
                </div>
                
                <template v-if="editingIndex === index">
                  <el-input v-model="chapter.title" placeholder="章节标题" class="edit-input" />
                  <el-input 
                    v-model="chapter.summary" 
                    type="textarea" 
                    :rows="2" 
                    placeholder="章节简介"
                    class="edit-input"
                  />
                  <div class="edit-actions">
                    <el-button size="small" @click="editingIndex = -1">完成</el-button>
                  </div>
                </template>
                <template v-else>
                  <h4 class="chapter-title">{{ chapter.title }}</h4>
                  <p class="chapter-summary">{{ chapter.summary }}</p>
                  <div class="chapter-meta">
                    <el-tag v-if="chapter.keyEvent" size="small" type="warning">
                      {{ chapter.keyEvent }}
                    </el-tag>
                  </div>
                </template>
              </div>
            </div>
          </el-scrollbar>
          
          <div class="add-chapter">
            <el-button text @click="addChapter">
              <el-icon><Plus /></el-icon> 添加章节
            </el-button>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { MagicStick, Refresh, Edit, Delete, Plus } from '@element-plus/icons-vue'

const props = defineProps({
  project: Object,
  outline: Object
})

const emit = defineEmits(['update', 'generate'])

const localOutline = ref({ ...props.outline })
const generating = ref(false)
const generatingStructure = ref(false)
const editingIndex = ref(-1)

watch(() => props.outline, (val) => {
  localOutline.value = { ...val }
}, { deep: true })

const emitUpdate = () => {
  emit('update', localOutline.value)
}

const generateWithAI = async () => {
  if (!localOutline.value.premise) {
    ElMessage.warning('请先输入故事梗概')
    return
  }
  generating.value = true
  try {
    emit('generate', 'expand')
    // 模拟AI扩展
    await new Promise(r => setTimeout(r, 2000))
    localOutline.value.expanded = {
      logline: '基于您的梗概扩展的3-5句故事简介...',
      uniqueSellingPoint: '独特的故事角度...',
      targetAudience: '18-35岁读者',
      tone: '轻松幽默'
    }
    emitUpdate()
  } finally {
    generating.value = false
  }
}

const generateStructure = async () => {
  generatingStructure.value = true
  try {
    emit('generate', 'structure')
    // 模拟生成章节结构
    await new Promise(r => setTimeout(r, 2000))
    const count = localOutline.value.chapterCount || 20
    localOutline.value.structure = Array.from({ length: count }, (_, i) => ({
      title: `第${i + 1}章`,
      summary: `章节${i + 1}的内容简介...`,
      keyEvent: i === 0 ? '开篇' : i === count - 1 ? '结局' : ''
    }))
    emitUpdate()
  } finally {
    generatingStructure.value = false
  }
}

const editChapter = (index) => {
  editingIndex.value = index
}

const deleteChapter = (index) => {
  localOutline.value.structure.splice(index, 1)
  emitUpdate()
}

const addChapter = () => {
  localOutline.value.structure.push({
    title: `第${localOutline.value.structure.length + 1}章`,
    summary: '',
    keyEvent: ''
  })
  editingIndex.value = localOutline.value.structure.length - 1
  emitUpdate()
}
</script>

<style scoped>
.outline-panel {
  height: 100%;
}

.panel-layout {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
  height: 100%;
}

.panel-left, .panel-right {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.info-card, .structure-card {
  flex-shrink: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.expanded-info {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.info-item label {
  display: block;
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.info-item p {
  margin: 0;
  color: #303133;
}

.empty-structure {
  padding: 40px 0;
}

.chapter-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.chapter-item {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
  transition: all 0.2s;
}

.chapter-item:hover {
  background: #ecf5ff;
}

.chapter-item.editing {
  background: #fff;
  border: 1px solid #409eff;
}

.chapter-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.chapter-number {
  font-size: 12px;
  color: #909399;
}

.chapter-title {
  margin: 0 0 4px 0;
  font-size: 14px;
  font-weight: 500;
}

.chapter-summary {
  margin: 0;
  font-size: 13px;
  color: #606266;
  line-height: 1.5;
}

.chapter-meta {
  margin-top: 8px;
}

.edit-input {
  margin-bottom: 8px;
}

.edit-actions {
  text-align: right;
}

.add-chapter {
  padding: 12px;
  text-align: center;
  border-top: 1px dashed #e4e7ed;
  margin-top: 12px;
}
</style>
