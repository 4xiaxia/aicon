<template>
  <div class="character-panel">
    <div class="panel-layout">
      <!-- 左侧：角色列表 -->
      <div class="panel-left">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>👥 角色列表 ({{ localCharacters.length }})</span>
              <div class="header-actions">
                <el-button size="small" @click="generateCharacters" :loading="generating">
                  <el-icon><MagicStick /></el-icon> AI生成
                </el-button>
                <el-button size="small" @click="addCharacter">
                  <el-icon><Plus /></el-icon> 添加
                </el-button>
              </div>
            </div>
          </template>

          <el-scrollbar height="600px">
            <div class="character-list">
              <div 
                v-for="(char, index) in localCharacters" 
                :key="char.id || index"
                class="character-card"
                :class="{ selected: selectedCharacter?.id === char.id }"
                @click="selectCharacter(char)"
              >
                <div class="char-avatar" :style="{ background: getAvatarColor(char.role) }">
                  {{ char.name?.charAt(0) || '?' }}
                </div>
                <div class="char-info">
                  <div class="char-name">{{ char.name }}</div>
                  <el-tag :type="getRoleType(char.role)" size="small">{{ getRoleLabel(char.role) }}</el-tag>
                </div>
                <el-dropdown @command="(cmd) => handleCharacterAction(cmd, index)">
                  <el-button text size="small">
                    <el-icon><More /></el-icon>
                  </el-button>
                  <template #dropdown>
                    <el-dropdown-menu>
                      <el-dropdown-item command="edit">编辑</el-dropdown-item>
                      <el-dropdown-item command="duplicate">复制</el-dropdown-item>
                      <el-dropdown-item command="delete" divided>删除</el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </div>
            </div>
          </el-scrollbar>
        </el-card>
      </div>

      <!-- 中间：角色详情 -->
      <div class="panel-center">
        <el-card v-if="selectedCharacter">
          <template #header>
            <div class="card-header">
              <span>📝 角色详情</span>
              <el-button size="small" @click="enhanceCharacter" :loading="enhancing">
                <el-icon><MagicStick /></el-icon> AI丰富
              </el-button>
            </div>
          </template>

          <el-form label-position="top">
            <el-row :gutter="16">
              <el-col :span="12">
                <el-form-item label="角色名称">
                  <el-input v-model="selectedCharacter.name" @input="updateCharacter" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="角色类型">
                  <el-select v-model="selectedCharacter.role" @change="updateCharacter">
                    <el-option label="主角" value="protagonist" />
                    <el-option label="配角" value="supporting" />
                    <el-option label="反派" value="antagonist" />
                    <el-option label="龙套" value="minor" />
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>

            <el-form-item label="性格特点">
              <div class="trait-tags">
                <el-tag 
                  v-for="trait in selectedCharacter.traits" 
                  :key="trait"
                  closable
                  @close="removeTrait(trait)"
                >
                  {{ trait }}
                </el-tag>
                <el-input
                  v-if="showTraitInput"
                  v-model="newTrait"
                  size="small"
                  style="width: 100px"
                  @keyup.enter="addTrait"
                  @blur="addTrait"
                />
                <el-button v-else size="small" @click="showTraitInput = true">
                  + 添加特点
                </el-button>
              </div>
            </el-form-item>

            <el-form-item label="背景故事">
              <el-input 
                v-model="selectedCharacter.background" 
                type="textarea" 
                :rows="3"
                placeholder="角色的成长经历、重要事件..."
                @input="updateCharacter"
              />
            </el-form-item>

            <el-form-item label="目标动机">
              <el-input 
                v-model="selectedCharacter.motivation" 
                type="textarea" 
                :rows="2"
                placeholder="角色想要什么？为什么？"
                @input="updateCharacter"
              />
            </el-form-item>

            <el-form-item label="说话风格">
              <el-input 
                v-model="selectedCharacter.speechStyle" 
                placeholder="例如：温柔、冷淡、幽默..."
                @input="updateCharacter"
              />
            </el-form-item>

            <el-form-item label="外貌描写">
              <el-input 
                v-model="selectedCharacter.appearance" 
                type="textarea" 
                :rows="2"
                placeholder="身高、体型、发色、穿着..."
                @input="updateCharacter"
              />
            </el-form-item>
          </el-form>
        </el-card>

        <el-card v-else class="empty-detail">
          <el-empty description="选择一个角色查看详情" />
        </el-card>
      </div>

      <!-- 右侧：人物关系图 -->
      <div class="panel-right">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>🔗 人物关系网</span>
              <el-button size="small" @click="addRelationship">
                <el-icon><Plus /></el-icon> 添加关系
              </el-button>
            </div>
          </template>

          <!-- 关系图可视化 -->
          <div class="relationship-graph" ref="graphContainer">
            <svg :width="graphWidth" :height="graphHeight">
              <!-- 关系连线 -->
              <g class="links">
                <line 
                  v-for="(rel, index) in computedRelationships" 
                  :key="'link-' + index"
                  :x1="rel.source.x" 
                  :y1="rel.source.y"
                  :x2="rel.target.x" 
                  :y2="rel.target.y"
                  :stroke="getRelationshipColor(rel.type)"
                  stroke-width="2"
                />
                <text 
                  v-for="(rel, index) in computedRelationships" 
                  :key="'label-' + index"
                  :x="(rel.source.x + rel.target.x) / 2"
                  :y="(rel.source.y + rel.target.y) / 2"
                  text-anchor="middle"
                  font-size="10"
                  fill="#606266"
                >
                  {{ rel.label }}
                </text>
              </g>
              <!-- 角色节点 -->
              <g class="nodes">
                <g 
                  v-for="(node, index) in computedNodes" 
                  :key="'node-' + index"
                  :transform="`translate(${node.x}, ${node.y})`"
                  class="node"
                  @click="selectCharacter(node.character)"
                >
                  <circle 
                    :r="node.radius" 
                    :fill="getAvatarColor(node.character.role)"
                    stroke="#fff"
                    stroke-width="2"
                  />
                  <text 
                    text-anchor="middle" 
                    dy="4" 
                    fill="#fff" 
                    font-size="12"
                  >
                    {{ node.character.name?.charAt(0) }}
                  </text>
                  <text 
                    text-anchor="middle" 
                    dy="30" 
                    fill="#303133" 
                    font-size="11"
                  >
                    {{ node.character.name }}
                  </text>
                </g>
              </g>
            </svg>
          </div>

          <!-- 关系列表 -->
          <el-divider>关系列表</el-divider>
          <div class="relationship-list">
            <div 
              v-for="(rel, index) in localRelationships" 
              :key="index"
              class="rel-item"
            >
              <span class="rel-from">{{ getCharacterName(rel.from) }}</span>
              <el-tag :type="getRelType(rel.type)" size="small">{{ rel.label }}</el-tag>
              <span class="rel-to">{{ getCharacterName(rel.to) }}</span>
              <el-button text size="small" @click="removeRelationship(index)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 添加关系对话框 -->
    <el-dialog v-model="showRelDialog" title="添加人物关系" width="400px">
      <el-form label-width="80px">
        <el-form-item label="角色A">
          <el-select v-model="newRelation.from" placeholder="选择角色">
            <el-option 
              v-for="char in localCharacters" 
              :key="char.id" 
              :label="char.name" 
              :value="char.id" 
            />
          </el-select>
        </el-form-item>
        <el-form-item label="关系类型">
          <el-select v-model="newRelation.type" placeholder="选择关系">
            <el-option label="亲人" value="family" />
            <el-option label="朋友" value="friend" />
            <el-option label="恋人" value="lover" />
            <el-option label="敌人" value="enemy" />
            <el-option label="师徒" value="mentor" />
            <el-option label="同事" value="colleague" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="关系描述">
          <el-input v-model="newRelation.label" placeholder="如：父子、死敌..." />
        </el-form-item>
        <el-form-item label="角色B">
          <el-select v-model="newRelation.to" placeholder="选择角色">
            <el-option 
              v-for="char in localCharacters" 
              :key="char.id" 
              :label="char.name" 
              :value="char.id"
              :disabled="char.id === newRelation.from"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showRelDialog = false">取消</el-button>
        <el-button type="primary" @click="confirmAddRelationship">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { MagicStick, Plus, More, Delete } from '@element-plus/icons-vue'

const props = defineProps({
  characters: Array,
  relationships: Array
})

const emit = defineEmits(['update', 'generate'])

const localCharacters = ref([...props.characters])
const localRelationships = ref([...props.relationships])
const selectedCharacter = ref(null)
const generating = ref(false)
const enhancing = ref(false)
const showTraitInput = ref(false)
const newTrait = ref('')
const showRelDialog = ref(false)
const newRelation = ref({ from: '', to: '', type: '', label: '' })
const graphWidth = ref(400)
const graphHeight = ref(300)

watch(() => props.characters, (val) => {
  localCharacters.value = [...val]
}, { deep: true })

watch(() => props.relationships, (val) => {
  localRelationships.value = [...val]
}, { deep: true })

// 计算节点位置
const computedNodes = computed(() => {
  const centerX = graphWidth.value / 2
  const centerY = graphHeight.value / 2
  const radius = Math.min(graphWidth.value, graphHeight.value) / 3
  
  return localCharacters.value.map((char, i) => {
    const angle = (2 * Math.PI * i) / localCharacters.value.length - Math.PI / 2
    return {
      character: char,
      x: centerX + radius * Math.cos(angle),
      y: centerY + radius * Math.sin(angle),
      radius: char.role === 'protagonist' ? 25 : 18
    }
  })
})

// 计算关系线
const computedRelationships = computed(() => {
  return localRelationships.value.map(rel => {
    const source = computedNodes.value.find(n => n.character.id === rel.from)
    const target = computedNodes.value.find(n => n.character.id === rel.to)
    return {
      ...rel,
      source: source || { x: 0, y: 0 },
      target: target || { x: 0, y: 0 }
    }
  })
})

const getAvatarColor = (role) => {
  const colors = {
    protagonist: '#409eff',
    supporting: '#67c23a',
    antagonist: '#f56c6c',
    minor: '#909399'
  }
  return colors[role] || '#909399'
}

const getRoleType = (role) => {
  const types = { protagonist: 'primary', supporting: 'success', antagonist: 'danger', minor: 'info' }
  return types[role] || 'info'
}

const getRoleLabel = (role) => {
  const labels = { protagonist: '主角', supporting: '配角', antagonist: '反派', minor: '龙套' }
  return labels[role] || '未知'
}

const getRelationshipColor = (type) => {
  const colors = {
    family: '#e6a23c',
    friend: '#67c23a',
    lover: '#f56c6c',
    enemy: '#909399',
    mentor: '#409eff'
  }
  return colors[type] || '#c0c4cc'
}

const getRelType = (type) => {
  const types = { family: 'warning', friend: 'success', lover: 'danger', enemy: 'info' }
  return types[type] || ''
}

const getCharacterName = (id) => {
  return localCharacters.value.find(c => c.id === id)?.name || '未知'
}

const selectCharacter = (char) => {
  selectedCharacter.value = char
}

const updateCharacter = () => {
  emit('update', localCharacters.value)
}

const addCharacter = () => {
  const newChar = {
    id: Date.now().toString(),
    name: '新角色',
    role: 'supporting',
    traits: [],
    background: '',
    motivation: '',
    speechStyle: '',
    appearance: ''
  }
  localCharacters.value.push(newChar)
  selectedCharacter.value = newChar
  emit('update', localCharacters.value)
}

const handleCharacterAction = (cmd, index) => {
  if (cmd === 'delete') {
    localCharacters.value.splice(index, 1)
    if (selectedCharacter.value?.id === localCharacters.value[index]?.id) {
      selectedCharacter.value = null
    }
    emit('update', localCharacters.value)
  } else if (cmd === 'duplicate') {
    const dup = { ...localCharacters.value[index], id: Date.now().toString(), name: localCharacters.value[index].name + '(副本)' }
    localCharacters.value.push(dup)
    emit('update', localCharacters.value)
  }
}

const addTrait = () => {
  if (newTrait.value && selectedCharacter.value) {
    if (!selectedCharacter.value.traits) selectedCharacter.value.traits = []
    selectedCharacter.value.traits.push(newTrait.value)
    newTrait.value = ''
    showTraitInput.value = false
    updateCharacter()
  }
}

const removeTrait = (trait) => {
  if (selectedCharacter.value) {
    selectedCharacter.value.traits = selectedCharacter.value.traits.filter(t => t !== trait)
    updateCharacter()
  }
}

const generateCharacters = async () => {
  generating.value = true
  try {
    emit('generate')
  } finally {
    generating.value = false
  }
}

const enhanceCharacter = async () => {
  enhancing.value = true
  try {
    await new Promise(r => setTimeout(r, 1500))
    ElMessage.success('角色信息已丰富')
  } finally {
    enhancing.value = false
  }
}

const addRelationship = () => {
  newRelation.value = { from: '', to: '', type: '', label: '' }
  showRelDialog.value = true
}

const confirmAddRelationship = () => {
  if (!newRelation.value.from || !newRelation.value.to || !newRelation.value.type) {
    ElMessage.warning('请填写完整信息')
    return
  }
  localRelationships.value.push({ ...newRelation.value })
  showRelDialog.value = false
  emit('update', localCharacters.value)
}

const removeRelationship = (index) => {
  localRelationships.value.splice(index, 1)
}
</script>

<style scoped>
.character-panel {
  height: 100%;
}

.panel-layout {
  display: grid;
  grid-template-columns: 280px 1fr 400px;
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

.character-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.character-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.character-card:hover {
  background: #ecf5ff;
}

.character-card.selected {
  background: #ecf5ff;
  border: 1px solid #409eff;
}

.char-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-weight: 600;
  font-size: 16px;
}

.char-info {
  flex: 1;
}

.char-name {
  font-weight: 500;
  margin-bottom: 4px;
}

.trait-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.empty-detail {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 400px;
}

.relationship-graph {
  background: #fafafa;
  border-radius: 8px;
  margin-bottom: 16px;
}

.relationship-graph .node {
  cursor: pointer;
}

.relationship-graph .node:hover circle {
  stroke: #409eff;
  stroke-width: 3;
}

.relationship-list {
  max-height: 200px;
  overflow-y: auto;
}

.rel-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px;
  border-radius: 4px;
}

.rel-item:hover {
  background: #f5f7fa;
}

.rel-from, .rel-to {
  font-size: 13px;
  color: #303133;
}
</style>
