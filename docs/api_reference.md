# API 参考文档

## 基础信息

- **基础 URL**：`http://localhost:3000`
- **API 版本**：v1.0.0
- **内容类型**：`application/json`

## 通用响应格式

### 成功响应

```json
{
  "success": true,
  "data": { ... }
}
```

### 错误响应

```json
{
  "success": false,
  "error": "错误描述信息"
}
```

---

## 端点列表

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/health` | 健康检查 |
| GET | `/api/drugs` | 获取药品列表 |
| GET | `/api/interactions` | 查询药物相互作用 |
| GET | `/api/patients/:patientId` | 获取患者信息 |
| POST | `/api/prescribe` | 处方路径求解 |
| POST | `/api/prescribe/batch` | 批量处方检测 |

---

## 健康检查

### GET /api/health

检查服务运行状态和 Python 求解器可用性。

**请求参数**：无

**响应示例**：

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

**字段说明**：

| 字段 | 类型 | 描述 |
|------|------|------|
| status | string | 服务状态，`ok` 或 `error` |
| timestamp | string | ISO 8601 时间戳 |
| version | string | API 版本号 |
| python_solver | string | Python 求解器状态，`available` 或 `unavailable` |

---

## 药品列表

### GET /api/drugs

获取所有可用药品信息。

**请求参数**：无

**响应示例**：

```json
{
  "success": true,
  "data": [
    {
      "code": "D001",
      "name": "对乙酰氨基酚",
      "form": "片剂",
      "dose": "500mg",
      "manufacturer": "某制药"
    },
    {
      "code": "D002",
      "name": "阿莫西林",
      "form": "胶囊",
      "dose": "250mg",
      "manufacturer": "某制药"
    }
  ]
}
```

---

## 药物相互作用

### GET /api/interactions

查询药物相互作用关系。

**请求参数**：

| 参数 | 类型 | 位置 | 必填 | 描述 |
|------|------|------|------|------|
| drug | string | query | 是 | 药品代码，可指定 1-2 个 |

**示例**：

```bash
# 查询单个药品的所有相互作用
GET /api/interactions?drug=D001

# 查询两种药物的相互作用
GET /api/interactions?drug=D001&drug=D002
```

**响应示例**（两个药品）：

```json
{
  "success": true,
  "data": {
    "drug_a": "D001",
    "drug_b": "D002",
    "drug_a_name": "对乙酰氨基酚",
    "drug_b_name": "阿莫西林",
    "has_interaction": true,
    "interaction_type": "WARNING",
    "description": "两药联用需谨慎",
    "severity_score": 5
  }
}
```

**字段说明**：

| 字段 | 类型 | 描述 |
|------|------|------|
| drug_a / drug_b | string | 药品代码 |
| drug_a_name / drug_b_name | string | 药品名称 |
| has_interaction | boolean | 是否存在相互作用 |
| interaction_type | string | 相互作用类型：`CONTRAINDICATED`（禁忌）、`WARNING`（警告）、`CAUTION`（慎用） |
| description | string | 相互作用说明 |
| severity_score | number | 严重程度评分（1-10） |

---

## 患者信息

### GET /api/patients/:patientId

获取指定患者的详细信息。

**路径参数**：

| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| patientId | string | 是 | 患者ID |

**响应示例**：

```json
{
  "success": true,
  "data": {
    "id": "P001",
    "name": "张三",
    "age": 65,
    "gender": "男",
    "diagnoses": [
      {
        "code": "I10",
        "name": "原发性高血压",
        "is_chronic": true
      }
    ],
    "allergies": [
      {
        "drug_code": "D003",
        "reaction_type": "皮疹",
        "severity": 6
      }
    ],
    "current_medications": [
      {
        "drug_code": "D007",
        "dose": "5mg",
        "frequency": "每日1次",
        "start_date": "2024-01-01"
      }
    ]
  }
}
```

---

## 处方路径求解

### POST /api/prescribe

根据患者信息和约束条件，求解安全处方路径。

**请求体**：

```json
{
  "patient_id": "P001",
  "patient": {
    "id": "P001",
    "name": "张三",
    "diagnoses": [{"code": "J18.9", "name": "肺炎"}],
    "allergies": [],
    "current_medications": []
  },
  "diagnosis": "J18.9",
  "allergies": ["D003"],
  "current_meds": ["D007", "D011"],
  "candidate_drugs": ["D001", "D002", "D003"]
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 描述 |
|------|------|------|------|
| patient_id | string | 否 | 患者ID（用于加载患者信息） |
| patient | object | 否 | 患者对象（inline 方式） |
| diagnosis | string | 否 | 诊断代码 |
| allergies | string[] | 否 | 过敏药品代码列表 |
| current_meds | string[] | 否 | 当前用药代码列表 |
| candidate_drugs | string[] | 否 | 候选药品代码列表 |

**说明**：
- 如果提供 `patient_id`，系统会先加载该患者的信息
- `patient` 对象优先级高于 `patient_id`
- `allergies`、`current_meds`、`diagnosis` 会与患者信息合并

**响应示例**：

```json
{
  "success": true,
  "data": {
    "patient_id": "P001",
    "summary": {
      "total_candidates": 50,
      "safe_count": 42,
      "warning_count": 5,
      "contraindicated_count": 3
    },
    "safe_prescriptions": [
      {
        "drug_code": "D001",
        "name": "对乙酰氨基酚",
        "form": "片剂",
        "dose": "500mg",
        "reason": []
      }
    ],
    "warning_prescriptions": [
      {
        "drug_code": "D010",
        "name": "布洛芬",
        "form": "片剂",
        "dose": "200mg",
        "interaction_warnings": ["与当前用药 D007 存在相互作用"]
      }
    ],
    "contraindicated_prescriptions": [
      {
        "drug_code": "D003",
        "name": "阿司匹林",
        "contraindicated_drugs": ["患者过敏记录"]
      }
    ]
  }
}
```

**结果分类**：

| 分类 | 描述 |
|------|------|
| safe_prescriptions | 安全药品，无违规 |
| warning_prescriptions | 警告药品，存在相互作用或需注意 |
| contraindicated_prescriptions | 禁忌药品，存在绝对禁忌 |

---

## 批量处方检测

### POST /api/prescribe/batch

批量处理多个患者的处方检测请求。

**请求体**：

```json
{
  "requests": [
    {
      "patient_id": "P001",
      "diagnosis": "J18.9",
      "allergies": ["D003"],
      "current_meds": ["D007"],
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

**响应示例**：

```json
{
  "success": true,
  "data": [
    {
      "patient_id": "P001",
      "summary": {
        "total_candidates": 3,
        "safe_count": 2,
        "warning_count": 0,
        "contraindicated_count": 1
      },
      "safe_prescriptions": [...],
      "warning_prescriptions": [...],
      "contraindicated_prescriptions": [...]
    },
    {
      "patient_id": "P002",
      "summary": {
        "total_candidates": 3,
        "safe_count": 3,
        "warning_count": 0,
        "contraindicated_count": 0
      },
      "safe_prescriptions": [...],
      "warning_prescriptions": [],
      "contraindicated_prescriptions": []
    }
  ]
}
```

---

## 错误码

| HTTP 状态码 | 描述 |
|-------------|------|
| 200 | 请求成功 |
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

**错误响应示例**：

```json
{
  "success": false,
  "error": "找不到患者 P999"
}
```

---

## 调用限制

- 单次请求超时：60 秒
- 请求体大小限制：10MB
- 批量请求最大条数：100 条

---

## Python CLI 等价命令

Web API 的功能对应以下 Python CLI 命令：

| API 端点 | Python CLI 命令 |
|----------|-----------------|
| POST /api/prescribe | `python -m src.cli prescribe --patient-id P001` |
| POST /api/prescribe/batch | `python -m src.cli batch --input requests.json` |
| GET /api/drugs | `python -m src.cli list-drugs` |
| GET /api/interactions | `python -m src.cli check-interaction --drug-a D001 --drug-b D002` |
| GET /api/patients/:id | 通过患者数据文件 |
| 无等价 | `python -m src.cli history --patient-id P001` |
| 无等价 | `python -m src.cli check-rules` |