import json
import dashscope
import pandas as pd
from typing import Dict, Any
from ..config import settings


class DataAnalyzer:
    """数据分析 Agent"""

    def __init__(self):
        dashscope.api_key = settings.DASHSCOPE_API_KEY

    async def analyze(self, df: pd.DataFrame, question: str) -> Dict[str, Any]:
        """分析数据并返回结果"""
        # 获取数据信息
        columns = list(df.columns)
        dtypes = {col: str(dtype) for col, dtype in df.dtypes.items()}
        head = df.head(3).to_dict(orient="records")
        shape = df.shape

        # 构建提示词
        prompt = f"""你是一个数据分析师。根据用户的问题和数据结构，生成 Python Pandas 分析代码。

数据信息：
- 列名：{columns}
- 数据类型：{json.dumps(dtypes, ensure_ascii=False)}
- 数据形状：{shape[0]} 行 x {shape[1]} 列
- 示例数据：{json.dumps(head, ensure_ascii=False, default=str)}

用户问题：{question}

要求：
1. 只生成可执行的 Python 代码，不要其他内容
2. 使用 Pandas 进行数据处理
3. 将分析结果赋值给变量 result（字典或列表格式）
4. 如果需要图表，将 ECharts 配置赋值给变量 chart
5. 代码中不要使用 print()，直接赋值给变量

示例：
result = {{"总销售额": df["销售额"].sum(), "平均销售额": df["销售额"].mean()}}
chart = {{"type": "bar", "data": {{"x": ["A", "B"], "y": [100, 200]}}}}

只返回代码，不要其他内容。"""

        try:
            response = dashscope.Generation.call(
                model="qwen-turbo",
                messages=[
                    {"role": "system", "content": "你是一个 Python 数据分析专家。只返回可执行的 Python 代码。"},
                    {"role": "user", "content": prompt}
                ],
                result_format="message"
            )

            if response.status_code == 200:
                code = response.output.choices[0].message.content
                code = code.strip()
                if code.startswith("```"):
                    code = code.split("```")[1]
                    if code.startswith("python"):
                        code = code[7:]

                # 执行代码
                result = self._execute_code(code, df)
                return result
            else:
                return {"success": False, "error": f"LLM 调用失败: {response.message}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _execute_code(self, code: str, df: pd.DataFrame) -> Dict[str, Any]:
        """执行分析代码"""
        local_vars = {"df": df, "pd": pd, "json": json}
        result = {"success": True}

        try:
            exec(code, {}, local_vars)

            if "result" in local_vars:
                result["data"] = local_vars["result"]
            if "chart" in local_vars:
                result["chart"] = local_vars["chart"]

            return result
        except Exception as e:
            return {"success": False, "error": f"代码执行错误: {str(e)}"}


# 全局实例
data_analyzer = DataAnalyzer()
