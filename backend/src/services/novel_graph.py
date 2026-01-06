"""
StoryGraphService - 故事节点流控制器

遵循原项目架构: 直接在 services/ 下
"""

import logging
from typing import List, Optional, Dict, Any
from uuid import UUID

from sqlalchemy import select, and_, or_, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.novel import (
    StoryNode, NodeType, NodeStatus, NodeConnection, NovelProject
)

logger = logging.getLogger(__name__)


class StoryGraphService:
    """故事节点流控制器"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_node(
        self,
        project_id: UUID,
        node_type: str,
        title: Optional[str] = None,
        content_summary: Optional[str] = None,
        order_index: int = 0,
        position_x: float = 0,
        position_y: float = 0,
        parent_node_ids: Optional[List[UUID]] = None,
        **kwargs
    ) -> StoryNode:
        """创建新节点"""
        node_type_enum = NodeType(node_type) if isinstance(node_type, str) else node_type
        node = StoryNode(
            project_id=project_id,
            node_type=node_type_enum,
            title=title,
            content_summary=content_summary,
            order_index=order_index,
            position_x=position_x,
            position_y=position_y,
            parent_node_ids=parent_node_ids,
            status=NodeStatus.EMPTY,
            **kwargs
        )
        self.db.add(node)
        await self.db.commit()
        await self.db.refresh(node)
        logger.info(f"Created story node: {node.id} - {node_type}")
        return node

    async def get_node(self, node_id: UUID) -> Optional[StoryNode]:
        """获取单个节点"""
        query = select(StoryNode).where(StoryNode.id == node_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_project_nodes(
        self,
        project_id: UUID,
        node_type: Optional[str] = None,
        status: Optional[str] = None,
        active_only: bool = True,
    ) -> List[StoryNode]:
        """获取项目的所有节点"""
        query = select(StoryNode).where(StoryNode.project_id == project_id)
        
        if node_type:
            query = query.where(StoryNode.node_type == NodeType(node_type))
        if status:
            query = query.where(StoryNode.status == NodeStatus(status))
        if active_only:
            query = query.where(StoryNode.is_active_branch == True)
        
        query = query.order_by(StoryNode.order_index)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update_node(self, node_id: UUID, **kwargs) -> Optional[StoryNode]:
        """更新节点"""
        node = await self.get_node(node_id)
        if not node:
            return None

        allowed_fields = {
            'title', 'content_summary', 'generated_text', 'word_count',
            'characters_involved', 'location', 'time_setting',
            'conflict', 'goal', 'obstacle', 'outcome', 'emotional_beat',
            'foreshadowing_plant', 'foreshadowing_payoff',
            'position_x', 'position_y', 'parent_node_ids',
            'status', 'scores', 'overall_score', 'critique_comments',
            'generation_config', 'prompt_used', 'is_active_branch'
        }

        for key, value in kwargs.items():
            if key in allowed_fields:
                if key == 'status' and isinstance(value, str):
                    value = NodeStatus(value)
                setattr(node, key, value)

        if 'generated_text' in kwargs and kwargs['generated_text']:
            node.word_count = len(kwargs['generated_text'])

        await self.db.commit()
        await self.db.refresh(node)
        return node

    async def delete_node(self, node_id: UUID) -> bool:
        """删除节点及其连接"""
        node = await self.get_node(node_id)
        if not node:
            return False
        
        await self.db.delete(node)
        await self.db.commit()
        logger.info(f"Deleted story node: {node_id}")
        return True

    async def batch_update_positions(self, updates: List[Dict[str, Any]]) -> int:
        """批量更新节点位置"""
        count = 0
        for item in updates:
            node_id = item.get('id')
            if node_id:
                stmt = (
                    update(StoryNode)
                    .where(StoryNode.id == UUID(node_id))
                    .values(
                        position_x=item.get('x', 0),
                        position_y=item.get('y', 0)
                    )
                )
                await self.db.execute(stmt)
                count += 1
        await self.db.commit()
        return count

    async def create_connection(
        self,
        project_id: UUID,
        from_node_id: UUID,
        to_node_id: UUID,
        connection_type: str = "sequence",
        condition: Optional[str] = None,
        label: Optional[str] = None,
    ) -> NodeConnection:
        """创建节点连接"""
        connection = NodeConnection(
            project_id=project_id,
            from_node_id=from_node_id,
            to_node_id=to_node_id,
            connection_type=connection_type,
            condition=condition,
            label=label,
        )
        self.db.add(connection)
        await self.db.commit()
        await self.db.refresh(connection)
        return connection

    async def get_project_connections(self, project_id: UUID) -> List[NodeConnection]:
        """获取项目的所有连接"""
        query = select(NodeConnection).where(NodeConnection.project_id == project_id)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def delete_connection(self, connection_id: UUID) -> bool:
        """删除连接"""
        query = select(NodeConnection).where(NodeConnection.id == connection_id)
        result = await self.db.execute(query)
        connection = result.scalar_one_or_none()
        if not connection:
            return False
        await self.db.delete(connection)
        await self.db.commit()
        return True

    async def get_full_graph(self, project_id: UUID) -> Dict[str, Any]:
        """获取完整的节点图 (Vue Flow格式)"""
        nodes = await self.get_project_nodes(project_id)
        connections = await self.get_project_connections(project_id)

        vue_nodes = []
        for node in nodes:
            vue_nodes.append({
                'id': str(node.id),
                'type': self._get_vue_node_type(node.node_type, node.status),
                'position': {'x': node.position_x, 'y': node.position_y},
                'data': {
                    'label': node.title or f"{node.node_type.value} {node.order_index}",
                    'nodeType': node.node_type.value,
                    'status': node.status.value,
                    'summary': node.content_summary,
                    'content': node.generated_text or '',
                    'wordCount': node.word_count,
                    'score': node.overall_score,
                    'emotionalBeat': node.emotional_beat,
                    'hasContent': bool(node.generated_text),
                }
            })

        vue_edges = []
        for conn in connections:
            vue_edges.append({
                'id': str(conn.id),
                'source': str(conn.from_node_id),
                'target': str(conn.to_node_id),
                'type': conn.connection_type,
                'label': conn.label,
                'animated': conn.animated,
            })

        return {'nodes': vue_nodes, 'edges': vue_edges}

    def _get_vue_node_type(self, node_type: NodeType, status: NodeStatus) -> str:
        """根据节点类型和状态返回Vue Flow节点类型"""
        if status == NodeStatus.REVISION_NEEDED:
            return 'errorNode'
        elif status in (NodeStatus.APPROVED, NodeStatus.FINAL):
            return 'successNode'
        elif status in (NodeStatus.SIMULATING, NodeStatus.REVIEWING):
            return 'processingNode'
        elif node_type == NodeType.BRANCH:
            return 'branchNode'
        elif node_type == NodeType.BEAT:
            return 'beatNode'
        return 'default'

    async def get_node_chain(self, start_node_id: UUID, direction: str = "forward") -> List[StoryNode]:
        """获取节点链"""
        chain = []
        visited = set()
        current_id = start_node_id

        while current_id and current_id not in visited:
            visited.add(current_id)
            node = await self.get_node(current_id)
            if not node:
                break
            chain.append(node)

            if direction == "forward":
                conn_query = select(NodeConnection).where(
                    NodeConnection.from_node_id == current_id
                ).limit(1)
                result = await self.db.execute(conn_query)
                conn = result.scalar_one_or_none()
                current_id = conn.to_node_id if conn else None
            else:
                if node.parent_node_ids and len(node.parent_node_ids) > 0:
                    current_id = node.parent_node_ids[0]
                else:
                    current_id = None

        return chain if direction == "forward" else list(reversed(chain))

    async def create_branch(self, source_node_id: UUID, branch_count: int = 2) -> List[StoryNode]:
        """从节点创建分支"""
        source_node = await self.get_node(source_node_id)
        if not source_node:
            raise ValueError(f"Node {source_node_id} not found")

        branches = []
        base_x = source_node.position_x
        base_y = source_node.position_y + 150

        for i in range(branch_count):
            x_offset = (i - (branch_count - 1) / 2) * 250
            branch_node = await self.create_node(
                project_id=source_node.project_id,
                node_type=source_node.node_type.value,
                title=f"{source_node.title or 'Branch'} - 版本{chr(65 + i)}",
                content_summary=source_node.content_summary,
                order_index=source_node.order_index,
                position_x=base_x + x_offset,
                position_y=base_y,
                parent_node_ids=[source_node_id],
                branch_from_node_id=source_node_id,
                version=i + 1,
            )
            
            await self.create_connection(
                project_id=source_node.project_id,
                from_node_id=source_node_id,
                to_node_id=branch_node.id,
                connection_type="branch",
                label=f"版本 {chr(65 + i)}"
            )
            branches.append(branch_node)

        return branches

    async def select_branch(self, node_id: UUID) -> StoryNode:
        """选择某个分支作为激活分支"""
        node = await self.get_node(node_id)
        if not node or not node.branch_from_node_id:
            raise ValueError("Not a branch node")

        siblings_query = select(StoryNode).where(
            and_(
                StoryNode.branch_from_node_id == node.branch_from_node_id,
                StoryNode.id != node_id
            )
        )
        result = await self.db.execute(siblings_query)
        siblings = result.scalars().all()

        for sibling in siblings:
            sibling.is_active_branch = False

        node.is_active_branch = True
        await self.db.commit()
        await self.db.refresh(node)
        return node

    async def create_structure_from_template(
        self,
        project_id: UUID,
        structure_type: str = "three_act"
    ) -> List[StoryNode]:
        """从预设模板创建故事结构"""
        templates = {
            "three_act": [
                {"type": "act", "title": "第一幕: 建置", "beat": "setup"},
                {"type": "beat", "title": "开场", "beat": "neutral"},
                {"type": "beat", "title": "触发事件", "beat": "rising"},
                {"type": "beat", "title": "第一转折点", "beat": "crisis"},
                {"type": "act", "title": "第二幕: 对抗", "beat": "confrontation"},
                {"type": "beat", "title": "尝试与失败", "beat": "falling"},
                {"type": "beat", "title": "中点", "beat": "turning"},
                {"type": "beat", "title": "坏人逼近", "beat": "rising"},
                {"type": "beat", "title": "一无所有", "beat": "low"},
                {"type": "act", "title": "第三幕: 解决", "beat": "resolution"},
                {"type": "beat", "title": "灵魂黑夜", "beat": "despair"},
                {"type": "beat", "title": "高潮", "beat": "climax"},
                {"type": "beat", "title": "结局", "beat": "resolution"},
            ],
            "hero_journey": [
                {"type": "beat", "title": "平凡世界", "beat": "neutral"},
                {"type": "beat", "title": "冒险召唤", "beat": "rising"},
                {"type": "beat", "title": "拒绝召唤", "beat": "doubt"},
                {"type": "beat", "title": "遇见导师", "beat": "hope"},
                {"type": "beat", "title": "跨越门槛", "beat": "commitment"},
                {"type": "beat", "title": "试炼、伙伴、敌人", "beat": "struggle"},
                {"type": "beat", "title": "进入洞穴最深处", "beat": "tension"},
                {"type": "beat", "title": "严峻考验", "beat": "crisis"},
                {"type": "beat", "title": "获得报酬", "beat": "triumph"},
                {"type": "beat", "title": "返回之路", "beat": "escape"},
                {"type": "beat", "title": "复活", "beat": "climax"},
                {"type": "beat", "title": "携万能药回归", "beat": "resolution"},
            ],
        }

        template = templates.get(structure_type, templates["three_act"])
        created_nodes = []
        prev_node = None
        base_y = 100

        for i, item in enumerate(template):
            node = await self.create_node(
                project_id=project_id,
                node_type=item["type"],
                title=item["title"],
                emotional_beat=item.get("beat"),
                order_index=i,
                position_x=400,
                position_y=base_y + i * 100,
                parent_node_ids=[prev_node.id] if prev_node else None,
            )
            created_nodes.append(node)

            if prev_node:
                await self.create_connection(
                    project_id=project_id,
                    from_node_id=prev_node.id,
                    to_node_id=node.id,
                )
            prev_node = node

        return created_nodes
