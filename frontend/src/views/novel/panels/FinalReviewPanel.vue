<template>
  <div class="final-review-panel">
    <div class="panel-layout">
      <!-- 左侧：统计总览 -->
      <div class="panel-left">
        <el-card>
          <template #header><span>📊 创作统计</span></template>
          <div class="stats-grid">
            <div class="stat-item">
              <span class="stat-value">{{ statistics.totalWords.toLocaleString() }}</span>
              <span class="stat-label">总字数</span>
            </div>
            <div class="stat-item">
              <span class="stat-value">{{ statistics.completedChapters }}/{{ statistics.totalChapters }}</span>
              <span class="stat-label">章节完成</span>
            </div>
            <div class="stat-item">
              <span class="stat-value">{{ statistics.characterCount }}</span>
              <span class="stat-label">角色数量</span>
            </div>
            <div class="stat-item">
              <span class="stat-value">{{ statistics.avgAIScore.toFixed(1) }}%</span>
              <span class="stat-label">平均AI分数</span>
            </div>
          </div>
        </el-card>

        <el-card>
          <template #header><span>✅ 一致性检查</span></template>
          <div class="consistency-checks">
            <div v-for="(check, index) in consistencyChecks" :key="index" class="check-item">
              <el-icon :color="check.passed ? '#67c23a' : '#f56c6c'">
                <Check v-if="check.passed" />
                <Close v-else />
              </el-icon>
              <span>{{ check.name }}</span>
              <el-button v-if="!check.passed" text size="small" @click="showCheckDetail(check)">
                查看
              </el-button>
            </div>
          </div>
          <el-button class="run-check-btn" @click="runAllChecks" :loading="checking">
            运行全部检查
          </el-button>
        </el-card>
      </div>

      <!-- 中间：章节预览 -->
      <div class="panel-center">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>📖 小说预览</span>
              <el-select v-model="previewChapter" size="small" style="width: 150px">
                <el-option label="全文预览" :value="-1" />
                <el-option 
                  v-for="(chapter, index) in chapters" 
                  :key="index" 
                  :label="chapter.title" 
                  :value="index" 
                />
              </el-select>
            </div>
          </template>
          
          <el-scrollbar height="550px">
            <div class="novel-preview">
              <template v-if="previewChapter === -1">
                <div v-for="(chapter, index) in chapters" :key="index" class="preview-chapter">
                  <h2>{{ chapter.title }}</h2>
                  <div class="chapter-content" v-html="formatContent(chapter.content)"></div>
                </div>
              </template>
              <template v-else>
                <h2>{{ chapters[previewChapter]?.title }}</h2>
                <div class="chapter-content" v-html="formatContent(chapters[previewChapter]?.content)"></div>
              </template>
            </div>
          </el-scrollbar>
        </el-card>
      </div>

      <!-- 右侧：导出选项 -->
      <div class="panel-right">
        <el-card>
          <template #header><span>📤 导出设置</span></template>
          <el-form label-position="top">
            <el-form-item label="导出格式">
              <el-radio-group v-model="exportOptions.format">
                <el-radio label="txt">纯文本 (.txt)</el-radio>
                <el-radio label="md">Markdown (.md)</el-radio>
                <el-radio label="docx">Word (.docx)</el-radio>
                <el-radio label="epub">电子书 (.epub)</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="包含内容">
              <el-checkbox v-model="exportOptions.includeTitle">书名</el-checkbox>
              <el-checkbox v-model="exportOptions.includeAuthor">作者</el-checkbox>
              <el-checkbox v-model="exportOptions.includeToc">目录</el-checkbox>
            </el-form-item>
            <el-form-item label="作者署名">
              <el-input v-model="exportOptions.author" placeholder="作者名" />
            </el-form-item>
          </el-form>
          <el-button type="primary" class="export-btn" @click="handleExport" :loading="exporting">
            <el-icon><Download /></el-icon> 导出小说
          </el-button>
        </el-card>

        <el-card>
          <template #header><span>🔄 发布渠道</span></template>
          <div class="publish-channels">
            <div class="channel-item">
              <el-icon :size="24"><VideoCamera /></el-icon>
              <span>导出到影视工作室</span>
              <el-switch v-model="publishOptions.movie" />
            </div>
            <div class="channel-item">
              <el-icon :size="24"><Headset /></el-icon>
              <span>生成有声书</span>
              <el-switch v-model="publishOptions.audio" />
            </div>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Check, Close, Download, VideoCamera, Headset } from '@element-plus/icons-vue'

const props = defineProps({
  project: Object,
  chapters: Array,
  statistics: Object
})

const emit = defineEmits(['export'])

const previewChapter = ref(-1)
const checking = ref(false)
const exporting = ref(false)

const consistencyChecks = ref([
  { name: '角色名称一致性', passed: true },
  { name: '时间线逻辑', passed: true },
  { name: '伏笔回收', passed: false, issues: ['第3章埋设的伏笔未回收'] },
  { name: '场景连贯性', passed: true },
  { name: '对话风格一致', passed: true }
])

const exportOptions = ref({
  format: 'txt',
  includeTitle: true,
  includeAuthor: true,
  includeToc: true,
  author: ''
})

const publishOptions = ref({
  movie: false,
  audio: false
})

const formatContent = (content) => {
  if (!content) return '<p style="color:#999">暂无内容</p>'
  return content.split('\n').filter(p => p.trim())
    .map(p => `<p style="text-indent: 2em; line-height: 2; margin-bottom: 0.8em;">${p}</p>`).join('')
}

const runAllChecks = async () => {
  checking.value = true
  try {
    await new Promise(r => setTimeout(r, 2000))
    ElMessage.success('检查完成')
  } finally {
    checking.value = false
  }
}

const showCheckDetail = (check) => {
  ElMessage.info(check.issues?.join('\n') || '无详细信息')
}

const handleExport = async () => {
  exporting.value = true
  try {
    await new Promise(r => setTimeout(r, 1500))
    emit('export', exportOptions.value)
    ElMessage.success('导出成功')
  } finally {
    exporting.value = false
  }
}
</script>

<style scoped>
.final-review-panel { height: 100%; }
.panel-layout { display: grid; grid-template-columns: 280px 1fr 280px; gap: 16px; height: 100%; }
.panel-left { display: flex; flex-direction: column; gap: 16px; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.stats-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.stat-item { text-align: center; padding: 16px; background: #f5f7fa; border-radius: 8px; }
.stat-value { display: block; font-size: 24px; font-weight: 600; color: #409eff; }
.stat-label { font-size: 12px; color: #909399; }
.consistency-checks { display: flex; flex-direction: column; gap: 12px; margin-bottom: 16px; }
.check-item { display: flex; align-items: center; gap: 8px; }
.run-check-btn { width: 100%; }
.novel-preview { padding: 20px; }
.preview-chapter { margin-bottom: 40px; }
.preview-chapter h2 { text-align: center; margin-bottom: 20px; }
.export-btn { width: 100%; margin-top: 16px; }
.publish-channels { display: flex; flex-direction: column; gap: 16px; }
.channel-item { display: flex; align-items: center; gap: 12px; padding: 12px; background: #f5f7fa; border-radius: 8px; }
.channel-item span { flex: 1; }
</style>
