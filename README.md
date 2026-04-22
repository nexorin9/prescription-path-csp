# 处方路径约束求解器 (Prescription Path CSP)

将医保审核规则、药物相互作用、过敏史、医保限价等约束建模为有限约束条件系统，输入患者诊断和当前用药，用 CP-SAT 反向枚举「可安全开立的处方路径」，输出「安全处方区间」而非「违规提示」。帮助医生在开立源头避免拒付，而非事后拦截。

## 核心功能

- **约束建模引擎**：将药品相互作用、剂量限制、途径限制、时间窗口、医保规则、过敏禁忌等建模为 CP-SAT 可处理的约束条件
- **CP-SAT 求解器**：基于 Google OR-Tools CP-SAT 求解器，枚举所有满足约束的安全处方组合
- **处方推荐引擎**：整合约束求解结果，生成用户友好的处方建议输出

## 技术栈

- **Python**：数据模型、约束建模引擎、CP-SAT 求解器
- **TypeScript/Node.js**：CLI 工具、Web API 服务
- **Google OR-Tools**：CP-SAT 约束求解

## 目录结构

```
prescription-path-csp/
├── src/
│   ├── data/           # 数据模型层
│   │   ├── drug_dict.py
│   │   ├── drug_interaction.py
│   │   └── patient.py
│   ├── engine/         # 约束建模引擎
│   │   └── constraint_model.py
│   ├── solver.py       # CP-SAT 求解器
│   ├── recommendation_engine.py  # 推荐引擎
│   └── cli.py          # Python CLI 入口
├── data/               # 示例数据
│   ├── drugs_sample.json
│   ├── interactions_sample.json
│   ├── patients_sample.json
│   └── insurance_rules_sample.yaml
├── ts-cli/             # TypeScript CLI 工具
└── ts-api/            # TypeScript Web API 服务
```

## 安装

### 环境要求

- Python 3.8+
- Node.js 16+（用于 CLI 和 API）

### 安装步骤

```bash
# 1. 克隆项目后，进入目录
cd prescription-path-csp

# 2. 安装 Python 依赖
pip install ortools>=9.0
pip install -r requirements.txt

# 3. 安装 Node.js CLI 依赖
cd ts-cli && npm install && npm run build && cd ..

# 4. 安装 Node.js API 依赖
cd ts-api && npm install && npm run build && cd ..
```

## 快速开始

### 方式一：Python CLI（推荐）

```bash
# 查询安全处方
python -m src.cli prescribe --patient-id P001

# 列出所有药品
python -m src.cli list-drugs

# 检查药物相互作用
python -m src.cli check-interaction --drug-a D001 --drug-b D002

# 批量处方检测
python -m src.cli batch --input batch_requests.json -o results.csv

# 处方历史追溯
python -m src.cli history --patient-id P001

# 医保规则冲突检测
python -m src.cli check-rules
```

### 方式二：TypeScript CLI

```bash
cd ts-cli
node dist/index.js prescribe --patient-id P001
node dist/index.js list-drugs
node dist/index.js check-interaction --drug-a D001 --drug-b D002
```

### 方式三：Web API + 可视化界面

```bash
cd ts-api
npm start
```

然后访问：
- 可视化界面：http://localhost:3000
- API 端点：http://localhost:3000/api/drugs

## 使用方法

### Python CLI 详细用法

#### 基本处方查询

```bash
# 根据患者ID查询
python -m src.cli prescribe --patient-id P001

# 指定诊断
python -m src.cli prescribe --patient-id P001 --diagnosis J18.9

# 添加过敏信息
python -m src.cli prescribe --patient-id P001 --allergies D005

# 添加当前用药
python -m src.cli prescribe --patient-id P001 --current-meds D007,D011

# 限制候选药品范围
python -m src.cli prescribe --patient-id P001 --drugs D001 D002 D003

# JSON 格式输出
python -m src.cli prescribe --patient-id P001 -f json -o result.json
```

#### 批量处理

```bash
# JSON 批量请求
python -m src.cli batch --input batch_requests.json -o results.csv

# YAML 批量请求
python -m src.cli batch --input batch_requests.yaml -o results.json
```

#### 历史追溯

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

### TypeScript CLI 详细用法

```bash
# 处方查询
node dist/index.js prescribe --patient-id P001 --diagnosis J18.9

# 列出药品
node dist/index.js list-drugs

# 检查相互作用
node dist/index.js check-interaction --drug-a D001 --drug-b D002
```

### Web API 端点

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/health` | 健康检查 |
| GET | `/api/drugs` | 获取药品列表 |
| GET | `/api/interactions?drug=CODE` | 查询药物相互作用 |
| GET | `/api/patients/:id` | 获取患者信息 |
| POST | `/api/prescribe` | 处方路径求解 |
| POST | `/api/prescribe/batch` | 批量处方检测 |

#### API 调用示例

```bash
# 健康检查
curl http://localhost:3000/api/health

# 获取药品列表
curl http://localhost:3000/api/drugs

# 查询相互作用
curl "http://localhost:3000/api/interactions?drug=D001&drug=D002"

# 处方求解
curl -X POST http://localhost:3000/api/prescribe \
  -H "Content-Type: application/json" \
  -d '{"patient_id": "P001", "diagnosis": "J18.9"}'
```

## 输入输出示例

**输入**：患者 P001，诊断 J06.901（急性上呼吸道感染），当前用药 D007

**命令**：
```bash
python -m src.cli prescribe --patient-id P001 --diagnosis J06.901 --current-meds D007
```

**输出**：
```
患者: 张三 (ID: P001)
诊断: 原发性高血压
过敏: D003
当前用药: D007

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

## 开发

```bash
# 运行测试
python -m pytest tests/ -v

# 运行健康检查
python scripts/health_check.py

# 运行性能基准测试
python scripts/benchmark.py

# 查看日志
tail -f logs/solver.log
```

## 文档

更多详细文档见 `docs/` 目录：

- [用户指南](docs/user_guide.md) — 完整使用说明
- [API 参考](docs/api_reference.md) — API 端点详细文档
- [故障排除](docs/troubleshooting.md) — 常见问题与解决方案
- [使用示例](docs/examples.md) — 10+ 实际使用示例

## 相关项目

本项目属于医疗信息化领域的处方安全辅助工具，与 DRG/DIP 智能审核、处方点评等系统形成互补。

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
