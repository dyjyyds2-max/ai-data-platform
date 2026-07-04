import dashscope
import json
from typing import Dict, Any, List
from ..config import settings
from ..services.graph_store import graph_store


class QAAgent:
    """图谱问答 Agent"""

    def __init__(self):
        dashscope.api_key = settings.DASHSCOPE_API_KEY

    async def answer(self, question: str, graph_id: int) -> Dict[str, Any]:
        """基于知识图谱回答问题"""
        # 获取图谱数据
        graph_data = graph_store.get_graph_data(graph_id)
        if not graph_data:
            return {"success": False, "error": "知识图谱不存在"}

        # 构建图谱上下文
        context = self._build_context(graph_data)

        # 构建提示词
        prompt = f"""你是一个知识图谱问答助手。根据提供的知识图谱信息回答用户的问题。

知识图谱信息：
{context}

用户问题：{question}

要求：
1. 基于知识图谱中的信息回答问题
2. 如果图谱中没有相关信息，说明无法回答
3. 回答要准确、简洁
4. 如果可能，引用具体的实体和关系

回答："""

        try:
            response = dashscope.Generation.call(
                model="qwen-turbo",
                messages=[
                    {"role": "system", "content": "你是一个知识图谱问答助手。"},
                    {"role": "user", "content": prompt}
                ],
                result_format="message"
            )

            if response.status_code == 200:
                answer = response.output.choices[0].message.content

                # 搜索相关节点
                relevant_nodes = graph_store.search_nodes(graph_id, question)

                return {
                    "success": True,
                    "answer": answer,
                    "relevant_nodes": relevant_nodes[:5],
                    "graph_stats": graph_data.get("stats", {})
                }
            else:
                return {"success": False, "error": f"LLM 调用失败: {response.message}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _build_context(self, graph_data: Dict[str, Any]) -> str:
        """构建图谱上下文"""
        lines = []

        # 添加节点信息
        lines.append("实体列表：")
        for node in graph_data.get("nodes", []):
            lines.append(f"- {node['name']}（{node['type']}）：{node.get('description', '')}")

        # 添加边信息
        lines.append("\n关系列表：")
        for edge in graph_data.get("edges", []):
            lines.append(f"- {edge['from']} → {edge['to']}：{edge['label']}（{edge.get('description', '')}）")

        return "\n".join(lines)


# 全局实例
qa_agent = QAAgent()
