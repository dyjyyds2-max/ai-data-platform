// 当前状态
let currentDatasetId = null;
let currentGraphId = null;
let selectedFile = null;

// 页面切换
function switchPage(page) {
    document.querySelectorAll('.menu-item').forEach(item => item.classList.remove('active'));
    event.target.classList.add('active');

    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));

    switch(page) {
        case 'analysis':
            document.getElementById('analysisPage').classList.add('active');
            break;
        case 'knowledge':
            document.getElementById('knowledgePage').classList.add('active');
            loadColumns();
            break;
        case 'qa':
            document.getElementById('qaPage').classList.add('active');
            break;
    }
}

// 文件选择
document.getElementById('fileInput').addEventListener('change', function(e) {
    selectedFile = e.target.files[0];
    if (selectedFile) {
        document.getElementById('uploadBox').style.display = 'none';
        document.getElementById('uploadForm').style.display = 'block';
        document.getElementById('datasetName').value = selectedFile.name.replace(/\.[^/.]+$/, '');
    }
});

// 上传文件
async function uploadFile() {
    const name = document.getElementById('datasetName').value.trim();
    if (!name || !selectedFile) {
        alert('请输入数据集名称');
        return;
    }

    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('name', name);

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
        const data = await response.json();

        if (data.success) {
            currentDatasetId = data.dataset_id;
            showPreview(data.preview);
            document.getElementById('datasetSection').style.display = 'block';
            document.getElementById('analyzeSection').style.display = 'block';
        } else {
            alert('上传失败：' + (data.detail || '未知错误'));
        }
    } catch (error) {
        alert('上传失败：' + error.message);
    }
}

// 显示数据预览
function showPreview(preview) {
    const container = document.getElementById('previewTable');
    let html = '<table><thead><tr>';

    preview.columns.forEach(col => {
        html += `<th>${col}</th>`;
    });
    html += '</tr></thead><tbody>';

    preview.head.forEach(row => {
        html += '<tr>';
        preview.columns.forEach(col => {
            html += `<td>${row[col] ?? ''}</td>`;
        });
        html += '</tr>';
    });

    html += '</tbody></table>';
    html += `<p class="table-info">共 ${preview.shape[0]} 行 x ${preview.shape[1]} 列</p>`;

    container.innerHTML = html;
}

// 分析数据
async function analyzeData() {
    const question = document.getElementById('analyzeQuestion').value.trim();
    if (!question) {
        alert('请输入分析问题');
        return;
    }

    const formData = new FormData();
    formData.append('dataset_id', currentDatasetId);
    formData.append('question', question);

    try {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            body: formData
        });
        const data = await response.json();

        if (data.success) {
            showAnalysisResult(data);
        } else {
            alert('分析失败：' + (data.error || '未知错误'));
        }
    } catch (error) {
        alert('分析失败：' + error.message);
    }
}

// 显示分析结果
function showAnalysisResult(data) {
    const resultDiv = document.getElementById('analysisResult');
    const contentDiv = document.getElementById('resultContent');
    const chartDiv = document.getElementById('chartContainer');

    resultDiv.style.display = 'block';

    // 显示结果数据
    if (data.data) {
        contentDiv.innerHTML = '<pre>' + JSON.stringify(data.data, null, 2) + '</pre>';
    }

    // 显示图表
    if (data.chart) {
        chartDiv.style.display = 'block';
        const chart = echarts.init(chartDiv);

        const option = {
            title: { text: data.chart.title || '分析图表' },
            tooltip: {},
            xAxis: data.chart.options?.xAxis || {},
            yAxis: data.chart.options?.yAxis || {},
            series: data.chart.options?.series || []
        };

        chart.setOption(option);
    } else {
        chartDiv.style.display = 'none';
    }
}

// 加载列选择
async function loadColumns() {
    if (!currentDatasetId) {
        // 尝试加载最近的数据集
        try {
            const response = await fetch('/api/datasets');
            const data = await response.json();
            if (data.datasets && data.datasets.length > 0) {
                currentDatasetId = data.datasets[0].id;
            }
        } catch (error) {
            console.error('加载数据集失败');
        }
    }

    if (!currentDatasetId) {
        document.getElementById('columnCheckboxes').innerHTML = '<p class="hint">请先上传数据</p>';
        return;
    }

    try {
        const response = await fetch(`/api/datasets/${currentDatasetId}`);
        const data = await response.json();

        if (data.preview) {
            const container = document.getElementById('columnCheckboxes');
            let html = '';
            data.preview.columns.forEach(col => {
                html += `
                    <label class="checkbox-label">
                        <input type="checkbox" value="${col}"> ${col}
                    </label>
                `;
            });
            container.innerHTML = html;
        }
    } catch (error) {
        console.error('加载列信息失败');
    }
}

// 抽取知识图谱
async function extractKnowledge() {
    const checkboxes = document.querySelectorAll('#columnCheckboxes input:checked');
    const columns = Array.from(checkboxes).map(cb => cb.value);

    if (columns.length === 0) {
        alert('请选择至少一列');
        return;
    }

    const formData = new FormData();
    formData.append('dataset_id', currentDatasetId);
    formData.append('text_columns', columns.join(','));

    try {
        const response = await fetch('/api/kg/extract', {
            method: 'POST',
            body: formData
        });
        const data = await response.json();

        if (data.success) {
            currentGraphId = data.graph_id;
            showKnowledgeGraph(data);
        } else {
            alert('抽取失败：' + (data.error || '未知错误'));
        }
    } catch (error) {
        alert('抽取失败：' + error.message);
    }
}

// 显示知识图谱
function showKnowledgeGraph(data) {
    const graphSection = document.getElementById('kgGraphSection');
    const statsDiv = document.getElementById('graphStats');
    const container = document.getElementById('graphContainer');

    graphSection.style.display = 'block';

    statsDiv.innerHTML = `
        <span>节点数：${data.node_count}</span>
        <span>边数：${data.edge_count}</span>
    `;

    // 使用 ECharts 显示图谱
    const chart = echarts.init(container);

    const nodes = data.entities.map(e => ({
        name: e.name,
        category: e.type,
        symbolSize: 50
    }));

    const links = data.relations.map(r => ({
        source: r.source,
        target: r.target,
        label: { show: true, formatter: r.relation }
    }));

    const categories = [...new Set(data.entities.map(e => e.type))].map(type => ({ name: type }));

    const option = {
        title: { text: '知识图谱', left: 'center' },
        tooltip: {},
        legend: { data: categories.map(c => c.name) },
        series: [{
            type: 'graph',
            layout: 'force',
            data: nodes,
            links: links,
            categories: categories,
            roam: true,
            force: {
                repulsion: 200,
                edgeLength: [80, 200]
            },
            label: { show: true, fontSize: 12 },
            lineStyle: { curveness: 0.3 }
        }]
    };

    chart.setOption(option);
}

// 智能问答
async function askQuestion() {
    const input = document.getElementById('qaInput');
    const question = input.value.trim();

    if (!question) return;

    if (!currentGraphId) {
        addQAMessage('请先在"知识图谱"页面抽取知识', 'bot');
        return;
    }

    addQAMessage(question, 'user');
    input.value = '';

    const formData = new FormData();
    formData.append('question', question);
    formData.append('graph_id', currentGraphId);

    try {
        const response = await fetch('/api/kg/query', {
            method: 'POST',
            body: formData
        });
        const data = await response.json();

        if (data.success) {
            addQAMessage(data.answer, 'bot');
        } else {
            addQAMessage('回答失败：' + (data.error || '未知错误'), 'bot');
        }
    } catch (error) {
        addQAMessage('网络错误，请稍后重试', 'bot');
    }
}

function addQAMessage(content, type) {
    const messages = document.getElementById('qaMessages');
    const div = document.createElement('div');
    div.className = `message ${type}`;
    const avatar = type === 'user' ? '我' : 'AI';
    div.innerHTML = `
        <div class="avatar">${avatar}</div>
        <div class="content">${content}</div>
    `;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
}

function handleQAKeyPress(event) {
    if (event.key === 'Enter') {
        askQuestion();
    }
}

// 拖拽上传
const uploadBox = document.getElementById('uploadBox');
uploadBox.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadBox.classList.add('dragover');
});
uploadBox.addEventListener('dragleave', () => {
    uploadBox.classList.remove('dragover');
});
uploadBox.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadBox.classList.remove('dragover');
    selectedFile = e.dataTransfer.files[0];
    if (selectedFile) {
        uploadBox.style.display = 'none';
        document.getElementById('uploadForm').style.display = 'block';
        document.getElementById('datasetName').value = selectedFile.name.replace(/\.[^/.]+$/, '');
    }
});
