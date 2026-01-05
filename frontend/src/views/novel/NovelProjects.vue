<template>
  <div class="novel-projects">
    <!-- 页面标题 -->
    <div class="page-header">
      <div class="header-left">
        <h1>
          <el-icon><Edit /></el-icon>
          故事炼金术师
        </h1>
        <span class="subtitle">从一句话灵感到百万字小说</span>
      </div>
      <el-button type="primary" @click="showCreateDialog = true">
        <el-icon><Plus /></el-icon>
        新建小说
      </el-button>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-cards">
      <el-card shadow="hover" class="stat-card">
        <div class="stat-icon draft"><el-icon><Document /></el-icon></div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.draft }}</div>
          <div class="stat-label">草稿中</div>
        </div>
      </el-card>
      <el-card shadow="hover" class="stat-card">
        <div class="stat-icon writing"><el-icon><EditPen /></el-icon></div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.writing }}</div>
          <div class="stat-label">写作中</div>
        </div>
      </el-card>
      <el-card shadow="hover" class="stat-card">
        <div class="stat-icon completed"><el-icon><CircleCheck /></el-icon></div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.completed }}</div>
          <div class="stat-label">已完成</div>
        </div>
      </el-card>
      <el-card shadow="hover" class="stat-card">
        <div class="stat-icon total"><el-icon><Notebook /></el-icon></div>
        <div class="stat-info">
          <div class="stat-value">{{ novelUtils.formatWordCount(stats.totalWords) }}</div>
          <div class="stat-label">总字数</div>
        </div>
      </el-card>
    </div>

    <!-- 筛选工具栏 -->
    <div class="filter-bar">
      <el-input
        v-model="searchKeyword"
        placeholder="搜索小说标题..."
        prefix-icon="Search"
        clearable
        style="width: 300px"
      />
      <el-select v-model="filterStatus" placeholder="状态筛选" clearable style="width: 150px">
        <el-option label="全部" value="" />
        <el-option label="草稿" value="draft" />
        <el-option label="大纲中" value="outlining" />
        <el-option label="写作中" value="writing" />
        <el-option label="已完成" value="completed" />
      </el-select>
      <el-select v-model="filterGenre" placeholder="类型筛选" clearable style="width: 150px">
        <el-option label="全部" value="" />
        <el-option label="玄幻" value="玄幻" />
        <el-option label="科幻" value="科幻" />
        <el-option label="都市" value="都市" />
        <el-option label="仙侠" value="仙侠" />
        <el-option label="历史" value="历史" />
        <el-option label="悬疑" value="悬疑" />
      </el-select>
    </div>

    <!-- 项目列表 -->
    <div class="projects-grid" v-loading="loading">
      <el-card 
        v-for="project in filteredProjects" 
        :key="project.id" 
        class="project-card"
        shadow="hover"
        @click="openProject(project)"
      >
        <div class="card-header">
          <div class="title-row">
            <h3>{{ project.title }}</h3>
            <el-tag :type="novelUtils.getStatusType(project.status)" size="small">
              {{ novelUtils.getStatusText(project.status) }}
            </el-tag>
          </div>
          <el-tag v-if="project.genre" type="info" size="small" effect="plain">
            {{ project.genre }}
          </el-tag>
        </div>
        
        <p class="premise">{{ project.premise || '暂无梗概' }}</p>
        
        <div class="card-stats">
          <span><el-icon><Document /></el-icon> {{ project.chapter_count || 0 }}章</span>
          <span><el-icon><EditPen /></el-icon> {{ novelUtils.formatWordCount(project.total_words) }}字</span>
          <span v-if="project.avg_chapter_score">
            <el-icon><Star /></el-icon> {{ project.avg_chapter_score.toFixed(1) }}分
          </span>
        </div>

        <div class="progress-bar" v-if="project.target_word_count">
          <el-progress 
            :percentage="Math.min(100, (project.total_words / project.target_word_count) * 100)" 
            :stroke-width="6"
            :show-text="false"
          />
          <span class="progress-text">
            {{ novelUtils.formatWordCount(project.total_words) }} / {{ novelUtils.formatWordCount(project.target_word_count) }}
          </span>
        </div>

        <div class="card-footer">
          <span class="update-time">{{ formatDate(project.updated_at) }}</span>
          <div class="card-actions" @click.stop>
            <el-button text type="primary" size="small" @click="openProject(project)">
              <el-icon><Edit /></el-icon>
            </el-button>
            <el-dropdown trigger="click">
              <el-button text size="small">
                <el-icon><MoreFilled /></el-icon>
              </el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item @click="exportToStudio(project)">
                    <el-icon><VideoCamera /></el-icon> 导出到影视工作室
                  </el-dropdown-item>
                  <el-dropdown-item divided @click="confirmDelete(project)">
                    <el-icon><Delete /></el-icon> 删除
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </div>
      </el-card>

      <!-- 空状态 -->
      <el-empty v-if="!loading && filteredProjects.length === 0" description="还没有小说项目">
        <el-button type="primary" @click="showCreateDialog = true">创建第一个小说</el-button>
      </el-empty>
    </div>

    <!-- 创建小说对话框 -->
    <el-dialog v-model="showCreateDialog" title="创建新小说" width="600px">
      <el-form :model="createForm" :rules="createRules" ref="createFormRef" label-width="100px">
        <el-form-item label="小说标题" prop="title">
          <el-input v-model="createForm.title" placeholder="给你的小说起个名字" />
        </el-form-item>
        
        <el-form-item label="一句话梗概" prop="premise">
          <el-input 
            v-model="createForm.premise" 
            type="textarea" 
            :rows="3"
            placeholder="用一句话描述你的故事核心，例如：一个失忆的少年发现自己是拯救世界的关键"
          />
        </el-form-item>

        <el-form-item label="类型">
          <el-select v-model="createForm.genre" placeholder="选择小说类型">
            <el-option label="玄幻" value="玄幻" />
            <el-option label="科幻" value="科幻" />
            <el-option label="都市" value="都市" />
            <el-option label="仙侠" value="仙侠" />
            <el-option label="历史" value="历史" />
            <el-option label="悬疑" value="悬疑" />
            <el-option label="言情" value="言情" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>

        <el-form-item label="目标字数">
          <el-slider 
            v-model="createForm.target_word_count" 
            :min="50000" 
            :max="2000000" 
            :step="10000"
            :format-tooltip="val => novelUtils.formatWordCount(val)"
          />
          <span class="word-count-display">{{ novelUtils.formatWordCount(createForm.target_word_count) }}</span>
        </el-form-item>

        <el-form-item label="故事结构">
          <el-radio-group v-model="createForm.structure_type">
            <el-radio value="three_act">三幕式</el-radio>
            <el-radio value="hero_journey">英雄之旅</el-radio>
            <el-radio value="custom">自定义</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="handleCreate" :loading="creating">
          创建并开始创作
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Edit, Plus, Document, EditPen, CircleCheck, Notebook, Star,
  MoreFilled, Delete, VideoCamera
} from '@element-plus/icons-vue'
import { novelProjectService, novelUtils } from '@/services/novel'

const router = useRouter()

const loading = ref(false)
const creating = ref(false)
const projects = ref([])
const showCreateDialog = ref(false)
const searchKeyword = ref('')
const filterStatus = ref('')
const filterGenre = ref('')
const createFormRef = ref(null)

const stats = computed(() => {
  const result = { draft: 0, writing: 0, completed: 0, totalWords: 0 }
  projects.value.forEach(p => {
    if (p.status === 'draft' || p.status === 'outlining') result.draft++
    else if (p.status === 'writing' || p.status === 'reviewing') result.writing++
    else if (p.status === 'completed') result.completed++
    result.totalWords += p.total_words || 0
  })
  return result
})

const filteredProjects = computed(() => {
  return projects.value.filter(p => {
    if (searchKeyword.value && !p.title.includes(searchKeyword.value)) return false
    if (filterStatus.value && p.status !== filterStatus.value) return false
    if (filterGenre.value && p.genre !== filterGenre.value) return false
    return true
  })
})

const createForm = ref({
  title: '',
  premise: '',
  genre: '玄幻',
  target_word_count: 500000,
  structure_type: 'three_act'
})

const createRules = {
  title: [{ required: true, message: '请输入小说标题', trigger: 'blur' }]
}

const loadProjects = async () => {
  loading.value = true
  try {
    const res = await novelProjectService.getProjects()
    projects.value = res.data || res
  } catch (error) {
    ElMessage.error('加载项目列表失败')
  } finally {
    loading.value = false
  }
}

const handleCreate = async () => {
  const valid = await createFormRef.value.validate().catch(() => false)
  if (!valid) return

  creating.value = true
  try {
    const res = await novelProjectService.createProject(createForm.value)
    ElMessage.success('创建成功')
    showCreateDialog.value = false
    router.push(`/novel/${res.data?.id || res.id}/studio`)
  } catch (error) {
    ElMessage.error('创建失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    creating.value = false
  }
}

const openProject = (project) => {
  router.push(`/novel/${project.id}/studio`)
}

const exportToStudio = async (project) => {
  try {
    await novelProjectService.exportToStudio(project.id)
    ElMessage.success('导出成功，请前往影视工作室查看')
  } catch (error) {
    ElMessage.error('导出失败')
  }
}

const confirmDelete = async (project) => {
  try {
    await ElMessageBox.confirm(`确定要删除小说《${project.title}》吗？此操作不可恢复。`, '删除确认', {
      type: 'warning'
    })
    await novelProjectService.deleteProject(project.id)
    ElMessage.success('删除成功')
    loadProjects()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleDateString('zh-CN')
}

onMounted(() => {
  loadProjects()
})
</script>

<style scoped>
.novel-projects {
  padding: 24px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.header-left h1 {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: 24px;
}

.subtitle {
  color: #909399;
  font-size: 14px;
  margin-left: 12px;
}

.stats-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 16px;
}

.stat-card :deep(.el-card__body) {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.stat-icon.draft { background: #ecf5ff; color: #409eff; }
.stat-icon.writing { background: #fdf6ec; color: #e6a23c; }
.stat-icon.completed { background: #f0f9eb; color: #67c23a; }
.stat-icon.total { background: #f4f4f5; color: #909399; }

.stat-value {
  font-size: 24px;
  font-weight: 600;
}

.stat-label {
  color: #909399;
  font-size: 14px;
}

.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
}

.projects-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 20px;
}

.project-card {
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.project-card:hover {
  transform: translateY(-4px);
}

.card-header {
  margin-bottom: 12px;
}

.title-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.title-row h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
}

.premise {
  color: #606266;
  font-size: 14px;
  line-height: 1.6;
  margin: 0 0 12px 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.card-stats {
  display: flex;
  gap: 16px;
  color: #909399;
  font-size: 13px;
  margin-bottom: 12px;
}

.card-stats span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.progress-bar {
  margin-bottom: 12px;
}

.progress-text {
  font-size: 12px;
  color: #909399;
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 12px;
  border-top: 1px solid #ebeef5;
}

.update-time {
  color: #c0c4cc;
  font-size: 12px;
}

.card-actions {
  display: flex;
  gap: 4px;
}

.word-count-display {
  margin-left: 12px;
  color: #409eff;
  font-weight: 500;
}
</style>
