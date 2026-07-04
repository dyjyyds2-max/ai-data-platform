from typing import Dict, Any, List, Optional
import pandas as pd


class ChartGenerator:
    """图表生成服务"""

    @staticmethod
    def generate_bar_chart(data: Dict[str, Any], title: str = "") -> Dict[str, Any]:
        """生成柱状图配置"""
        return {
            "type": "bar",
            "title": title,
            "data": data,
            "options": {
                "xAxis": {"type": "category", "data": list(data.keys())},
                "yAxis": {"type": "value"},
                "series": [{"type": "bar", "data": list(data.values())}]
            }
        }

    @staticmethod
    def generate_pie_chart(data: Dict[str, Any], title: str = "") -> Dict[str, Any]:
        """生成饼图配置"""
        pie_data = [{"name": k, "value": v} for k, v in data.items()]
        return {
            "type": "pie",
            "title": title,
            "data": pie_data,
            "options": {
                "series": [{
                    "type": "pie",
                    "radius": "50%",
                    "data": pie_data
                }]
            }
        }

    @staticmethod
    def generate_line_chart(x_data: List, y_data: List, title: str = "") -> Dict[str, Any]:
        """生成折线图配置"""
        return {
            "type": "line",
            "title": title,
            "data": {"x": x_data, "y": y_data},
            "options": {
                "xAxis": {"type": "category", "data": x_data},
                "yAxis": {"type": "value"},
                "series": [{"type": "line", "data": y_data}]
            }
        }

    @staticmethod
    def auto_chart(df: pd.DataFrame, question: str) -> Optional[Dict[str, Any]]:
        """根据数据和问题自动生成图表"""
        # 简单的自动图表生成逻辑
        numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
        categorical_cols = df.select_dtypes(include=["object"]).columns.tolist()

        if not numeric_cols:
            return None

        # 如果有分类列和数值列，生成柱状图
        if categorical_cols and numeric_cols:
            cat_col = categorical_cols[0]
            num_col = numeric_cols[0]

            # 按分类聚合
            if len(df) > 0:
                grouped = df.groupby(cat_col)[num_col].sum().head(10)
                return ChartGenerator.generate_bar_chart(
                    grouped.to_dict(),
                    f"{num_col} by {cat_col}"
                )

        # 如果只有数值列，生成饼图
        if numeric_cols and len(df) > 0:
            col = numeric_cols[0]
            value_counts = df[col].value_counts().head(8)
            return ChartGenerator.generate_pie_chart(
                value_counts.to_dict(),
                f"{col} Distribution"
            )

        return None


# 全局实例
chart_generator = ChartGenerator()
