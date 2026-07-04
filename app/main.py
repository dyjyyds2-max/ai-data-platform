import os
import json
import uuid
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .services.data_processor import data_processor
from .services.graph_store import graph_store
from .services.chart_generator import chart_generator
from .agent.data_analyzer import data_analyzer
from .agent.kg_builder import kg_builder
from .agent.qa_agent import qa_agent
from .models.database import DatasetModel, AnalysisModel, KnowledgeGraphModel

app = FastAPI(title="AI 数据智能平台")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件
static_dir = Path(__file__).parent.parent / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# 上传目录
upload_dir = Path(settings.UPLOAD_DIR)
upload_dir.mkdir(exist_ok=True)


@app.get("/", response_class=HTMLResponse)
async def root():
    """返回主页"""
    index_path = static_dir / "index.html"
    return index_path.read_text(encoding="utf-8")


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...), name: str = Form(...)):
    """上传数据文件"""
    # 检查文件格式
    suffix = Path(file.filename).suffix.lower()
    if suffix not in [".csv", ".xlsx", ".xls"]:
        raise HTTPException(status_code=400, detail="只支持 CSV 和 Excel 文件")

    # 保存文件
    file_id = str(uuid.uuid4())[:8]
    file_path = upload_dir / f"{file_id}{suffix}"
    content = await file.read()
    file_path.write_bytes(content)

    try:
        # 加载数据
        df = data_processor.load_file(str(file_path))
        preview = data_processor.get_preview(df)

        # 保存到数据库
        dataset_id = DatasetModel.create(
            name=name,
            filename=file.filename,
            file_path=str(file_path),
            columns=preview["columns"],
            row_count=preview["shape"][0]
        )

        return {
            "success": True,
            "dataset_id": dataset_id,
            "preview": preview
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/datasets")
async def list_datasets():
    """列出所有数据集"""
    datasets = DatasetModel.list_all()
    return {"datasets": datasets}


@app.get("/api/datasets/{dataset_id}")
async def get_dataset(dataset_id: int):
    """获取数据集详情"""
    dataset = DatasetModel.get(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="数据集不存在")

    # 加载数据并预览
    df = data_processor.load_file(dataset["file_path"])
    preview = data_processor.get_preview(df)

    return {
        "dataset": dataset,
        "preview": preview
    }


@app.post("/api/analyze")
async def analyze_data(dataset_id: int = Form(...), question: str = Form(...)):
    """分析数据"""
    dataset = DatasetModel.get(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="数据集不存在")

    try:
        df = data_processor.load_file(dataset["file_path"])
        result = await data_analyzer.analyze(df, question)

        if result.get("success"):
            # 保存分析历史
            analysis_id = AnalysisModel.create(
                dataset_id=dataset_id,
                question=question,
                result=json.dumps(result.get("data"), ensure_ascii=False, default=str),
                chart_config=json.dumps(result.get("chart"), ensure_ascii=False) if result.get("chart") else None
            )
            result["analysis_id"] = analysis_id

        return result
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.get("/api/analysis/{analysis_id}")
async def get_analysis(analysis_id: int):
    """获取分析结果"""
    analysis = AnalysisModel.get(analysis_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="分析记录不存在")

    return {
        "analysis": analysis,
        "result": json.loads(analysis["result"]) if analysis["result"] else None,
        "chart": json.loads(analysis["chart_config"]) if analysis["chart_config"] else None
    }


@app.post("/api/kg/extract")
async def extract_knowledge(dataset_id: int = Form(...), text_columns: str = Form(...)):
    """抽取知识图谱"""
    dataset = DatasetModel.get(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="数据集不存在")

    columns = [c.strip() for c in text_columns.split(",") if c.strip()]

    try:
        df = data_processor.load_file(dataset["file_path"])
        graph_id = dataset_id  # 使用 dataset_id 作为 graph_id

        result = await kg_builder.build_from_dataframe(df, columns, graph_id)

        if result.get("success"):
            # 保存到数据库
            graph_data = graph_store.get_graph_data(graph_id)
            if graph_data:
                KnowledgeGraphModel.create(
                    dataset_id=dataset_id,
                    name=f"{dataset['name']} 的知识图谱",
                    nodes=graph_data["nodes"],
                    edges=graph_data["edges"]
                )

        return result
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.get("/api/kg/graph/{graph_id}")
async def get_knowledge_graph(graph_id: int):
    """获取知识图谱数据"""
    result = kg_builder.get_graph_data(graph_id)
    return result


@app.get("/api/kg/graph/{graph_id}/html")
async def get_knowledge_graph_html(graph_id: int):
    """获取知识图谱可视化 HTML"""
    html = graph_store.generate_pyvis_html(graph_id)
    if not html:
        raise HTTPException(status_code=404, detail="图谱不存在")
    return HTMLResponse(content=html)


@app.post("/api/kg/query")
async def query_knowledge_graph(question: str = Form(...), graph_id: int = Form(...)):
    """知识图谱问答"""
    result = await qa_agent.answer(question, graph_id)
    return result


@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "service": "AI 数据智能平台"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.HOST, port=settings.PORT)
