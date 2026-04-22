# 处方路径约束求解器 Web API 服务

## 简介

这是处方路径约束求解器的 Web API 服务，基于 Express.js + TypeScript 开发，提供 RESTful API 接口，支持输入患者信息并返回安全处方建议。

## 功能特性

- **处方路径求解**：输入患者诊断、过敏史、当前用药，返回安全处方列表
- **药品字典查询**：获取所有可用药品信息
- **药物相互作用检查**：查询两种药物之间的相互作用
- **批量处方检测**：支持批量处理多个患者的处方请求
- **健康检查**：监控服务状态
- **API Key 认证**：保护敏感 API 端点
- **请求限流**：防止滥用，保护服务稳定性

## 技术栈

- Node.js / TypeScript
- Express.js Web 框架
- Helmet 安全中间件
- CORS 跨域支持
- Python CP-SAT 求解器（后台进程调用）

## API 端点

### 健康检查

```
GET /api/health
```

返回服务状态和 Python 求解器可用性。

**响应示例：**
```json
{
  "success": true,
  "data": {
    "status": "ok",
    "timestamp": "2024-01-01T12:00:00.000Z",
    "version": "1.0.0",
    "python_solver": "available"
  }
}
```

### 获取药品列表

```
GET /api/drugs
```

**响应示例：**
```json
{
  "success": true,
  "data": [
    {
      "code": "D001",
      "name": "对乙酰氨基酚",
      "form": "片剂",
      "dose": "500mg",
      "manufacturer": "某某制药"
    }
  ]
}
```

### 查询药物相互作用

```
GET /api/interactions?drug=D001&drug=D002
```

**参数：**
- `drug` (string): 药品代码，可传入多个

**响应示例：**
```json
{
  "success": true,
  "data": {
    "drug_a": "D001",
    "drug_b": "D002",
    "drug_a_name": "对乙酰氨基酚",
    "drug_b_name": "布洛芬",
    "has_interaction": true,
    "interaction_type": "WARNING",
    "description": "两者联用可能增加胃肠道不良反应",
    "severity_score": 6
  }
}
```

### 获取患者信息

```
GET /api/patients/:patientId
```

**响应示例：**
```json
{
  "success": true,
  "data": {
    "id": "P001",
    "name": "张三",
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
        "frequency": "每日1次"
      }
    ]
  }
}
```

### 处方路径求解

```
POST /api/prescribe
Content-Type: application/json

{
  "patient_id": "P001",
  "diagnosis": "I10",
  "allergies": ["D003"],
  "current_meds": ["D007"],
  "candidate_drugs": ["D001", "D002", "D003"]
}
```

**请求参数：**
- `patient_id` (string, optional): 患者ID，将自动加载患者信息
- `patient` (object, optional): 直接传入患者档案对象
- `diagnosis` (string, optional): 诊断代码
- `allergies` (string[], optional): 过敏药品代码列表
- `current_meds` (string[], optional): 当前用药代码列表
- `candidate_drugs` (string[], optional): 候选药品代码列表

**响应示例：**
```json
{
  "success": true,
  "data": {
    "summary": {
      "total_candidates": 3,
      "safe_count": 1,
      "warning_count": 1,
      "contraindicated_count": 1
    },
    "safe_prescriptions": [
      {
        "drug_code": "D001",
        "name": "对乙酰氨基酚",
        "form": "片剂",
        "dose": "500mg",
        "status": "safe",
        "interaction_warnings": [],
        "contraindicated_drugs": []
      }
    ],
    "warning_prescriptions": [...],
    "contraindicated_prescriptions": [...]
  }
}
```

### 批量处方检测

```
POST /api/prescribe/batch
Content-Type: application/json

{
  "requests": [
    {
      "patient_id": "P001",
      "candidate_drugs": ["D001", "D002"]
    },
    {
      "patient_id": "P002",
      "candidate_drugs": ["D003", "D004"]
    }
  ]
}
```

## API 认证与限流

### 认证方式

API 使用 API Key 进行认证，请在请求的 `Authorization` 头中携带 Key：

```
Authorization: Bearer <API_KEY>
```

支持的格式：
- `Authorization: Bearer ppx_xxxxxxxxxxxx`
- 直接传入 `Authorization: ppx_xxxxxxxxxxxx`

### 生成 API Key

```
POST /api/key/generate
Content-Type: application/json

{
  "name": "我的应用",
  "rate_limit_per_minute": 60,
  "rate_limit_per_hour": 1000
}
```

**参数：**
- `name` (string, 必需): API Key 的名称，用于标识
- `rate_limit_per_minute` (number, 可选): 每分钟请求限制，默认 60
- `rate_limit_per_hour` (number, 可选): 每小时请求限制，默认 1000

**响应示例：**
```json
{
  "success": true,
  "data": {
    "key": "ppx_xxxxxxxxxxxxxxxxxxxxxxxxxxxx",
    "name": "我的应用",
    "created_at": "2024-01-01T12:00:00.000Z"
  },
  "message": "请妥善保存您的 API Key，只显示一次"
}
```

### 列出所有 API Key

```
GET /api/keys
Authorization: Bearer <API_KEY>
```

**响应示例：**
```json
{
  "success": true,
  "data": [
    {
      "name": "我的应用",
      "created_at": "2024-01-01T12:00:00.000Z",
      "last_used": "2024-01-01T12:30:00.000Z",
      "is_active": true
    }
  ]
}
```

### 吊销 API Key

```
DELETE /api/key/:key
Authorization: Bearer <API_KEY>
```

### 查询限流状态

```
GET /api/rate-limit-status
Authorization: Bearer <API_KEY>
```

**响应示例：**
```json
{
  "success": true,
  "data": {
    "client_key": "key:我的应用",
    "minute_remaining": 58,
    "hour_remaining": 998,
    "minute_reset": 1704110400,
    "hour_reset": 1704114000
  }
}
```

### 限流说明

| 端点类型 | 默认限制 | 说明 |
|---------|---------|------|
| `/api/prescribe` (POST) | 60/分钟, 1000/小时 | 处方求解，计算密集 |
| `/api/prescribe/batch` (POST) | 60/分钟, 1000/小时 | 批量处理 |
| `/api/drugs` (GET) | 120/分钟 | 药品查询 |
| `/api/interactions` (GET) | 120/分钟 | 相互作用查询 |
| `/api/patients/:id` (GET) | 120/分钟 | 患者信息查询 |

**限流响应头：**
- `X-RateLimit-Limit`: 当前限制数
- `X-RateLimit-Remaining`: 剩余请求数
- `X-RateLimit-Reset`: 重置时间戳
- `Retry-After`: 距离下次可请求的秒数（429 响应时）

### 端点认证要求

| 端点 | 认证要求 | 限流 |
|------|---------|------|
| `GET /api/health` | 无需认证 | 无 |
| `POST /api/key/generate` | 无需认证 | 无 |
| `GET /api/keys` | 需要认证 | 无 |
| `DELETE /api/key/:key` | 需要认证 | 无 |
| `GET /api/rate-limit-status` | 需要认证 | 无 |
| `GET /api/drugs` | 可选认证 | 有 |
| `GET /api/interactions` | 可选认证 | 有 |
| `GET /api/patients/:id` | 需要认证 | 有 |
| `POST /api/prescribe` | 需要认证 | 有 |
| `POST /api/prescribe/batch` | 需要认证 | 有 |

## 安装与运行

### 前置要求

- Node.js >= 16
- Python >= 3.8
- ortools (Python 包)

### 安装依赖

```bash
cd prescription-path-csp/ts-api
npm install
```

### 编译 TypeScript

```bash
npm run build
```

### 运行服务

```bash
# 开发模式
npm run dev

# 生产模式
npm start
```

服务将在 http://localhost:3000 启动。

### 环境变量

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| PORT | 3000 | 服务端口 |

## 项目结构

```
ts-api/
├── package.json          # NPM 依赖配置
├── tsconfig.json         # TypeScript 配置
├── README.md             # 本文件
└── src/
    ├── app.ts            # Express 应用入口
    ├── types.ts          # TypeScript 类型定义
    ├── python_ipc.ts     # Python 求解器 IPC 模块
    └── middleware/
        ├── auth.ts       # API Key 认证中间件
        └── rate_limit.ts # 请求限流中间件
```

## 注意事项

- API 默认运行在 3000 端口，如需修改请设置环境变量 `PORT`
- Python 求解器通过子进程调用，首次请求可能有延迟
- 请确保药品数据文件 `data/drugs_sample.json` 存在

## 许可

MIT License