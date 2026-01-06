<template>
  <div class="node-palette">
    <div class="palette-header">
      <h3>节点类型</h3>
      <el-input v-model="search" placeholder="搜索节点..." size="small" clearable>
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
    </div>
    
    <div class="palette-content">
      <div 
        v-for="category in filteredCategories" 
        :key="category.name" 
        class="node-category"
      >
        <div class="category-header" @click="toggleCategory(category.name)">
          <el-icon :class="{ rotated: !expandedCategories.includes(category.name) }">
            <ArrowDown />
          </el-icon>
          <span>{{ category.label }}</span>
          <span class="category-count">{{ category.nodes.length }}</span>
        </div>
        
        <transition name="collapse">
          <div v-show="expandedCategories.includes(category.name)" class="category-nodes">
            <div
              v-for="node in category.nodes"
              :key="node.type"
              class="palette-node"
              :class="node.type"
              draggable="true"
              @dragstart="onDragStart($event, node)"
              @click="$emit('add-node', node.type)"
            >
              <el-icon :size="20" class="node-icon">
                <component :is="node.icon" />
              </el-icon>
              <div class="node-info">
                <span class="node-name">{{ node.label }}</span>
                <span class="node-desc">{{ node.description }}</span>
              </div>
            </div>
          </div>
        </transition>
      </div>
    </div>
    
    <div class="palette-footer">
      <el-button type="primary" size="small" @click="$emit('ai-expand')">
        <el-icon><MagicStick /></el-icon>
        AI智能生成
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { 
  Search, ArrowDown, MagicStick,
  Document, Collection, Compass, User, 
  Connection, Star, Location, Flag,
  Notification, ChatDotRound, Setting
} from '@element-plus/icons-vue'

defineEmits(['add-node', 'ai-expand'])

const search = ref('')
const expandedCategories = ref(['structure', 'story', 'character'])

const nodeCategories = [
  {
    name: 'structure',
    label: '故事结构',
    nodes: [
      { type: 'premise', label: '核心前提', icon: Star, description: '故事的一句话概括' },
      { type: 'act', label: '幕', icon: Flag, description: '故事的大段落划分' },
      { type: 'chapter', label: '章节', icon: Document, description: '故事的章节单元' },
      { type: 'scene', label: '场景', icon: Location, description: '具体的故事场景' },
      { type: 'beat', label: '节拍', icon: Notification, description: '场景中的情节点' },
    ]
  },
  {
    name: 'story',
    label: '故事元素',
    nodes: [
      { type: 'conflict', label: '冲突', icon: Connection, description: '角色面临的障碍' },
      { type: 'subplot', label: '支线', icon: Compass, description: '副线剧情' },
      { type: 'twist', label: '转折', icon: ChatDotRound, description: '剧情反转点' },
      { type: 'climax', label: '高潮', icon: Star, description: '故事的最高点' },
    ]
  },
  {
    name: 'character',
    label: '角色关系',
    nodes: [
      { type: 'protagonist', label: '主角', icon: User, description: '故事主人公' },
      { type: 'antagonist', label: '反派', icon: User, description: '对立角色' },
      { type: 'supporting', label: '配角', icon: User, description: '辅助角色' },
      { type: 'relationship', label: '关系', icon: Connection, description: '角色间的关系' },
    ]
  },
  {
    name: 'worldbuilding',
    label: '世界观',
    nodes: [
      { type: 'setting', label: '设定', icon: Setting, description: '世界背景设定' },
      { type: 'location', label: '地点', icon: Location, description: '故事发生地' },
      { type: 'lore', label: '知识', icon: Collection, description: '世界观知识' },
    ]
  }
]

const filteredCategories = computed(() => {
  if (!search.value) return nodeCategories
  const keyword = search.value.toLowerCase()
  return nodeCategories.map(cat => ({
    ...cat,
    nodes: cat.nodes.filter(n => 
      n.label.toLowerCase().includes(keyword) || 
      n.description.toLowerCase().includes(keyword)
    )
  })).filter(cat => cat.nodes.length > 0)
})

const toggleCategory = (name) => {
  const idx = expandedCategories.value.indexOf(name)
  if (idx >= 0) {
    expandedCategories.value.splice(idx, 1)
  } else {
    expandedCategories.value.push(name)
  }
}

const onDragStart = (event, node) => {
  event.dataTransfer.setData('application/vueflow', node.type)
  event.dataTransfer.effectAllowed = 'move'
}
</script>

<style scoped>
.node-palette {
  width: 280px;
  height: 100%;
  background: #ffffff;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
}

.palette-header {
  padding: 16px;
  border-bottom: 1px solid #e4e7ed;
}

.palette-header h3 {
  margin: 0 0 12px 0;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.palette-content {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.node-category {
  margin-bottom: 8px;
}

.category-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  cursor: pointer;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 600;
  color: #606266;
  transition: background 0.2s;
}

.category-header:hover {
  background: #f5f7fa;
}

.category-header .el-icon {
  transition: transform 0.2s;
}

.category-header .el-icon.rotated {
  transform: rotate(-90deg);
}

.category-count {
  margin-left: auto;
  font-size: 11px;
  color: #909399;
  background: #f0f2f5;
  padding: 2px 6px;
  border-radius: 10px;
}

.category-nodes {
  padding: 4px 0 4px 12px;
}

.palette-node {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  margin: 4px 0;
  border-radius: 8px;
  cursor: grab;
  transition: all 0.2s;
  border: 1px solid transparent;
  background: #fafafa;
}

.palette-node:hover {
  background: #ecf5ff;
  border-color: #409eff;
  transform: translateX(4px);
}

.palette-node:active {
  cursor: grabbing;
}

.palette-node.premise { border-left: 3px solid #e6a23c; }
.palette-node.act { border-left: 3px solid #909399; }
.palette-node.chapter { border-left: 3px solid #409eff; }
.palette-node.scene { border-left: 3px solid #67c23a; }
.palette-node.beat { border-left: 3px solid #f56c6c; }
.palette-node.conflict { border-left: 3px solid #f56c6c; }
.palette-node.subplot { border-left: 3px solid #909399; }
.palette-node.twist { border-left: 3px solid #e6a23c; }
.palette-node.climax { border-left: 3px solid #f56c6c; }
.palette-node.protagonist { border-left: 3px solid #409eff; }
.palette-node.antagonist { border-left: 3px solid #f56c6c; }
.palette-node.supporting { border-left: 3px solid #67c23a; }
.palette-node.relationship { border-left: 3px solid #909399; }
.palette-node.setting { border-left: 3px solid #909399; }
.palette-node.location { border-left: 3px solid #67c23a; }
.palette-node.lore { border-left: 3px solid #e6a23c; }

.node-icon {
  color: #606266;
  flex-shrink: 0;
}

.node-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.node-name {
  font-size: 13px;
  font-weight: 500;
  color: #303133;
}

.node-desc {
  font-size: 11px;
  color: #909399;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.palette-footer {
  padding: 12px 16px;
  border-top: 1px solid #e4e7ed;
}

.palette-footer .el-button {
  width: 100%;
}

.collapse-enter-active,
.collapse-leave-active {
  transition: all 0.2s ease;
  overflow: hidden;
}

.collapse-enter-from,
.collapse-leave-to {
  opacity: 0;
  max-height: 0;
}

.collapse-enter-to,
.collapse-leave-from {
  opacity: 1;
  max-height: 500px;
}
</style>
