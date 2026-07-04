import pandas as pd
from typing import Dict, Any, List, Optional
from pathlib import Path


class DataProcessor:
    """数据处理服务"""

    @staticmethod
    def load_file(file_path: str) -> pd.DataFrame:
        """加载 CSV 或 Excel 文件"""
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".csv":
            return pd.read_csv(file_path, encoding="utf-8")
        elif suffix in [".xlsx", ".xls"]:
            return pd.read_excel(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {suffix}")

    @staticmethod
    def get_preview(df: pd.DataFrame, rows: int = 5) -> Dict[str, Any]:
        """获取数据预览"""
        return {
            "columns": list(df.columns),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "shape": list(df.shape),
            "head": df.head(rows).to_dict(orient="records"),
            "describe": df.describe().to_dict() if df.select_dtypes(include=["number"]).shape[1] > 0 else {}
        }

    @staticmethod
    def execute_analysis_code(code: str, df: pd.DataFrame) -> Dict[str, Any]:
        """执行分析代码"""
        local_vars = {"df": df, "pd": pd}
        result = {}

        try:
            exec(code, {}, local_vars)

            # 获取结果变量
            if "result" in local_vars:
                result["data"] = local_vars["result"]
            if "chart" in local_vars:
                result["chart"] = local_vars["chart"]

            result["success"] = True
        except Exception as e:
            result["success"] = False
            result["error"] = str(e)

        return result

    @staticmethod
    def get_column_stats(df: pd.DataFrame, column: str) -> Dict[str, Any]:
        """获取单列统计信息"""
        if column not in df.columns:
            return {"error": f"列 {column} 不存在"}

        col = df[column]
        stats = {
            "name": column,
            "dtype": str(col.dtype),
            "count": int(col.count()),
            "null_count": int(col.isnull().sum()),
        }

        if col.dtype in ["int64", "float64"]:
            stats.update({
                "mean": float(col.mean()) if not col.empty else 0,
                "std": float(col.std()) if not col.empty else 0,
                "min": float(col.min()) if not col.empty else 0,
                "max": float(col.max()) if not col.empty else 0,
                "median": float(col.median()) if not col.empty else 0,
            })
        else:
            value_counts = col.value_counts().head(10)
            stats["top_values"] = value_counts.to_dict()

        return stats

    @staticmethod
    def get_correlation(df: pd.DataFrame) -> Optional[Dict]:
        """获取数值列相关性矩阵"""
        numeric_df = df.select_dtypes(include=["number"])
        if numeric_df.shape[1] < 2:
            return None

        corr = numeric_df.corr()
        return {
            "columns": list(corr.columns),
            "matrix": corr.values.tolist()
        }


# 全局实例
data_processor = DataProcessor()
