import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any


DATABASE_PATH = Path(__file__).parent.parent.parent / "data_platform.db"


def get_db():
    """获取数据库连接"""
    conn = sqlite3.connect(str(DATABASE_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """初始化数据库表"""
    conn = get_db()
    cursor = conn.cursor()

    # 创建数据集表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS datasets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            columns TEXT NOT NULL,
            row_count INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 创建分析历史表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dataset_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            result TEXT,
            chart_config TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (dataset_id) REFERENCES datasets(id)
        )
    """)

    # 创建知识图谱表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_graphs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dataset_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            nodes TEXT NOT NULL,
            edges TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (dataset_id) REFERENCES datasets(id)
        )
    """)

    conn.commit()
    conn.close()


class DatasetModel:
    @staticmethod
    def create(name: str, filename: str, file_path: str, columns: List[str], row_count: int) -> int:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO datasets (name, filename, file_path, columns, row_count) VALUES (?, ?, ?, ?, ?)",
            (name, filename, file_path, json.dumps(columns, ensure_ascii=False), row_count)
        )
        dataset_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return dataset_id

    @staticmethod
    def get(dataset_id: int) -> Optional[Dict]:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM datasets WHERE id = ?", (dataset_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return dict(row)
        return None

    @staticmethod
    def list_all() -> List[Dict]:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM datasets ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]


class AnalysisModel:
    @staticmethod
    def create(dataset_id: int, question: str, result: str = None, chart_config: str = None) -> int:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO analysis_history (dataset_id, question, result, chart_config) VALUES (?, ?, ?, ?)",
            (dataset_id, question, result, chart_config)
        )
        analysis_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return analysis_id

    @staticmethod
    def get(analysis_id: int) -> Optional[Dict]:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM analysis_history WHERE id = ?", (analysis_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return dict(row)
        return None

    @staticmethod
    def list_by_dataset(dataset_id: int) -> List[Dict]:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM analysis_history WHERE dataset_id = ? ORDER BY created_at DESC",
            (dataset_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]


class KnowledgeGraphModel:
    @staticmethod
    def create(dataset_id: int, name: str, nodes: List[Dict], edges: List[Dict]) -> int:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO knowledge_graphs (dataset_id, name, nodes, edges) VALUES (?, ?, ?, ?)",
            (dataset_id, name, json.dumps(nodes, ensure_ascii=False), json.dumps(edges, ensure_ascii=False))
        )
        graph_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return graph_id

    @staticmethod
    def get(graph_id: int) -> Optional[Dict]:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM knowledge_graphs WHERE id = ?", (graph_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            result = dict(row)
            result["nodes"] = json.loads(result["nodes"])
            result["edges"] = json.loads(result["edges"])
            return result
        return None

    @staticmethod
    def list_by_dataset(dataset_id: int) -> List[Dict]:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM knowledge_graphs WHERE dataset_id = ? ORDER BY created_at DESC",
            (dataset_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        results = []
        for row in rows:
            r = dict(row)
            r["nodes"] = json.loads(r["nodes"])
            r["edges"] = json.loads(r["edges"])
            results.append(r)
        return results


# 初始化数据库
init_db()
