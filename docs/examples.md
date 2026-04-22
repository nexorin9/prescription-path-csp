# 使用示例集

本文档提供 10+ 个实际使用示例，涵盖常见场景。

---

## 示例 1：基本处方查询

**场景**：为患者 P001 查询安全处方

```bash
python -m src.cli prescribe --patient-id P001
```

**预期输出**：
```
患者: 张三 (ID: P001)
诊断: 原发性高血压
过敏: D003
当前用药: D007

候选药品数: 50
安全药品数: 42
警告药品数: 5
禁忌药品数: 3
```

---

## 示例 2：指定诊断查询

**场景**：患者 P001 诊断为肺炎时查询处方

```bash
python -m src.cli prescribe --patient-id P001 --diagnosis J18.9
```

---

## 示例 3：添加临时过敏信息

**场景**：临时添加过敏药品 D005 到查询

```bash
python -m src.cli prescribe --patient-id P001 --allergies D005
```

---

## 示例 4：指定当前用药

**场景**：患者正在服用 D007 和 D011，查询可联用药品

```bash
python -m src.cli prescribe --patient-id P001 --current-meds D007,D011
```

---

## 示例 5：限制候选药品范围

**场景**：仅查询感冒药类药品

```bash
python -m src.cli prescribe --patient-id P003 --drugs D001 D002 D003 D004 D005
```

---

## 示例 6：JSON 格式输出

**场景**：需要程序化处理结果时

```bash
python -m src.cli prescribe --patient-id P001 -f json -o result.json
cat result.json
```

---

## 示例 7：药物相互作用检查

**场景**：检查 D001 和 D002 是否有相互作用

```bash
python -m src.cli check-interaction --drug-a D001 --drug-b D002
```

**示例输出**：
```
药物相互作用检查
药品A: D001 (对乙酰氨基酚)
药品B: D002 (阿莫西林)
相互作用: 有 (WARNING)
严重程度: 5/10
说明: 两药联用需谨慎
```

---

## 示例 8：列出所有可用药品

**场景**：查看系统中所有药品

```bash
python -m src.cli list-drugs
```

**JSON 格式**：
```bash
python -m src.cli list-drugs -f json
```

---

## 示例 9：批量处方检测

**场景**：批量检测 3 个患者的处方

创建批量请求文件 `batch_req.json`：
```json
[
  {
    "patient_id": "P001",
    "patient_name": "张三",
    "diagnoses": [{"code": "J18.9", "name": "肺炎"}],
    "allergies": [],
    "current_medications": [],
    "candidate_drugs": ["D001", "D002", "D003"]
  },
  {
    "patient_id": "P002",
    "patient_name": "李四",
    "diagnoses": [{"code": "I10", "name": "高血压"}],
    "allergies": [{"drug_code": "D003", "reaction_type": "皮疹", "severity": 3}],
    "current_medications": [{"drug_code": "D007", "dose": "25mg", "frequency": "QD"}],
    "candidate_drugs": ["D001", "D002", "D003", "D004", "D005"]
  },
  {
    "patient_id": "P003",
    "patient_name": "王五",
    "diagnoses": [{"code": "E11.9", "name": "2型糖尿病"}],
    "allergies": [],
    "current_medications": [{"drug_code": "D010", "dose": "500mg", "frequency": "BID"}],
    "candidate_drugs": ["D009", "D010", "D011", "D012"]
  }
]
```

执行批量检测：
```bash
python -m src.cli batch --input batch_req.json -o batch_results.csv
```

---

## 示例 10：批量结果导出为 JSON

```bash
python -m src.cli batch --input batch_req.json -o batch_results.json -f json
```

---

## 示例 11：处方历史追溯分析

**场景**：分析患者 P001 的历史处方

```bash
python -m src.cli history --patient-id P001
```

**预期输出**：
```
处方历史追溯分析 — 患者 P001
============================================================
【基本信息】
  总就诊次数: 5
  就诊日期: 2024-01-01 至 2024-04-15
  平均用药数/次: 3.2
  处方趋势: 稳定

【药品使用频次】
  D007: 5次
  D011: 3次
  D001: 2次
```

---

## 示例 12：查看所有有历史的患者

```bash
python -m src.cli history --list
```

---

## 示例 13：生成整体摘要报告

```bash
python -m src.cli history --summary
```

---

## 示例 14：查找历史处方中的潜在药物相互作用

```bash
python -m src.cli history --find-interactions
```

---

## 示例 15：医保规则冲突检测

**场景**：检测当前规则配置中是否存在冲突

```bash
python -m src.cli check-rules
```

**JSON 格式输出**：
```bash
python -m src.cli check-rules -f json -o conflicts.json
```

---

## 示例 16：TypeScript CLI 基本查询

**场景**：使用 Node.js CLI 查询

```bash
cd ts-cli
node dist/index.js prescribe --patient-id P001
```

---

## 示例 17：TypeScript CLI 列出药品

```bash
cd ts-cli
node dist/index.js list-drugs
```

---

## 示例 18：TypeScript CLI 检查相互作用

```bash
cd ts-cli
node dist/index.js check-interaction --drug-a D001 --drug-b D002
```

---

## 示例 19：Web API 健康检查

**场景**：检查 API 服务状态

```bash
curl http://localhost:3000/api/health
```

---

## 示例 20：Web API 获取药品列表

```bash
curl http://localhost:3000/api/drugs
```

---

## 示例 21：Web API 查询药物相互作用

```bash
curl "http://localhost:3000/api/interactions?drug=D001&drug=D002"
```

---

## 示例 22：Web API 处方求解

```bash
curl -X POST http://localhost:3000/api/prescribe \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "P001",
    "diagnosis": "J18.9",
    "allergies": ["D003"],
    "current_meds": ["D007"],
    "candidate_drugs": ["D001", "D002", "D003"]
  }'
```

---

## 示例 23：Web API 批量检测

```bash
curl -X POST http://localhost:3000/api/prescribe/batch \
  -H "Content-Type: application/json" \
  -d '{
    "requests": [
      {"patient_id": "P001", "diagnosis": "J18.9", "candidate_drugs": ["D001", "D002"]},
      {"patient_id": "P002", "diagnosis": "I10", "candidate_drugs": ["D005", "D006"]}
    ]
  }'
```

---

## 示例 24：保存查询结果

**场景**：保存处方查询结果供后续分析

```bash
python -m src.cli prescribe --patient-id P001 -o output/result_$(date +%Y%m%d).json -f json
```

---

## 示例 25：组合使用多个参数

**场景**：同时指定诊断、过敏、当前用药

```bash
python -m src.cli prescribe \
  --patient-id P001 \
  --diagnosis J18.9 \
  --allergies D005,D010 \
  --current-meds D007,D011 \
  --drugs D001 D002 D003 D004 D005 D006 \
  -f json \
  -o combined_result.json
```

---

## YAML 批量请求示例

创建 `batch_req.yaml`：

```yaml
- patient_id: "P001"
  patient_name: "张三"
  diagnoses:
    - code: "J18.9"
      name: "肺炎"
      is_chronic: false
  allergies: []
  current_medications: []
  candidate_drugs:
    - "D001"
    - "D002"
    - "D003"

- patient_id: "P002"
  patient_name: "李四"
  diagnoses:
    - code: "I10"
      name: "高血压"
      is_chronic: true
  allergies:
    - drug_code: "D003"
      reaction_type: "皮疹"
      severity: 3
  current_medications:
    - drug_code: "D007"
      dose: "25mg"
      frequency: "QD"
  candidate_drugs:
    - "D005"
    - "D006"
    - "D007"
```

执行：
```bash
python -m src.cli batch --input batch_req.yaml -o batch_results.json
```