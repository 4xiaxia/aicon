<template>
  <div class="style-panel">
    <!-- 风格选择区 -->
    <div class="style-selector">
      <div class="section-header">
        <el-icon><MagicStick /></el-icon>
        <span>写作风格</span>
      </div>
      
      <el-select v-model="selectedStyleId" placeholder="选择写作风格" @change="onStyleChange" style="width: 100%">
        <el-option-group label="系统预设">
          <el-option 
            v-for="style in presetStyles" 
            :key="style.name" 
            :label="style.name" 
            :value="style.name"
          >
            <div class="style-option">
              <span>{{ style.name }}</span>
              <el-tag size="small" type="info">{{ style.category }}</el-tag>
            </div>
          </el-option>
        </el-option-group>
        <el-option-group label="自定义风格" v-if="customStyles.length > 0">
          <el-option 
            v-for="style in customStyles" 
            :key="style.id" 
            :label="style.name" 
            :value="style.id"
          />
        </el-option-group>
      </el-select>
      
      <el-button type="primary" text @click="showCreateDialog = true" class="create-btn">
        <el-icon><Plus /></el-icon> 创建自定义风格
      </el-button>
    </div>

    <!-- 当前风格预览 -->
    <div class="style-preview" v-if="currentStyle">
      <div class="preview-header">
        <span class="style-name">{{ currentStyle.name }}</span>
        <el-tag>{{ currentStyle.category }}</el-tag>
      </div>
      <div class="style-author" v-if="currentStyle.source_author">
        参考作者：{{ currentStyle.source_author }}
      </div>
      <div class="style-features" v-if="currentStyle.style_features">
        <div class="feature-item" v-for="(value, key) in currentStyle.style_features" :key="key">
          <span class="feature-label">{{ featureLabels[key] || key }}：</span>
          <span class="feature-value">{{ value }}</span>
        </div>
      </div>
    </div>

    <el-divider />

    <!-- 主角约束配置 -->
    <div class="constraint-section">
      <div class="section-header">
        <el-icon><User /></el-icon>
        <span>主角约束</span>
        <el-tooltip content="确保每章内容围绕主角展开，防止剧情发散">
          <el-icon class="help-icon"><QuestionFilled /></el-icon>
        </el-tooltip>
      </div>
      
      <el-form label-position="top" size="small">
        <el-form-item label="主要主角">
          <el-input v-model="protagonistFocus.main_protagonist" placeholder="如：工藤新一" />
        </el-form-item>
        <el-form-item label="主角出镜率">
          <el-slider v-model="protagonistFocus.focus_level" :min="0" :max="100" :format-tooltip="val => val + '%'" />
        </el-form-item>
        <el-form-item label="叙事视角">
          <el-radio-group v-model="protagonistFocus.pov_type">
            <el-radio value="limited">限制视角</el-radio>
            <el-radio value="omniscient">全知视角</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="允许的视角人物">
          <el-select v-model="protagonistFocus.allowed_povs" multiple placeholder="选择或输入" allow-create filterable style="width: 100%">
            <el-option v-for="char in characters" :key="char.name" :label="char.name" :value="char.name" />
          </el-select>
        </el-form-item>
      </el-form>
    </div>

    <el-divider />

    <!-- 方向约束配置 -->
    <div class="constraint-section">
      <div class="section-header">
        <el-icon><Compass /></el-icon>
        <span>方向约束</span>
        <el-tooltip content="确保剧情始终朝着主线方向发展">
          <el-icon class="help-icon"><QuestionFilled /></el-icon>
        </el-tooltip>
      </div>
      
      <el-form label-position="top" size="small">
        <el-form-item label="主线剧情">
          <el-input v-model="directionConstraints.main_plot" type="textarea" :rows="2" placeholder="核心故事线，如：追查黑暗组织真相" />
        </el-form-item>
        <el-form-item label="关键里程碑">
          <el-select v-model="directionConstraints.key_milestones" multiple allow-create filterable placeholder="添加关键剧情节点" style="width: 100%">
            <el-option label="发现线索" value="发现线索" />
            <el-option label="揭露阴谋" value="揭露阴谋" />
            <el-option label="最终对决" value="最终对决" />
          </el-select>
        </el-form-item>
        <el-form-item label="必要元素">
          <el-select v-model="directionConstraints.required_elements" multiple allow-create filterable placeholder="必须包含的元素" style="width: 100%">
            <el-option label="推理" value="推理" />
            <el-option label="悬疑" value="悬疑" />
            <el-option label="动作" value="动作" />
            <el-option label="感情" value="感情" />
          </el-select>
        </el-form-item>
        <el-form-item label="禁止元素">
          <el-select v-model="directionConstraints.forbidden_elements" multiple allow-create filterable placeholder="不能出现的元素" style="width: 100%">
            <el-option label="超自然" value="超自然" />
            <el-option label="穿越" value="穿越" />
            <el-option label="重生" value="重生" />
          </el-select>
        </el-form-item>
        <el-form-item label="基调一致性">
          <el-input v-model="directionConstraints.tone_consistency" placeholder="如：紧张刺激、温馨治愈" />
        </el-form-item>
      </el-form>
    </div>

    <div class="action-buttons">
      <el-button type="primary" @click="saveConfig" :loading="saving">
        <el-icon><Check /></el-icon> 保存配置
      </el-button>
    </div>

    <!-- 创建自定义风格对话框 -->
    <el-dialog v-model="showCreateDialog" title="创建自定义风格" width="600px">
      <el-form label-width="100px">
        <el-form-item label="风格名称" required>
          <el-input v-model="newStyle.name" placeholder="如：我的武侠风" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="newStyle.category" placeholder="选择分类">
            <el-option label="武侠" value="武侠" />
            <el-option label="言情" value="言情" />
            <el-option label="悬疑" value="悬疑" />
            <el-option label="科幻" value="科幻" />
            <el-option label="奇幻" value="奇幻" />
            <el-option label="网文" value="网文" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="参考作者">
          <el-input v-model="newStyle.source_author" placeholder="如：金庸" />
        </el-form-item>
        <el-form-item label="参考作品">
          <el-select v-model="newStyle.source_works" multiple allow-create filterable placeholder="添加参考作品" style="width: 100%">
          </el-select>
        </el-form-item>
        <el-form-item label="样本文本" required>
          <el-input 
            v-model="newStyle.sampleText" 
            type="textarea" 
            :rows="8" 
            placeholder="粘贴参考作品的典型段落（至少500字），AI将分析提炼风格特征..."
          />
          <div class="sample-hint">
            提示：可以粘贴多个段落，包括对话、描写、动作等不同类型
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="createStyle" :loading="creating">
          <el-icon><MagicStick /></el-icon> AI分析并创建
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { MagicStick, Plus, User, Compass, QuestionFilled, Check } from '@element-plus/icons-vue'
import { get, post, put } from '@/services/api'

const props = defineProps({
  projectId: { type: String, required: true },
  characters: { type: Array, default: () => [] },
  apiKeyId: { type: String, default: '' },
  model: { type: String, default: 'DeepSeek-V3' }
})

const emit = defineEmits(['update:stylePrompt', 'configSaved'])

// 状态
const presetStyles = ref([])
const customStyles = ref([])
const selectedStyleId = ref('')
const currentStyle = ref(null)
const showCreateDialog = ref(false)
const saving = ref(false)
const creating = ref(false)

// 主角约束
const protagonistFocus = ref({
  main_protagonist: '',
  focus_level: 70,
  pov_type: 'limited',
  allowed_povs: []
})

// 方向约束
const directionConstraints = ref({
  main_plot: '',
  key_milestones: [],
  required_elements: [],
  forbidden_elements: [],
  tone_consistency: ''
})

// 新建风格
const newStyle = ref({
  name: '',
  category: '其他',
  source_author: '',
  source_works: [],
  sampleText: ''
})

// 特征标签映射
const featureLabels = {
  narrative_voice: '叙事视角',
  sentence_style: '句式风格',
  dialogue_style: '对话风格',
  description_style: '描写风格',
  pacing: '节奏特点',
  emotional_tone: '情感基调'
}

// 加载预设风格
const loadPresetStyles = async () => {
  try {
    const res = await get('/novel/styles/presets')
    presetStyles.value = res.styles || []
  } catch (error) {
    console.error('加载预设风格失败:', error)
  }
}

// 加载自定义风格
const loadCustomStyles = async () => {
  try {
    const res = await get('/novel/styles/')
    customStyles.value = (res.styles || []).filter(s => !s.is_system)
  } catch (error) {
    console.error('加载自定义风格失败:', error)
  }
}

// 加载项目配置
const loadProjectConfig = async () => {
  try {
    const res = await get(`/novel/styles/project/${props.projectId}/config`)
    if (res.style_id) {
      selectedStyleId.value = res.style_id
    }
    if (res.protagonist_focus) {
      protagonistFocus.value = { ...protagonistFocus.value, ...res.protagonist_focus }
    }
    if (res.direction_constraints) {
      directionConstraints.value = { ...directionConstraints.value, ...res.direction_constraints }
    }
  } catch (error) {
    console.error('加载项目配置失败:', error)
  }
}

// 风格变化处理
const onStyleChange = (styleId) => {
  const preset = presetStyles.value.find(s => s.name === styleId)
  if (preset) {
    currentStyle.value = preset
    emit('update:stylePrompt', preset.description || '')
  } else {
    // 查找自定义风格
    const custom = customStyles.value.find(s => s.id === styleId)
    if (custom) {
      currentStyle.value = custom
      emit('update:stylePrompt', custom.system_prompt || '')
    }
  }
}

// 保存配置
const saveConfig = async () => {
  saving.value = true
  try {
    await put(`/novel/styles/project/${props.projectId}/config`, {
      style_id: selectedStyleId.value,
      protagonist_focus: {
        ...protagonistFocus.value,
        focus_level: protagonistFocus.value.focus_level / 100
      },
      direction_constraints: directionConstraints.value
    })
    ElMessage.success('配置保存成功')
    emit('configSaved', {
      style: currentStyle.value,
      protagonistFocus: protagonistFocus.value,
      directionConstraints: directionConstraints.value
    })
  } catch (error) {
    ElMessage.error('保存失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    saving.value = false
  }
}

// 创建风格
const createStyle = async () => {
  if (!newStyle.value.name || !newStyle.value.sampleText) {
    ElMessage.warning('请填写风格名称和样本文本')
    return
  }
  if (newStyle.value.sampleText.length < 100) {
    ElMessage.warning('样本文本至少需要100字')
    return
  }
  
  creating.value = true
  try {
    const res = await post('/novel/styles/', {
      name: newStyle.value.name,
      category: newStyle.value.category,
      source_author: newStyle.value.source_author,
      source_works: newStyle.value.source_works,
      samples: [newStyle.value.sampleText],
      api_key_id: props.apiKeyId,
      model: props.model
    })
    ElMessage.success('风格创建成功')
    showCreateDialog.value = false
    await loadCustomStyles()
    selectedStyleId.value = res.id
  } catch (error) {
    ElMessage.error('创建失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    creating.value = false
  }
}

onMounted(async () => {
  await loadPresetStyles()
  await loadCustomStyles()
  await loadProjectConfig()
})

// 监听角色变化，自动填充主角
watch(() => props.characters, (chars) => {
  if (chars.length > 0 && !protagonistFocus.value.main_protagonist) {
    const protagonist = chars.find(c => c.role === 'protagonist')
    if (protagonist) {
      protagonistFocus.value.main_protagonist = protagonist.name
      protagonistFocus.value.allowed_povs = [protagonist.name]
    }
  }
}, { immediate: true })
</script>

<style scoped>
.style-panel {
  padding: 16px;
  background: var(--el-bg-color);
  border-radius: 8px;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  margin-bottom: 12px;
  color: var(--el-text-color-primary);
}

.help-icon {
  color: var(--el-text-color-secondary);
  cursor: help;
}

.style-selector {
  margin-bottom: 16px;
}

.create-btn {
  margin-top: 8px;
  width: 100%;
}

.style-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.style-preview {
  background: var(--el-fill-color-light);
  padding: 12px;
  border-radius: 6px;
  margin-top: 12px;
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.style-name {
  font-weight: 600;
}

.style-author {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-bottom: 8px;
}

.style-features {
  font-size: 12px;
}

.feature-item {
  margin: 4px 0;
}

.feature-label {
  color: var(--el-text-color-secondary);
}

.constraint-section {
  margin: 16px 0;
}

.action-buttons {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}

.sample-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 4px;
}
</style>
