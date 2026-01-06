<template>
  <div class="format-panel">
    <div class="panel-layout">
      <!-- 左侧：章节选择 -->
      <div class="panel-left">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>📚 章节</span>
              <el-button size="small" @click="formatAll" :loading="formattingAll">
                全部格式化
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
                <span>{{ chapter.title }}</span>
                <el-icon v-if="chapter.formatted" color="#67c23a"><Check /></el-icon>
              </div>
            </div>
          </el-scrollbar>
        </el-card>
      </div>

      <!-- 中间：预览 -->
      <div class="panel-center">
        <el-card v-if="selectedChapter">
          <template #header>
            <div class="card-header">
              <span>预览: {{ selectedChapter.title }}</span>
              <div class="header-actions">
                <el-button size="small" @click="formatChapter" :loading="formatting">
                  <el-icon><MagicStick /></el-icon> 格式化
                </el-button>
                <el-button size="small" @click="proofread" :loading="proofreading">
                  <el-icon><Search /></el-icon> 校对
                </el-button>
              </div>
            </div>
          </template>
          
          <div class="preview-content" v-html="formattedPreview"></div>
        </el-card>
      </div>

      <!-- 右侧：工具 -->
      <div class="panel-right">
        <el-card>
          <template #header><span>🔧 格式化选项</span></template>
          <el-form label-position="top">
            <el-form-item label="段落缩进">
              <el-radio-group v-model="formatOptions.indent">
                <el-radio label="none">无缩进</el-radio>
                <el-radio label="2em">两字符</el-radio>
                <el-radio label="4em">四字符</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="对话格式">
              <el-checkbox v-model="formatOptions.dialogueQuotes">规范引号</el-checkbox>
              <el-checkbox v-model="formatOptions.dialogueNewline">对话换行</el-checkbox>
            </el-form-item>
            <el-form-item label="标点规范">
              <el-checkbox v-model="formatOptions.punctuation">中英标点转换</el-checkbox>
              <el-checkbox v-model="formatOptions.ellipsis">省略号规范</el-checkbox>
            </el-form-item>
          </el-form>
        </el-card>

        <el-card>
          <template #header><span>📝 校对结果</span></template>
          <div class="proofread-results" v-if="proofreadResults.length > 0">
            <div v-for="(result, index) in proofreadResults" :key="index" class="result-item">
              <el-tag :type="result.type === 'typo' ? 'danger' : 'warning'" size="small">
                {{ result.type === 'typo' ? '错别字' : '语病' }}
              </el-tag>
              <span class="original">{{ result.original }}</span>
              <el-icon><Right /></el-icon>
              <span class="suggestion">{{ result.suggestion }}</span>
              <el-button text size="small" type="primary" @click="applyFix(result)">修复</el-button>
            </div>
          </div>
          <el-empty v-else description="暂无问题" :image-size="40" />
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Check, MagicStick, Search, Right } from '@element-plus/icons-vue'

const props = defineProps({ chapters: Array })
const emit = defineEmits(['format', 'proofread'])

const localChapters = ref([...props.chapters])
const selectedIndex = ref(0)
const selectedChapter = ref(localChapters.value[0] || null)
const formatting = ref(false)
const formattingAll = ref(false)
const proofreading = ref(false)

const formatOptions = ref({
  indent: '2em',
  dialogueQuotes: true,
  dialogueNewline: true,
  punctuation: true,
  ellipsis: true
})

const proofreadResults = ref([])

const formattedPreview = computed(() => {
  if (!selectedChapter.value?.content) return '<p style="color:#999">暂无内容</p>'
  return selectedChapter.value.content
    .split('\n')
    .filter(p => p.trim())
    .map(p => `<p style="text-indent: ${formatOptions.value.indent}; line-height: 2; margin-bottom: 1em;">${p}</p>`)
    .join('')
})

const selectChapter = (index) => {
  selectedIndex.value = index
  selectedChapter.value = localChapters.value[index]
  proofreadResults.value = []
}

const formatChapter = async () => {
  formatting.value = true
  try {
    await new Promise(r => setTimeout(r, 1000))
    selectedChapter.value.formatted = true
    ElMessage.success('格式化完成')
  } finally {
    formatting.value = false
  }
}

const formatAll = async () => {
  formattingAll.value = true
  try {
    for (const chapter of localChapters.value) {
      await new Promise(r => setTimeout(r, 200))
      chapter.formatted = true
    }
    ElMessage.success('全部格式化完成')
  } finally {
    formattingAll.value = false
  }
}

const proofread = async () => {
  proofreading.value = true
  try {
    await new Promise(r => setTimeout(r, 2000))
    proofreadResults.value = [
      { type: 'typo', original: '的地得', suggestion: '的', position: 100 },
      { type: 'grammar', original: '他走进了进去', suggestion: '他走了进去', position: 200 }
    ]
  } finally {
    proofreading.value = false
  }
}

const applyFix = (result) => {
  if (selectedChapter.value?.content) {
    selectedChapter.value.content = selectedChapter.value.content.replace(result.original, result.suggestion)
    proofreadResults.value = proofreadResults.value.filter(r => r !== result)
    ElMessage.success('已修复')
  }
}
</script>

<style scoped>
.format-panel { height: 100%; }
.panel-layout { display: grid; grid-template-columns: 220px 1fr 300px; gap: 16px; height: 100%; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.chapter-list { display: flex; flex-direction: column; gap: 8px; }
.chapter-item { display: flex; justify-content: space-between; align-items: center; padding: 12px; background: #f5f7fa; border-radius: 8px; cursor: pointer; }
.chapter-item:hover { background: #ecf5ff; }
.chapter-item.selected { background: #ecf5ff; border: 1px solid #409eff; }
.preview-content { padding: 20px; background: #fafafa; border-radius: 8px; max-height: 600px; overflow-y: auto; }
.proofread-results { display: flex; flex-direction: column; gap: 12px; }
.result-item { display: flex; align-items: center; gap: 8px; padding: 8px; background: #f5f7fa; border-radius: 4px; flex-wrap: wrap; }
.original { text-decoration: line-through; color: #f56c6c; }
.suggestion { color: #67c23a; }
</style>
