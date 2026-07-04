import pandas as pd
from typing import List, Dict, Any
from ..services.entity_extractor import entity_extractor
from ..services.graph_store import graph_store


class KGBuilder:
    """知识图谱构建 Agent"""

    def __init__(self):
        self.entity_extractor = entity_extractor
        self.graph_store = graph_store

    async def build_from_dataframe(
        self,
        df: pd.DataFrame,
        text_columns: List[str],
        graph_id: int
    ) -> Dict[str, Any]:
        """从 DataFrame 构建知识图谱"""
        # 提取文本
        texts = []
        for col in text_columns:
            if col in df.columns:
                texts.extend(df[col].astype(str).tolist())

        if not texts:
            return {"success": False, "error": "没有找到可处理的文本列"}

        # 抽取实体
        entities = await self.entity_extractor.extract_entities(texts[:50])  # 限制数量

        if not entities:
            return {"success": False, "error": "未能抽取到实体"}

        # 抽取关系
        relations = await self.entity_extractor.extract_relations(entities)

        # 存储图谱
        nodes = [{"name": e["name"], "type": e.get("type", "未知"), "description": e.get("description", "")} for e in entities]
        edges = [{"source": r["source"], "target": r["target"], "relation": r.get("relation", "相关"), "description": r.get("description", "")} for r in relations]

        self.graph_store.create_graph(graph_id, nodes, edges)

        return {
            "success": True,
            "graph_id": graph_id,
            "node_count": len(nodes),
            "edge_count": len(edges),
            "entities": entities[:20],  # 返回部分实体供预览
            "relations": relations[:20]
        }

    async def build_from_texts(
        self,
        texts: List[str],
        graph_id: int
    ) -> Dict[str, Any]:
        """从文本列表构建知识图谱"""
        # 抽取实体
        entities = await self.entity_extractor.extract_entities(texts)

        if not entities:
            return {"success": False, "error": "未能抽取到实体"}

        # 抽取关系
        relations = await self.entity_extractor.extract_relations(entities)

        # 存储图谱
        nodes = [{"name": e["name"], "type": e.get("type", "未知"), "description": e.get("description", "")} for e in entities]
        edges = [{"source": r["source"], "target": r["target"], "relation": r.get("relation", "相关"), "description": r.get("description", "")} for r in relations]

        self.graph_store.create_graph(graph_id, nodes, edges)

        return {
            "success": True,
            "graph_id": graph_id,
            "node_count": len(nodes),
            "edge_count": len(edges),
            "entities": entities,
            "relations": relations
        }

    def get_graph_data(self, graph_id: int) -> Dict[str, Any]:
        """获取图谱数据"""
        data = self.graph_store.get_graph_data(graph_id)
        if not data:
            return {"success": False, "error": "图谱不存在"}
        return {"success": True, **data}

    def search_in_graph(self, graph_id: int, query: str) -> List[Dict]:
        """在图谱中搜索"""
        return self.graph_store.search_nodes(graph_id, query)


# 全局实例
kg_builder = KGBuilder()
