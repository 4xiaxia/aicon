<template>
  <div class="character-panel">
    <div class="panel-header">
      <h3>角色列表</h3>
      <el-button type="primary" size="small" @click="showCreateDialog = true">
        <el-icon><Plus /></el-icon> 新建角色
      </el-button>
    </div>

    <div class="character-list" v-loading="loading">
      <el-card 
        v-for="char in characters" 
        :key="char.id" 
        class="character-card"
        shadow="hover"
        @click="selectCharacter(char)"
      >
        <div class="char-header">
          <div class="char-avatar" :style="{ backgroundColor: novelUtils.getRoleColor(char.role) }">
            {{ char.name.charAt(0) }}
          </div>
          <div class="char-info">
            <div class="char-name">{{ char.name }}</div>
            <el-tag :color="novelUtils.getRoleColor(char.role)" size="small" effect="dark">
              {{ novelUtils.getRoleText(char.role) }}
            </el-tag>
          </div>
        </div>
        <p class="char-background">{{ char.background || '暂无背景' }}</p>
        <div class="char-stats">
          <span>出场 {{ char.appearance_count || 0 }} 次</span>
          <span>对话 {{ char.dialogue_count || 0 }} 句</span>
        </div>
        <div class="char-actions" @click.stop>
          <el-button text size="small" @click="editCharacter(char)">
            <el-icon><Edit /></el-icon>
          </el-button>
          <el-button text size="small" type="danger" @click="confirmDelete(char)">
            <el-icon><Delete /></el-icon>
          </el-button>
        </div>
      </el-card>

      <el-empty v-if="!loading && characters.length === 0" description="暂无角色">
        <el-button type="primary" size="small" @click="showCreateDialog = true">创建角色</el-button>
      </el-empty>
    </div>

    <!-- 创建/编辑角色对话框 -->
    <el-dialog v-model="showCreateDialog" :title="editingCharacter ? '编辑角色' : '创建角色'" width="600px">
      <el-form :model="characterForm" :rules="formRules" ref="formRef" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="角色名" prop="name">
              <el-input v-model="characterForm.name" placeholder="角色姓名" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="角色定位" prop="role">
              <el-select v-model="characterForm.role">
                <el-option label="主角" value="protagonist" />
                <el-option label="反派" value="antagonist" />
                <el-option label="配角" value="supporting" />
                <el-option label="导师" value="mentor" />
                <el-option label="爱情线" value="love_interest" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="年龄">
              <el-input v-model="characterForm.age" placeholder="如：25岁" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="性别">
              <el-select v-model="characterForm.gender">
                <el-option label="男" value="男" />
                <el-option label="女" value="女" />
                <el-option label="其他" value="其他" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="职业">
              <el-input v-model="characterForm.occupation" placeholder="职业" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="背景故事">
          <el-input v-model="characterForm.background" type="textarea" :rows="3" placeholder="角色的背景故事" />
        </el-form-item>

        <el-form-item label="性格特点">
          <el-select v-model="characterForm.personality_traits" multiple placeholder="选择或输入性格特点" allow-create filterable>
            <el-option label="勇敢" value="勇敢" />
            <el-option label="聪明" value="聪明" />
            <el-option label="善良" value="善良" />
            <el-option label="冷酷" value="冷酷" />
            <el-option label="幽默" value="幽默" />
            <el-option label="固执" value="固执" />
            <el-option label="谨慎" value="谨慎" />
            <el-option label="冲动" value="冲动" />
          </el-select>
        </el-form-item>

        <el-form-item label="说话风格">
          <el-input v-model="characterForm.speech_style" placeholder="如：简洁干练、文绉绉的、带口音" />
        </el-form-item>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="短期目标">
              <el-input v-model="characterForm.goal_short_term" placeholder="角色近期想要达成的" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="长期目标">
              <el-input v-model="characterForm.goal_long_term" placeholder="角色的终极追求" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="外貌描述">
          <el-input v-model="characterForm.visual_description" type="textarea" :rows="2" placeholder="角色的外貌特征" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="closeDialog">取消</el-button>
        <el-button type="primary" @click="saveCharacter" :loading="saving">
          {{ editingCharacter ? '保存' : '创建' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Delete } from '@element-plus/icons-vue'
import { characterService, novelUtils } from '@/services/novel'

const props = defineProps({
  projectId: { type: String, required: true }
})

const emit = defineEmits(['character-select'])

const loading = ref(false)
const saving = ref(false)
const characters = ref([])
const showCreateDialog = ref(false)
const editingCharacter = ref(null)
const formRef = ref(null)

const characterForm = ref({
  name: '',
  role: 'supporting',
  age: '',
  gender: '',
  occupation: '',
  background: '',
  personality_traits: [],
  speech_style: '',
  goal_short_term: '',
  goal_long_term: '',
  visual_description: ''
})

const formRules = {
  name: [{ required: true, message: '请输入角色名', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色定位', trigger: 'change' }]
}

const loadCharacters = async () => {
  loading.value = true
  try {
    const res = await characterService.getCharacters(props.projectId)
    characters.value = res.data || res
  } catch (error) {
    ElMessage.error('加载角色失败')
  } finally {
    loading.value = false
  }
}

const selectCharacter = (char) => {
  emit('character-select', char)
}

const editCharacter = (char) => {
  editingCharacter.value = char
  characterForm.value = { ...char }
  showCreateDialog.value = true
}

const closeDialog = () => {
  showCreateDialog.value = false
  editingCharacter.value = null
  resetForm()
}

const resetForm = () => {
  characterForm.value = {
    name: '',
    role: 'supporting',
    age: '',
    gender: '',
    occupation: '',
    background: '',
    personality_traits: [],
    speech_style: '',
    goal_short_term: '',
    goal_long_term: '',
    visual_description: ''
  }
}

const saveCharacter = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  saving.value = true
  try {
    if (editingCharacter.value) {
      await characterService.updateCharacter(editingCharacter.value.id, characterForm.value)
      ElMessage.success('角色已更新')
    } else {
      await characterService.createCharacter({
        ...characterForm.value,
        project_id: props.projectId
      })
      ElMessage.success('角色已创建')
    }
    closeDialog()
    loadCharacters()
  } catch (error) {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

const confirmDelete = async (char) => {
  try {
    await ElMessageBox.confirm(`确定要删除角色"${char.name}"吗？`, '删除确认', { type: 'warning' })
    await characterService.deleteCharacter(char.id)
    ElMessage.success('删除成功')
    loadCharacters()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

onMounted(() => {
  loadCharacters()
})
</script>

<style scoped>
.character-panel {
  height: 100%;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.panel-header h3 {
  margin: 0;
}

.character-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

.character-card {
  cursor: pointer;
  transition: transform 0.2s;
}

.character-card:hover {
  transform: translateY(-2px);
}

.char-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.char-avatar {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 20px;
  font-weight: 600;
}

.char-name {
  font-weight: 600;
  font-size: 16px;
  margin-bottom: 4px;
}

.char-background {
  font-size: 13px;
  color: #606266;
  margin: 0 0 12px 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.char-stats {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #909399;
  margin-bottom: 8px;
}

.char-actions {
  display: flex;
  justify-content: flex-end;
  gap: 4px;
  padding-top: 8px;
  border-top: 1px solid #ebeef5;
}
</style>
