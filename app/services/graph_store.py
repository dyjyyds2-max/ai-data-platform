import networkx as nx
from typing import List, Dict, Any, Optional
from pyvis.network import Network
import json


class GraphStore:
    """图谱存储服务"""

    def __init__(self):
        self.graphs: Dict[int, nx.Graph] = {}

    def create_graph(self, graph_id: int, nodes: List[Dict], edges: List[Dict]) -> nx.Graph:
        """创建图谱"""
        G = nx.Graph()

        # 添加节点
        for node in nodes:
            G.add_node(
                node["name"],
                type=node.get("type", "未知"),
                description=node.get("description", "")
            )

        # 添加边
        for edge in edges:
            if edge["source"] in G and edge["target"] in G:
                G.add_edge(
                    edge["source"],
                    edge["target"],
                    relation=edge.get("relation", "相关"),
                    description=edge.get("description", "")
                )

        self.graphs[graph_id] = G
        return G

    def get_graph(self, graph_id: int) -> Optional[nx.Graph]:
        """获取图谱"""
        return self.graphs.get(graph_id)

    def get_graph_data(self, graph_id: int) -> Optional[Dict[str, Any]]:
        """获取图谱数据（用于前端展示）"""
        G = self.graphs.get(graph_id)
        if not G:
            return None

        nodes = []
        for node in G.nodes(data=True):
            nodes.append({
                "id": node[0],
                "label": node[0],
                "type": node[1].get("type", "未知"),
                "description": node[1].get("description", "")
            })

        edges = []
        for edge in G.edges(data=True):
            edges.append({
                "from": edge[0],
                "to": edge[1],
                "label": edge[2].get("relation", "相关"),
                "description": edge[2].get("description", "")
            })

        return {
            "nodes": nodes,
            "edges": edges,
            "stats": {
                "node_count": G.number_of_nodes(),
                "edge_count": G.number_of_edges(),
                "density": nx.density(G) if G.number_of_nodes() > 0 else 0
            }
        }

    def generate_pyvis_html(self, graph_id: int) -> Optional[str]:
        """生成 Pyvis 可视化 HTML"""
        G = self.graphs.get(graph_id)
        if not G:
            return None

        net = Network(height="500px", width="100%", bgcolor="#ffffff", font_color="#333")
        net.from_nx(G)

        # 设置节点颜色
        color_map = {
            "人物": "#ff6b6b",
            "组织": "#4ecdc4",
            "产品": "#45b7d1",
            "地点": "#96ceb4",
            "时间": "#ffeaa7",
            "事件": "#dda0dd",
            "概念": "#98d8c8"
        }

        for node in net.nodes:
            node_type = G.nodes.get(node["label"], {}).get("type", "未知")
            node["color"] = color_map.get(node_type, "#999999")

        # 生成 HTML
        html = net.generate_html()
        return html

    def search_nodes(self, graph_id: int, query: str) -> List[Dict]:
        """搜索节点"""
        G = self.graphs.get(graph_id)
        if not G:
            return []

        results = []
        query_lower = query.lower()

        for node, data in G.nodes(data=True):
            if query_lower in node.lower() or query_lower in data.get("description", "").lower():
                results.append({
                    "name": node,
                    "type": data.get("type", "未知"),
                    "description": data.get("description", "")
                })

        return results

    def get_neighbors(self, graph_id: int, node_name: str) -> Dict[str, Any]:
        """获取节点的邻居"""
        G = self.graphs.get(graph_id)
        if not G or node_name not in G:
            return {"neighbors": []}

        neighbors = []
        for neighbor in G.neighbors(node_name):
            edge_data = G.edges[node_name, neighbor]
            neighbors.append({
                "name": neighbor,
                "relation": edge_data.get("relation", "相关"),
                "type": G.nodes[neighbor].get("type", "未知")
            })

        return {"neighbors": neighbors}


# 全局实例
graph_store = GraphStore()
