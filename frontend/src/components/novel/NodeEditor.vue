<template>
  <div class="node-editor">
    <el-tabs v-model="activeTab">
      <el-tab-pane label="内容" name="content">
        <el-form label-width="80px">
          <el-form-item label="标题">
            <el-input v-model="nodeData.title" />
          </el-form-item>
          
          <el-form-item label="摘要">
            <el-input v-model="nodeData.content_summary" type="textarea" :rows="3" placeholder="章节/场景的简要描述" />
          </el-form-item>

          <el-form-item label="正文">
            <el-input 
              v-model="nodeData.generated_text" 
              type="textarea" 
              :rows="12" 
              placeholder="章节正文内容..."
            />
            <div class="word-count">{{ (nodeData.generated_text || '').length }} 字</div>
          </el-form-item>

          <el-form-item label="情感节拍">
            <el-select v-model="nodeData.emotional_beat" placeholder="选择情感节拍">
              <el-option label="平静/铺垫" value="neutral" />
              <el-option label="上升/期待" value="rising" />
              <el-option label="紧张/危机" value="tension" />
              <el-option label="高潮" value="climax" />
              <el-option label="下降/缓和" value="falling" />
              <el-option label="绝望/低谷" value="despair" />
              <el-option label="希望/转折" value="hope" />
              <el-option label="解决/收尾" value="resolution" />
            </el-select>
          </el-form-item>
        </el-form>
      </el-tab-pane>

      <el-tab-pane label="结构" name="structure">
        <el-form label-width="80px">
          <el-form-item label="地点">
            <el-input v-model="nodeData.location" placeholder="场景发生的地点" />
          </el-form-item>

          <el-form-item label="时间">
            <el-input v-model="nodeData.time_setting" placeholder="场景发生的时间" />
          </el-form-item>

          <el-form-item label="冲突">
            <el-input v-model="nodeData.conflict" type="textarea" :rows="2" placeholder="本节的主要冲突" />
          </el-form-item>

          <el-form-item label="目标">
            <el-input v-model="nodeData.goal" placeholder="角色在本节的目标" />
          </el-form-item>

          <el-form-item label="出场角色">
            <el-select v-model="nodeData.characters_involved" multiple placeholder="选择出场角色" style="width: 100%">
              <el-option v-for="char in availableCharacters" :key="char" :label="char" :value="char" />
            </el-select>
          </el-form-item>
        </el-form>
      </el-tab-pane>

      <el-tab-pane label="评审" name="critique">
        <div class="critique-section" v-if="node.data?.score">
          <div class="score-display">
            <div class="overall-score" :class="scoreClass">
              {{ node.data.score.toFixed(1) }}
            </div>
            <span class="score-label">综合评分</span>
          </div>

          <div class="score-details" v-if="node.data?.scores">
            <div class="score-item" v-for="(score, key) in node.data.scores" :key="key">
              <span class="score-name">{{ getScoreName(key) }}</span>
              <el-progress :percentage="score * 10" :stroke-width="8" />
            </div>
          </div>

          <div class="critique-comments" v-if="nodeData.critique_comments">
            <h4>评审意见</h4>
            <p>{{ nodeData.critique_comments }}</p>
          </div>
        </div>

        <el-empty v-else description="暂无评审结果">
          <el-button type="primary" @click="runCritique" :loading="critiquing">
            <el-icon><MagicStick /></el-icon> AI评审
          </el-button>
        </el-empty>

        <div class="critique-actions" v-if="node.data?.score">
          <el-button @click="runCritique" :loading="critiquing">
            <el-icon><Refresh /></el-icon> 重新评审
          </el-button>
          <el-button type="primary" @click="getSuggestions" :loading="loadingSuggestions">
            <el-icon><Document /></el-icon> 获取修改建议
          </el-button>
        </div>

        <div class="suggestions-section" v-if="suggestions">
          <h4>修改建议</h4>
          <div v-if="suggestions.priority?.length" class="suggestion-group">
            <h5 class="priority">优先修改</h5>
            <ul>
              <li v-for="(s, i) in suggestions.priority" :key="i">{{ s }}</li>
            </ul>
          </div>
          <div v-if="suggestions.recommended?.length" class="suggestion-group">
            <h5 class="recommended">建议修改</h5>
            <ul>
              <li v-for="(s, i) in suggestions.recommended" :key="i">{{ s }}</li>
            </ul>
          </div>
        </div>
      </el-tab-pane>
    </el-tabs>

    <div class="editor-footer">
      <el-button @click="$emit('close')">取消</el-button>
      <el-button type="primary" @click="saveNode" :loading="saving">保存</el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { MagicStick, Refresh, Document } from '@element-plus/icons-vue'
import { storyNodeService } from '@/services/novel'

const props = defineProps({
  node: { type: Object, required: true }
})

const emit = defineEmits(['update', 'critique', 'close'])

const activeTab = ref('content')
const saving = ref(false)
const critiquing = ref(false)
const loadingSuggestions = ref(false)
const suggestions = ref(null)

const nodeData = ref({
  title: '',
  content_summary: '',
  generated_text: '',
  emotional_beat: '',
  location: '',
  time_setting: '',
  conflict: '',
  goal: '',
  characters_involved: [],
  critique_comments: ''
})

const availableCharacters = ref(['主角', '配角A', '配角B'])

watch(() => props.node, (newNode) => {
  if (newNode?.data) {
    nodeData.value = {
      title: newNode.data.label || '',
      content_summary: newNode.data.summary || '',
      generated_text: newNode.data.generatedText || '',
      emotional_beat: newNode.data.emotionalBeat || '',
      location: newNode.data.location || '',
      time_setting: newNode.data.timeSetting || '',
      conflict: newNode.data.conflict || '',
      goal: newNode.data.goal || '',
      characters_involved: newNode.data.charactersInvolved || [],
      critique_comments: newNode.data.critiqueComments || ''
    }
  }
}, { immediate: true })

const scoreClass = computed(() => {
  const score = props.node?.data?.score || 0
  if (score >= 8) return 'excellent'
  if (score >= 7) return 'good'
  if (score >= 5) return 'fair'
  return 'poor'
})

const getScoreName = (key) => {
  const map = {
    logic: '逻辑性',
    pacing: '节奏感',
    conflict: '冲突强度',
    character: '人物塑造',
    readability: '可读性',
    satisfaction: '爽感'
  }
  return map[key] || key
}

const saveNode = async () => {
  saving.value = true
  try {
    emit('update', props.node.id, {
      title: nodeData.value.title,
      content_summary: nodeData.value.content_summary,
      generated_text: nodeData.value.generated_text,
      emotional_beat: nodeData.value.emotional_beat,
      location: nodeData.value.location,
      time_setting: nodeData.value.time_setting,
      conflict: nodeData.value.conflict,
      goal: nodeData.value.goal,
      characters_involved: nodeData.value.characters_involved
    })
    emit('close')
  } finally {
    saving.value = false
  }
}

const runCritique = async () => {
  critiquing.value = true
  try {
    emit('critique', props.node.id)
  } finally {
    critiquing.value = false
  }
}

const getSuggestions = async () => {
  loadingSuggestions.value = true
  try {
    const res = await storyNodeService.getSuggestions(props.node.id)
    suggestions.value = res.data?.suggestions || res.suggestions
  } catch (error) {
    ElMessage.error('获取建议失败')
  } finally {
    loadingSuggestions.value = false
  }
}
</script>

<style scoped>
.node-editor {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.node-editor :deep(.el-tabs) {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.node-editor :deep(.el-tabs__content) {
  flex: 1;
  overflow-y: auto;
}

.word-count {
  text-align: right;
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.critique-section {
  padding: 16px 0;
}

.score-display {
  text-align: center;
  margin-bottom: 24px;
}

.overall-score {
  font-size: 48px;
  font-weight: 700;
  margin-bottom: 4px;
}

.overall-score.excellent { color: #67c23a; }
.overall-score.good { color: #409eff; }
.overall-score.fair { color: #e6a23c; }
.overall-score.poor { color: #f56c6c; }

.score-label {
  color: #909399;
  font-size: 14px;
}

.score-details {
  margin-bottom: 24px;
}

.score-item {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.score-name {
  width: 80px;
  font-size: 13px;
  color: #606266;
}

.score-item :deep(.el-progress) {
  flex: 1;
}

.critique-comments {
  background: #f5f7fa;
  padding: 16px;
  border-radius: 8px;
  margin-bottom: 16px;
}

.critique-comments h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
}

.critique-comments p {
  margin: 0;
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
}

.critique-actions {
  display: flex;
  gap: 12px;
  margin-top: 16px;
}

.suggestions-section {
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

.suggestions-section h4 {
  margin: 0 0 16px 0;
}

.suggestion-group {
  margin-bottom: 16px;
}

.suggestion-group h5 {
  margin: 0 0 8px 0;
  font-size: 13px;
}

.suggestion-group h5.priority { color: #f56c6c; }
.suggestion-group h5.recommended { color: #e6a23c; }

.suggestion-group ul {
  margin: 0;
  padding-left: 20px;
}

.suggestion-group li {
  font-size: 13px;
  color: #606266;
  margin-bottom: 4px;
}

.editor-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}
</style>
