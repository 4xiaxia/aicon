<template>
  <div class="storyline-panel">
    <div class="panel-layout">
      <!-- 左侧：故事线列表 -->
      <div class="panel-left">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>📈 故事线</span>
              <el-button size="small" @click="addStoryline">
                <el-icon><Plus /></el-icon> 添加
              </el-button>
            </div>
          </template>

          <div class="storyline-list">
            <div 
              v-for="(line, index) in localStorylines" 
              :key="index"
              class="storyline-item"
              :class="{ selected: selectedIndex === index }"
              @click="selectStoryline(index)"
            >
              <div class="line-color" :style="{ background: line.color }"></div>
              <div class="line-info">
                <span class="line-name">{{ line.name }}</span>
                <el-tag :type="line.isMain ? 'primary' : 'info'" size="small">
                  {{ line.isMain ? '主线' : '支线' }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-card>

        <!-- 约束列表 -->
        <el-card>
          <template #header>
            <div class="card-header">
              <span>⚠️ 剧情约束</span>
              <el-button size="small" @click="addConstraint">
                <el-icon><Plus /></el-icon>
              </el-button>
            </div>
          </template>

          <div class="constraint-list">
            <div v-for="(con, index) in localConstraints" :key="index" class="constraint-item">
              <el-icon :color="getConstraintColor(con.type)">
                <Warning v-if="con.type === 'must'" />
                <InfoFilled v-else />
              </el-icon>
              <span>{{ con.description }}</span>
              <el-button text size="small" @click="removeConstraint(index)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 右侧：时间线视图 -->
      <div class="panel-right">
        <el-card>
          <template #header>
            <span>📅 时间线视图</span>
          </template>

          <div class="timeline-view">
            <div class="timeline-header">
              <div v-for="i in 20" :key="i" class="chapter-marker">
                第{{ i }}章
              </div>
            </div>
            <div class="timeline-tracks">
              <div 
                v-for="(line, lineIndex) in localStorylines" 
                :key="lineIndex"
                class="timeline-track"
              >
                <div class="track-label" :style="{ background: line.color }">
                  {{ line.name }}
                </div>
                <div class="track-events">
                  <div 
                    v-for="(event, eventIndex) in line.events" 
                    :key="eventIndex"
                    class="track-event"
                    :style="{ 
                      left: `${(event.chapter - 1) * 5}%`,
                      background: line.color
                    }"
                    :title="event.description"
                  >
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 伏笔管理 -->
          <el-divider>伏笔管理</el-divider>
          <div class="foreshadowing-list">
            <div v-for="(fs, index) in foreshadowings" :key="index" class="fs-item">
              <div class="fs-plant">
                <el-tag type="warning" size="small">埋设: 第{{ fs.plantChapter }}章</el-tag>
                <span>{{ fs.description }}</span>
              </div>
              <div class="fs-payoff">
                <el-tag :type="fs.payoffChapter ? 'success' : 'info'" size="small">
                  回收: {{ fs.payoffChapter ? `第${fs.payoffChapter}章` : '待定' }}
                </el-tag>
              </div>
            </div>
            <el-button text @click="addForeshadowing">
              <el-icon><Plus /></el-icon> 添加伏笔
            </el-button>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Plus, Delete, Warning, InfoFilled } from '@element-plus/icons-vue'

const props = defineProps({
  storylines: Array,
  constraints: Array
})

const emit = defineEmits(['update'])

const localStorylines = ref(props.storylines.length > 0 ? [...props.storylines] : [
  { name: '主线剧情', isMain: true, color: '#409eff', events: [] }
])
const localConstraints = ref([...props.constraints])
const selectedIndex = ref(0)
const foreshadowings = ref([])

const selectStoryline = (index) => {
  selectedIndex.value = index
}

const addStoryline = () => {
  localStorylines.value.push({
    name: '新支线',
    isMain: false,
    color: `hsl(${Math.random() * 360}, 70%, 50%)`,
    events: []
  })
  emit('update', localStorylines.value)
}

const addConstraint = () => {
  localConstraints.value.push({
    type: 'must',
    description: '新约束...'
  })
}

const removeConstraint = (index) => {
  localConstraints.value.splice(index, 1)
}

const getConstraintColor = (type) => {
  return type === 'must' ? '#f56c6c' : '#409eff'
}

const addForeshadowing = () => {
  foreshadowings.value.push({
    description: '新伏笔',
    plantChapter: 1,
    payoffChapter: null
  })
}
</script>

<style scoped>
.storyline-panel { height: 100%; }
.panel-layout { display: grid; grid-template-columns: 300px 1fr; gap: 16px; height: 100%; }
.panel-left { display: flex; flex-direction: column; gap: 16px; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.storyline-list, .constraint-list { display: flex; flex-direction: column; gap: 8px; }
.storyline-item { display: flex; align-items: center; gap: 12px; padding: 12px; background: #f5f7fa; border-radius: 8px; cursor: pointer; }
.storyline-item.selected { background: #ecf5ff; border: 1px solid #409eff; }
.line-color { width: 8px; height: 40px; border-radius: 4px; }
.line-info { display: flex; flex-direction: column; gap: 4px; }
.line-name { font-weight: 500; }
.constraint-item { display: flex; align-items: center; gap: 8px; padding: 8px; background: #f5f7fa; border-radius: 4px; font-size: 13px; }
.timeline-view { overflow-x: auto; }
.timeline-header { display: flex; border-bottom: 1px solid #e4e7ed; padding-bottom: 8px; margin-bottom: 16px; }
.chapter-marker { width: 5%; text-align: center; font-size: 11px; color: #909399; }
.timeline-tracks { display: flex; flex-direction: column; gap: 12px; }
.timeline-track { display: flex; align-items: center; }
.track-label { padding: 4px 8px; border-radius: 4px; color: #fff; font-size: 12px; min-width: 80px; text-align: center; margin-right: 12px; }
.track-events { position: relative; flex: 1; height: 24px; background: #f5f7fa; border-radius: 12px; }
.track-event { position: absolute; width: 12px; height: 12px; border-radius: 50%; top: 6px; cursor: pointer; }
.foreshadowing-list { display: flex; flex-direction: column; gap: 12px; }
.fs-item { padding: 12px; background: #f5f7fa; border-radius: 8px; }
.fs-plant, .fs-payoff { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }
</style>
