<template>
  <div class="novel-studio" v-loading="loading">
    <!-- 顶部工具栏 -->
    <div class="studio-header">
      <div class="header-left">
        <el-button text @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
        </el-button>
        <div class="project-info">
          <h2>{{ project?.title || '加载中...' }}</h2>
          <el-tag :type="novelUtils.getStatusType(project?.status)" size="small">
            {{ novelUtils.getStatusText(project?.status) }}
          </el-tag>
        </div>
      </div>
      
      <div class="header-center">
        <el-button-group>
          <el-button :type="activeTab === 'graph'" @click="activeTab = 'graph'">
            <el-icon><Share /></el-icon> 故事流
          </el-button>
          <el-button :type="activeTab === 'characters'" @click="activeTab = 'characters'">
            <el-icon><User /></el-icon> 角色
          </el-button>
          <el-button :type="activeTab === 'settings'" @click="activeTab = 'settings'">
            <el-icon><Setting /></el-icon> 设置
          </el-button>
        </el-button-group>
      </div>

      <div class="header-right">
        <el-button @click="showSnowflakeDialog = true" type="success">
          <el-icon><MagicStick /></el-icon> AI扩展
        </el-button>
        <el-button @click="exportToStudio" type="primary">
          <el-icon><VideoCamera /></el-icon> 导出影视
        </el-button>
      </div>
    </div>

    <!-- 进度条 -->
    <div class="progress-section" v-if="project">
      <div class="progress-info">
        <span>{{ novelUtils.formatWordCount(project.total_words) }} / {{ novelUtils.formatWordCount(project.target_word_count) }}</span>
        <span>{{ Math.round((project.total_words / project.target_word_count) * 100) }}%</span>
      </div>
      <el-progress 
        :percentage="Math.min(100, (project.total_words / project.target_word_count) * 100)" 
        :stroke-width="8"
        :show-text="false"
      />
    </div>

    <!-- 主内容区 -->
    <div class="studio-content">
      <!-- 故事流编辑器 -->
      <div v-show="activeTab === 'graph'" class="graph-container">
        <div class="graph-toolbar">
          <el-button size="small" @click="addNode('chapter')">
            <el-icon><Plus /></el-icon> 添加章节
          </el-button>
          <el-button size="small" @click="addNode('scene')">
            <el-icon><Plus /></el-icon> 添加场景
          </el-button>
          <el-button size="small" @click="createStructure">
            <el-icon><Grid /></el-icon> 生成结构
          </el-button>
          <el-divider direction="vertical" />
          <el-button size="small" @click="fitView">
            <el-icon><FullScreen /></el-icon> 适应视图
          </el-button>
          <el-button size="small" @click="savePositions">
            <el-icon><Check /></el-icon> 保存布局
          </el-button>
        </div>

        <div class="flow-wrapper" ref="flowWrapper">
          <!-- 空状态提示 -->
          <div v-if="nodes.length === 0 && !loading" class="empty-canvas">
            <el-empty description="故事画布为空">
              <template #image>
                <el-icon :size="64" color="#909399"><Share /></el-icon>
              </template>
              <div class="empty-actions">
                <el-button type="primary" @click="addNode('chapter')">
                  <el-icon><Plus /></el-icon> 添加第一个章节
                </el-button>
                <el-button @click="showSnowflakeDialog = true">
                  <el-icon><MagicStick /></el-icon> AI智能生成
                </el-button>
              </div>
            </el-empty>
          </div>

          <VueFlow
            v-else
            v-model:nodes="nodes"
            v-model:edges="edges"
            :default-viewport="{ zoom: 0.8 }"
            :min-zoom="0.2"
            :max-zoom="2"
            fit-view-on-init
            @node-click="onNodeClick"
            @edge-click="onEdgeClick"
            @nodes-change="onNodesChange"
            @connect="onConnect"
          >
            <Background />
            <Controls />
            <MiniMap />

            <!-- 自定义节点 -->
            <template #node-default="{ data }">
              <div class="story-node" :class="[data.nodeType, data.status]">
                <div class="node-header">
                  <span class="node-type">{{ getNodeTypeText(data.nodeType) }}</span>
                  <el-tag :type="novelUtils.getNodeStatusType(data.status)" size="small">
                    {{ novelUtils.getNodeStatusText(data.status) }}
                  </el-tag>
                </div>
                <div class="node-title">{{ data.label }}</div>
                <div class="node-summary" v-if="data.summary">{{ data.summary }}</div>
                <div class="node-footer">
                  <span v-if="data.wordCount">{{ data.wordCount }}字</span>
                  <span v-if="data.score">⭐{{ data.score.toFixed(1) }}</span>
                </div>
              </div>
            </template>
          </VueFlow>
        </div>
      </div>

      <!-- 角色管理 -->
      <div v-show="activeTab === 'characters'" class="characters-container">
        <CharacterPanel 
          :project-id="projectId" 
          @character-select="onCharacterSelect"
        />
      </div>

      <!-- 项目设置 -->
      <div v-show="activeTab === 'settings'" class="settings-container">
        <el-form :model="projectForm" label-width="120px" style="max-width: 600px">
          <el-form-item label="小说标题">
            <el-input v-model="projectForm.title" />
          </el-form-item>
          <el-form-item label="一句话梗概">
            <el-input v-model="projectForm.premise" type="textarea" :rows="3" />
          </el-form-item>
          <el-form-item label="故事简介">
            <el-input v-model="projectForm.logline" type="textarea" :rows="4" />
          </el-form-item>
          <el-form-item label="类型">
            <el-select v-model="projectForm.genre">
              <el-option label="玄幻" value="玄幻" />
              <el-option label="科幻" value="科幻" />
              <el-option label="都市" value="都市" />
              <el-option label="仙侠" value="仙侠" />
              <el-option label="历史" value="历史" />
              <el-option label="悬疑" value="悬疑" />
            </el-select>
          </el-form-item>
          <el-form-item label="目标字数">
            <el-input-number v-model="projectForm.target_word_count" :min="10000" :step="10000" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="saveProject">保存设置</el-button>
          </el-form-item>
        </el-form>
      </div>
    </div>

    <!-- 节点编辑侧边栏 -->
    <el-drawer v-model="showNodeDrawer" :title="selectedNode?.data?.label" size="500px">
      <NodeEditor
        v-if="selectedNode"
        :node="selectedNode"
        @update="onNodeUpdate"
        @critique="onNodeCritique"
        @close="showNodeDrawer = false"
      />
    </el-drawer>

    <!-- 雪花算法扩展对话框 -->
    <el-dialog v-model="showSnowflakeDialog" title="AI智能扩展" width="500px">
      <div class="snowflake-dialog">
        <p>使用雪花算法，AI将从你的一句话梗概自动扩展出完整的故事大纲。</p>
        
        <el-form label-width="100px">
          <el-form-item label="AI密钥" required>
            <el-select v-model="snowflakeForm.api_key_id" placeholder="选择API密钥" style="width: 100%">
              <el-option
                v-for="key in apiKeys"
                :key="key.id"
                :label="`${key.name} (${key.provider})`"
                :value="key.id"
              />
            </el-select>
            <div class="form-tip" v-if="apiKeys.length === 0">
              暂无可用密钥，请先在 <router-link to="/api-keys">API密钥</router-link> 页面添加
            </div>
          </el-form-item>
          <el-form-item label="扩展级别">
            <el-radio-group v-model="snowflakeForm.target_level">
              <el-radio value="premise">仅扩展梗概</el-radio>
              <el-radio value="chapter">生成章节大纲</el-radio>
              <el-radio value="scene">生成场景细节</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="章节数量" v-if="snowflakeForm.target_level !== 'premise'">
            <el-slider v-model="snowflakeForm.chapter_count" :min="5" :max="100" show-input />
          </el-form-item>
        </el-form>
      </div>
      <template #footer>
        <el-button @click="showSnowflakeDialog = false">取消</el-button>
        <el-button type="primary" @click="runSnowflake" :loading="expanding" :disabled="!snowflakeForm.api_key_id">
          开始扩展
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { VueFlow, useVueFlow } from '@vue-flow/core'
import { Background } from '@vue-flow/background'
import { Controls } from '@vue-flow/controls'
import { MiniMap } from '@vue-flow/minimap'
import { 
  ArrowLeft, Share, User, Setting, MagicStick, VideoCamera,
  Plus, Grid, FullScreen, Check
} from '@element-plus/icons-vue'
import { novelProjectService, storyNodeService, novelUtils } from '@/services/novel'
import CharacterPanel from '@/components/novel/CharacterPanel.vue'
import NodeEditor from '@/components/novel/NodeEditor.vue'

const props = defineProps({
  projectId: { type: String, required: true }
})

const router = useRouter()
const { fitView } = useVueFlow()

const loading = ref(false)
const expanding = ref(false)
const project = ref(null)
const nodes = ref([])
const edges = ref([])
const activeTab = ref('graph')
const selectedNode = ref(null)
const showNodeDrawer = ref(false)
const showSnowflakeDialog = ref(false)

const projectForm = ref({
  title: '',
  premise: '',
  logline: '',
  genre: '',
  target_word_count: 500000
})

const snowflakeForm = ref({
  target_level: 'chapter',
  chapter_count: 20,
  api_key_id: ''
})

const apiKeys = ref([])

const loadProject = async () => {
  loading.value = true
  try {
    const res = await novelProjectService.getProject(props.projectId)
    project.value = res.data || res
    projectForm.value = { ...project.value }
  } catch (error) {
    ElMessage.error('加载项目失败')
  } finally {
    loading.value = false
  }
}

const loadGraph = async () => {
  try {
    const res = await novelProjectService.getGraph(props.projectId)
    console.log('Graph API response:', res)
    const data = res.data || res
    console.log('Parsed graph data:', data)
    nodes.value = data.nodes || []
    edges.value = data.edges || []
    console.log('Loaded nodes:', nodes.value.length, 'edges:', edges.value.length)
  } catch (error) {
    console.error('加载图数据失败:', error)
  }
}

const goBack = () => {
  router.push('/novel')
}

const getNodeTypeText = (type) => {
  const map = {
    'premise': '前提',
    'act': '幕',
    'chapter': '章节',
    'scene': '场景',
    'beat': '节拍',
    'branch': '分支'
  }
  return map[type] || type
}

const addNode = async (nodeType) => {
  try {
    const lastNode = nodes.value[nodes.value.length - 1]
    const newNode = await storyNodeService.createNode({
      project_id: props.projectId,
      node_type: nodeType,
      title: `新${getNodeTypeText(nodeType)}`,
      order_index: nodes.value.length,
      position_x: lastNode ? lastNode.position.x : 400,
      position_y: lastNode ? lastNode.position.y + 150 : 100
    })
    await loadGraph()
    ElMessage.success('节点已添加')
  } catch (error) {
    ElMessage.error('添加节点失败')
  }
}

const createStructure = async () => {
  try {
    await novelProjectService.createStructure(props.projectId, {
      structure_type: project.value?.structure_type || 'three_act'
    })
    await loadGraph()
    ElMessage.success('结构已生成')
  } catch (error) {
    ElMessage.error('生成结构失败')
  }
}

const savePositions = async () => {
  try {
    const updates = nodes.value.map(n => ({
      id: n.id,
      x: n.position.x,
      y: n.position.y
    }))
    await storyNodeService.batchUpdatePositions(updates)
    ElMessage.success('布局已保存')
  } catch (error) {
    ElMessage.error('保存布局失败')
  }
}

const onNodeClick = ({ node }) => {
  selectedNode.value = node
  showNodeDrawer.value = true
}

const onEdgeClick = ({ edge }) => {
  console.log('Edge clicked:', edge)
}

const onNodesChange = (changes) => {
  // Vue Flow handles this internally
}

const onConnect = async (connection) => {
  try {
    await storyNodeService.createConnection({
      project_id: props.projectId,
      from_node_id: connection.source,
      to_node_id: connection.target,
      connection_type: 'sequence'
    })
    await loadGraph()
  } catch (error) {
    ElMessage.error('创建连接失败')
  }
}

const onNodeUpdate = async (nodeId, data) => {
  try {
    await storyNodeService.updateNode(nodeId, data)
    await loadGraph()
    ElMessage.success('节点已更新')
  } catch (error) {
    ElMessage.error('更新节点失败')
  }
}

const onNodeCritique = async (nodeId) => {
  try {
    const res = await storyNodeService.critiqueNode(nodeId)
    await loadGraph()
    ElMessage.success(`评审完成，得分: ${res.overall_score?.toFixed(1)}`)
  } catch (error) {
    ElMessage.error('评审失败')
  }
}

const onCharacterSelect = (character) => {
  console.log('Character selected:', character)
}

const saveProject = async () => {
  try {
    await novelProjectService.updateProject(props.projectId, projectForm.value)
    project.value = { ...project.value, ...projectForm.value }
    ElMessage.success('设置已保存')
  } catch (error) {
    ElMessage.error('保存失败')
  }
}

const runSnowflake = async () => {
  expanding.value = true
  try {
    const res = await novelProjectService.snowflakeExpand(props.projectId, snowflakeForm.value)
    const result = res.data || res
    showSnowflakeDialog.value = false
    await loadProject()
    await loadGraph()
    ElMessage.success(`扩展完成！生成了 ${result.nodes_created || 0} 个节点`)
  } catch (error) {
    ElMessage.error('扩展失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    expanding.value = false
  }
}

const exportToStudio = async () => {
  try {
    await novelProjectService.exportToStudio(props.projectId)
    ElMessage.success('导出成功，请前往影视工作室查看')
  } catch (error) {
    ElMessage.error('导出失败')
  }
}

const loadApiKeys = async () => {
  try {
    const { get } = await import('@/services/api')
    const res = await get('/api-keys')
    apiKeys.value = (res.data?.items || res.items || []).filter(k => k.status === 'active')
    if (apiKeys.value.length > 0 && !snowflakeForm.value.api_key_id) {
      snowflakeForm.value.api_key_id = apiKeys.value[0].id
    }
  } catch (error) {
    console.error('加载API密钥失败:', error)
  }
}

onMounted(() => {
  loadProject()
  loadGraph()
  loadApiKeys()
})
</script>

<style scoped>
@import '@vue-flow/core/dist/style.css';
@import '@vue-flow/core/dist/theme-default.css';
@import '@vue-flow/controls/dist/style.css';
@import '@vue-flow/minimap/dist/style.css';

.novel-studio {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
}

.studio-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 24px;
  background: #ffffff;
  border-bottom: 1px solid #e4e7ed;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.project-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.project-info h2 {
  margin: 0;
  font-size: 18px;
}

.header-center {
  position: absolute;
  left: 50%;
  transform: translateX(-50%);
}

.header-right {
  display: flex;
  gap: 12px;
}

.progress-section {
  padding: 8px 24px;
  background: #ffffff;
  border-bottom: 1px solid #e4e7ed;
}

.progress-info {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.studio-content {
  flex: 1;
  overflow: hidden;
}

.graph-container {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.graph-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 24px;
  background: #ffffff;
  border-bottom: 1px solid #e4e7ed;
}

.flow-wrapper {
  flex: 1;
  background: #f8f9fa;
}

.story-node {
  background: #ffffff;
  border: 2px solid #dcdfe6;
  border-radius: 8px;
  padding: 12px;
  min-width: 200px;
  max-width: 280px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}

.story-node.chapter { border-color: #409eff; }
.story-node.scene { border-color: #67c23a; }
.story-node.beat { border-color: #e6a23c; }
.story-node.branch { border-color: #909399; border-style: dashed; }
.story-node.revision_needed { border-color: #f56c6c; }
.story-node.approved { border-color: #67c23a; }

.node-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.node-type {
  font-size: 11px;
  color: #909399;
  text-transform: uppercase;
}

.node-title {
  font-weight: 600;
  font-size: 14px;
  margin-bottom: 6px;
}

.node-summary {
  font-size: 12px;
  color: #606266;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.node-footer {
  display: flex;
  gap: 12px;
  margin-top: 8px;
  font-size: 11px;
  color: #909399;
}

.characters-container,
.settings-container {
  padding: 24px;
  height: 100%;
  overflow-y: auto;
  background: #ffffff;
}

.snowflake-dialog p {
  color: #606266;
  margin-bottom: 20px;
}

.form-tip {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

.form-tip a {
  color: var(--primary-color);
}

.empty-canvas {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-tertiary, #f5f7fa);
}

.empty-actions {
  display: flex;
  gap: 12px;
  margin-top: 16px;
}

.node-summary {
  line-clamp: 2;
}
</style>
