/**
 * StoryAlchemist 小说创作系统 API 服务
 */

import { get, post, put, del, patch } from './api'

/**
 * 小说项目服务
 */
export const novelProjectService = {
  /**
   * 获取小说项目列表
   */
  async getProjects(params = {}) {
    return await get('/novel/projects', { params })
  },

  /**
   * 获取项目详情
   */
  async getProject(projectId) {
    return await get(`/novel/projects/${projectId}`)
  },

  /**
   * 创建新项目
   */
  async createProject(data) {
    return await post('/novel/projects', data)
  },

  /**
   * 更新项目
   */
  async updateProject(projectId, data) {
    return await patch(`/novel/projects/${projectId}`, data)
  },

  /**
   * 删除项目
   */
  async deleteProject(projectId) {
    return await del(`/novel/projects/${projectId}`)
  },

  /**
   * 获取项目进度
   */
  async getProgress(projectId) {
    return await get(`/novel/projects/${projectId}/progress`)
  },

  /**
   * 获取项目节点图 (Vue Flow格式)
   */
  async getGraph(projectId) {
    return await get(`/novel/projects/${projectId}/graph`)
  },

  /**
   * 雪花算法扩展
   */
  async snowflakeExpand(projectId, data) {
    return await post(`/novel/projects/${projectId}/snowflake-expand`, data)
  },

  /**
   * 从模板创建结构
   */
  async createStructure(projectId, data) {
    return await post(`/novel/projects/${projectId}/create-structure`, data)
  },

  /**
   * 导出到Movie Studio
   */
  async exportToStudio(projectId) {
    return await post(`/novel/projects/${projectId}/export-to-studio`)
  }
}

/**
 * 故事节点服务
 */
export const storyNodeService = {
  /**
   * 创建节点
   */
  async createNode(data) {
    return await post('/novel/nodes', data)
  },

  /**
   * 获取节点详情
   */
  async getNode(nodeId) {
    return await get(`/novel/nodes/${nodeId}`)
  },

  /**
   * 更新节点
   */
  async updateNode(nodeId, data) {
    return await patch(`/novel/nodes/${nodeId}`, data)
  },

  /**
   * 删除节点
   */
  async deleteNode(nodeId) {
    return await del(`/novel/nodes/${nodeId}`)
  },

  /**
   * 批量更新节点位置
   */
  async batchUpdatePositions(updates) {
    return await post('/novel/nodes/batch-positions', { updates })
  },

  /**
   * 创建节点连接
   */
  async createConnection(data) {
    return await post('/novel/connections', data)
  },

  /**
   * 删除节点连接
   */
  async deleteConnection(connectionId) {
    return await del(`/novel/connections/${connectionId}`)
  },

  /**
   * 创建分支
   */
  async createBranch(nodeId, branchCount = 2) {
    return await post(`/novel/nodes/${nodeId}/branch`, { branch_count: branchCount })
  },

  /**
   * 选择分支
   */
  async selectBranch(nodeId) {
    return await post(`/novel/nodes/${nodeId}/select-branch`)
  },

  /**
   * 获取节点链
   */
  async getNodeChain(nodeId, direction = 'forward') {
    return await get(`/novel/nodes/${nodeId}/chain`, { params: { direction } })
  },

  /**
   * AI生成节点内容
   */
  async generateNodeContent(nodeId, data = {}) {
    return await post(`/novel/nodes/${nodeId}/generate`, data)
  },

  /**
   * AI评审节点
   */
  async critiqueNode(nodeId, data = {}) {
    return await post(`/novel/nodes/${nodeId}/critique`, data)
  },

  /**
   * 获取修改建议
   */
  async getSuggestions(nodeId) {
    return await get(`/novel/nodes/${nodeId}/suggestions`)
  }
}

/**
 * 角色智能体服务
 */
export const characterService = {
  /**
   * 获取项目角色列表
   */
  async getCharacters(projectId, role = null) {
    const params = role ? { role } : {}
    return await get(`/novel/characters/project/${projectId}`, { params })
  },

  /**
   * 创建角色
   */
  async createCharacter(data) {
    return await post('/novel/characters', data)
  },

  /**
   * 获取角色详情
   */
  async getCharacter(characterId) {
    return await get(`/novel/characters/${characterId}`)
  },

  /**
   * 更新角色
   */
  async updateCharacter(characterId, data) {
    return await patch(`/novel/characters/${characterId}`, data)
  },

  /**
   * 删除角色
   */
  async deleteCharacter(characterId) {
    return await del(`/novel/characters/${characterId}`)
  },

  /**
   * 获取角色完整档案
   */
  async getFullProfile(characterId) {
    return await get(`/novel/characters/${characterId}/full-profile`)
  },

  /**
   * 更新角色状态
   */
  async updateState(characterId, stateUpdate) {
    return await post(`/novel/characters/${characterId}/update-state`, { state_update: stateUpdate })
  },

  /**
   * 添加角色记忆
   */
  async addMemory(characterId, memory, memoryType = 'short_term') {
    return await post(`/novel/characters/${characterId}/add-memory`, { memory, memory_type: memoryType })
  }
}

/**
 * 小说状态工具
 */
export const novelUtils = {
  getStatusText(status) {
    const statusMap = {
      'draft': '草稿',
      'outlining': '大纲中',
      'writing': '写作中',
      'reviewing': '审核中',
      'completed': '已完成',
      'archived': '已归档'
    }
    return statusMap[status] || status
  },

  getStatusType(status) {
    const typeMap = {
      'draft': 'info',
      'outlining': 'warning',
      'writing': 'primary',
      'reviewing': 'warning',
      'completed': 'success',
      'archived': 'info'
    }
    return typeMap[status] || 'info'
  },

  getNodeStatusText(status) {
    const statusMap = {
      'empty': '空白',
      'outlined': '已大纲',
      'draft': '草稿',
      'simulating': '演练中',
      'reviewing': '审核中',
      'revision_needed': '需修改',
      'approved': '已通过',
      'final': '定稿'
    }
    return statusMap[status] || status
  },

  getNodeStatusType(status) {
    const typeMap = {
      'empty': 'info',
      'outlined': 'primary',
      'draft': 'warning',
      'simulating': 'warning',
      'reviewing': 'warning',
      'revision_needed': 'danger',
      'approved': 'success',
      'final': 'success'
    }
    return typeMap[status] || 'info'
  },

  getRoleText(role) {
    const roleMap = {
      'protagonist': '主角',
      'antagonist': '反派',
      'supporting': '配角',
      'mentor': '导师',
      'love_interest': '爱情线'
    }
    return roleMap[role] || role
  },

  getRoleColor(role) {
    const colorMap = {
      'protagonist': '#409EFF',
      'antagonist': '#F56C6C',
      'supporting': '#909399',
      'mentor': '#67C23A',
      'love_interest': '#E6A23C'
    }
    return colorMap[role] || '#909399'
  },

  formatWordCount(count) {
    if (!count) return '0'
    if (count >= 10000) {
      return (count / 10000).toFixed(1) + '万'
    }
    return count.toLocaleString()
  }
}

export default {
  novelProjectService,
  storyNodeService,
  characterService,
  novelUtils
}
