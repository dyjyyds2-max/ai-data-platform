import json
import dashscope
from typing import List, Dict, Any
from ..config import settings


class EntityExtractor:
    """实体抽取服务"""

    def __init__(self):
        dashscope.api_key = settings.DASHSCOPE_API_KEY

    async def extract_entities(self, texts: List[str]) -> List[Dict[str, Any]]:
        """从文本列表中抽取实体"""
        all_entities = []
        seen_names = set()

        for text in texts:
            if not text or not isinstance(text, str):
                continue

            entities = await self._extract_from_text(text)
            for entity in entities:
                if entity["name"] not in seen_names:
                    seen_names.add(entity["name"])
                    all_entities.append(entity)

        return all_entities

    async def _extract_from_text(self, text: str) -> List[Dict[str, Any]]:
        """从单个文本中抽取实体"""
        prompt = f"""从以下文本中抽取实体，返回 JSON 格式。

文本：{text}

实体格式：[{{"name": "实体名", "type": "实体类型", "description": "描述"}}]
实体类型：人物、组织、产品、地点、时间、事件、概念

只返回 JSON 数组，不要其他内容。"""

        try:
            response = dashscope.Generation.call(
                model="qwen-turbo",
                messages=[
                    {"role": "system", "content": "你是一个实体抽取专家。"},
                    {"role": "user", "content": prompt}
                ],
                result_format="message"
            )

            if response.status_code == 200:
                content = response.output.choices[0].message.content
                # 尝试解析 JSON
                content = content.strip()
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                return json.loads(content)
            else:
                print(f"LLM 调用失败: {response.code} - {response.message}")
                return []
        except Exception as e:
            print(f"实体抽取错误: {e}")
            return []

    async def extract_relations(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """分析实体之间的关系"""
        if len(entities) < 2:
            return []

        entity_names = [e["name"] for e in entities]
        prompt = f"""分析以下实体之间的关系，返回 JSON 格式。

实体列表：{json.dumps(entity_names, ensure_ascii=False)}

关系格式：[{{"source": "源实体", "target": "目标实体", "relation": "关系类型", "description": "描述"}}]

只返回 JSON 数组，不要其他内容。"""

        try:
            response = dashscope.Generation.call(
                model="qwen-turbo",
                messages=[
                    {"role": "system", "content": "你是一个关系抽取专家。"},
                    {"role": "user", "content": prompt}
                ],
                result_format="message"
            )

            if response.status_code == 200:
                content = response.output.choices[0].message.content
                content = content.strip()
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                return json.loads(content)
            else:
                print(f"LLM 调用失败: {response.code} - {response.message}")
                return []
        except Exception as e:
            print(f"关系抽取错误: {e}")
            return []


# 全局实例
entity_extractor = EntityExtractor()
