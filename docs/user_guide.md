# 处方路径约束求解器 — 用户使用指南

## 目录

- [简介](#简介)
- [安装](#安装)
- [快速开始](#快速开始)
- [Python CLI 使用](#python-cli-使用)
- [TypeScript CLI 使用](#typescript-cli-使用)
- [Web API 服务](#web-api-服务)
- [Web 可视化界面](#web-可视化界面)
- [数据配置](#数据配置)
- [常见问题](#常见问题)

---

## 简介

处方路径约束求解器（Prescription Path CSP）是一个帮助医生在开立处方时避免违规的辅助工具。它将以下约束建模为有限约束条件系统：

- 医保审核规则
- 药物相互作用
- 过敏史
- 医保限价
- 剂量限制
- 途径限制
- 时间窗口

**核心价值**：在开立源头避免拒付，而非事后拦截。

---

## 安装

### 环境要求

- Python 3.8+
- Node.js 16+（用于 CLI 和 API）
- npm 或 yarn

### 安装步骤

```bash
# 1. 克隆项目
git clone <repository-url>
cd prescription-path-csp

# 2. 安装 Python 依赖
pip install ortools>=9.0
pip install -r requirements.txt

# 3. 安装 Node.js CLI 依赖
cd ts-cli
npm install
npm run build
cd ..

# 4. 安装 Node.js API 依赖
cd ts-api
npm install
npm run build
cd ..
```

---

## 快速开始

### 方式一：Python CLI（推荐）

```bash
cd prescription-path-csp
python -m src.cli prescribe --patient-id P001
```

### 方式二：TypeScript CLI

```bash
cd prescription-path-csp/ts-cli
node dist/index.js prescribe --patient-id P001
```

### 方式三：Web API

```bash
cd prescription-path-csp/ts-api
npm start
# 访问 http://localhost:3000
```

---

## Python CLI 使用

### 基本命令

#### 1. 查询安全处方

```bash
python -m src.cli prescribe --patient-id P001
```

**参数说明**：
- `--patient-id`：患者ID（必需）
- `--diagnosis`：诊断代码（可选）
- `--allergies`：过敏药品代码，逗号分隔（可选）
- `--current-meds`：当前用药代码，逗号分隔（可选）
- `--drugs`：候选药品代码列表（可选，默认使用药品字典中所有药品）
- `--output`：输出文件路径（可选）
- `--output-format`：输出格式，可选 `text`（默认）或 `json`

#### 2. 列出所有药品

```bash
python -m src.cli list-drugs
python -m src.cli list-drugs -f json  # JSON 格式输出
```

#### 3. 检查药物相互作用

```bash
python -m src.cli check-interaction --drug-a D001 --drug-b D002
```

#### 4. 批量处方检测

```bash
python -m src.cli batch --input batch_requests.json -o results.csv
```

批量请求文件格式（JSON）：
```json
[
  {
    "patient_id": "P001",
    "patient_name": "张三",
    "diagnoses": [{"code": "J18.9", "name": "肺炎", "is_chronic": false}],
    "allergies": [],
    "current_medications": [],
    "candidate_drugs": ["D001", "D002", "D003"]
  }
]
```

#### 5. 处方历史追溯

```bash
# 分析指定患者历史
python -m src.cli history --patient-id P001

# 列出所有有历史的患者
python -m src.cli history --list

# 生成整体摘要报告
python -m src.cli history --summary

# 查找历史处方中的潜在相互作用
python -m src.cli history --find-interactions
```

#### 6. 检测医保规则冲突

```bash
python -m src.cli check-rules
python -m src.cli check-rules -o conflicts.json -f json
```

### 输出示例

```
============================================================
处方路径分析结果
============================================================
候选药品数: 50
安全药品数: 42
警告药品数: 5
禁忌药品数: 3

【安全药品】
  • D001 对乙酰氨基酚 (片剂, 500mg)
  • D005 板蓝根颗粒 (颗粒剂, 10g)
  ...

【警告药品】
  ⚠ D010 布洛芬
    - 与当前用药 D007 存在相互作用

【禁忌药品】
  ✗ D003 阿司匹林
    - 患者过敏记录
```

---

## TypeScript CLI 使用

### 安装编译

```bash
cd ts-cli
npm install
npm run build
```

### 命令列表

```bash
# 查询安全处方
node dist/index.js prescribe --patient-id P001

# 列出所有药品
node dist/index.js list-drugs

# 检查药物相互作用
node dist/index.js check-interaction --drug-a D001 --drug-b D002
```

### 全局安装（可选）

```bash
npm install -g
# 然后可以直接使用
prescription-path-csp prescribe --patient-id P001
```

---

## Web API 服务

### 启动服务

```bash
cd ts-api
npm install
npm run build
npm start
```

服务地址：`http://localhost:3000`

### API 端点

#### 健康检查

```
GET /api/health
```

响应示例：
```json
{
  "success": true,
  "data": {
    "status": "ok",
    "timestamp": "2024-04-22T10:00:00.000Z",
    "version": "1.0.0",
    "python_solver": "available"
  }
}
```

#### 获取药品列表

```
GET /api/drugs
```

#### 查询药物相互作用

```
GET /api/interactions?drug=D001&drug=D002
```

#### 获取患者信息

```
GET /api/patients/:patientId
```

#### 处方路径求解

```
POST /api/prescribe
Content-Type: application/json

{
  "patient_id": "P001",
  "diagnosis": "J18.9",
  "allergies": ["D003"],
  "current_meds": ["D007", "D011"],
  "candidate_drugs": ["D001", "D002", "D003"]
}
```

#### 批量处方检测

```
POST /api/prescribe/batch
Content-Type: application/json

{
  "requests": [
    {
      "patient_id": "P001",
      "diagnosis": "J18.9",
      "candidate_drugs": ["D001", "D002", "D003"]
    },
    {
      "patient_id": "P002",
      "diagnosis": "I10",
      "candidate_drugs": ["D005", "D006", "D007"]
    }
  ]
}
```

---

## Web 可视化界面

启动 API 服务后，访问 `http://localhost:3000` 即可使用可视化界面。

### 功能

- 患者信息输入（诊断、过敏史、当前用药）
- 安全处方结果表格展示
- 药物相互作用高亮显示
- 一键复制处方功能

### 药物相互作用查询工具

访问 `http://localhost:3000/interaction-checker.html`

功能：
- 选择两种药物
- 查看相互作用详情
- 颜色编码：红色=禁忌、黄色=警告、绿色=安全

---

## 数据配置

### 药品字典

文件：`data/drugs_sample.json`

```json
{
  "drugs": [
    {
      "code": "D001",
      "name": "对乙酰氨基酚",
      "form": "片剂",
      "dose": "500mg",
      "manufacturer": "某制药"
    }
  ]
}
```

### 药物相互作用

文件：`data/interactions_sample.json`

```json
{
  "interactions": [
    {
      "drug_a": "D001",
      "drug_b": "D002",
      "type": "WARNING",
      "description": "两药联用可能增加肝脏负担",
      "severity_score": 5
    }
  ]
}
```

### 患者信息

文件：`data/patients_sample.json`

```json
{
  "patients": [
    {
      "id": "P001",
      "name": "张三",
      "diagnoses": [
        {"code": "I10", "name": "原发性高血压", "is_chronic": true}
      ],
      "allergies": [
        {"drug_code": "D003", "reaction_type": "皮疹", "severity": 6}
      ],
      "current_medications": [
        {"drug_code": "D007", "dose": "5mg", "frequency": "每日1次"}
      ]
    }
  ]
}
```

### 医保规则

文件：`data/insurance_rules_sample.yaml`

```yaml
rules:
  - id: "R001"
    type: "HARD_CONSTRAINT"
    description: "抗生素限价规则"
    drug_code: "D002"
    max_dose_per_day: 2000
    max_duration_days: 7
```

---

## 常见问题

### 1. Python 依赖安装失败

```bash
pip install ortools --index-url https://pypi.org/simple/
```

### 2. Node.js 编译错误

```bash
cd ts-cli
rm -rf node_modules package-lock.json
npm install
npm run build
```

### 3. API 服务无法启动

检查端口是否被占用：
```bash
lsof -i :3000
```

### 4. 找不到患者数据

确保患者ID存在于 `data/patients_sample.json` 中。

### 5. 批量处理文件格式

批量请求文件必须是 JSON 或 YAML 数组格式，详见上方示例。

### 6. 输出 CSV 为空

确保批量请求文件格式正确，且 `candidate_drugs` 字段有效。

---

## 日志系统

日志目录：`logs/`

- `solver.log`：求解器运行日志
- `error.log`：错误日志
- `audit.log`：审计日志

查看日志：
```bash
# 查看最近 50 行求解日志
tail -n 50 logs/solver.log
```

---

## 配置管理

配置文件：`config.yaml.example`

```yaml
data:
  drug_dict: data/drugs_sample.json
  interactions: data/interactions_sample.json
  patients: data/patients_sample.json
  insurance_rules: data/insurance_rules_sample.yaml

solver:
  time_limit_seconds: 30
  num_solutions: 100

logging:
  level: INFO
  rotation:
    max_bytes: 10485760
    backup_count: 5
```

---

## 技术支持

如遇问题，请检查：

1. `python scripts/health_check.py` 运行状态
2. `logs/` 目录下日志文件
3. 数据文件格式是否正确
4. 依赖是否完整安装