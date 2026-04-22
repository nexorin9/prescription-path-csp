# 处方路径约束求解器 - 部署指南

## 快速开始

### 方式一：使用 Docker Compose（一键部署）

```bash
# 1. 复制环境变量配置
cp .env.example .env

# 2. 启动所有服务
docker-compose up -d

# 3. 查看服务状态
docker-compose ps

# 4. 查看日志
docker-compose logs -f api
```

服务启动后，访问：
- API 服务：http://localhost:3000
- 前端界面：http://localhost:3000/public/index.html
- 药物相互作用查询：http://localhost:3000/public/interaction-checker.html

### 方式二：独立部署 Python 求解器

```bash
# 构建 Python 求解器镜像
docker build -f Dockerfile.python -t prescription-solver .

# 运行求解器容器
docker run -d \
  --name prescription-solver \
  -v $(pwd)/data:/app/data:ro \
  prescription-solver
```

## 环境变量说明

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| API_PORT | API 服务端口 | 3000 |
| API_KEY | API 认证密钥 | （空=不启用） |
| LOG_LEVEL | 日志级别 | info |
| PYTHON_SOLVER_HOST | Python 求解器地址 | python-solver |
| PYTHON_SOLVER_PORT | Python 求解器端口 | 5000 |
| SOLVER_TIMEOUT | 求解超时（秒） | 30 |
| MAX_SOLUTIONS | 最大解数量 | 100 |

## API 接口文档

### 健康检查
```
GET /api/health
```

### 查询安全处方
```
POST /api/prescribe
Content-Type: application/json

{
  "patient_id": "P001",
  "diagnoses": ["J06.9"],      // ICD-10 诊断代码
  "allergies": ["N01"],         // 过敏药物代码
  "current_medications": ["A01"], // 当前用药代码
  "exclude_drugs": []           // 排除的药物（可选）
}
```

### 获取药品列表
```
GET /api/drugs
```

### 查询药物相互作用
```
GET /api/interactions?drug=A01&drug=N01
```

## 数据目录结构

```
data/
├── drugs_sample.json          # 药品字典
├── interactions_sample.json   # 药物相互作用
├── patients_sample.json       # 患者示例数据
├── insurance_rules_sample.yaml # 医保规则
└── test_scenarios.json       # 测试场景
```

## 生产环境部署建议

### 1. 反向代理配置（Nginx）

```nginx
server {
    listen 443 ssl;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    location /public {
        alias /app/public;
        expires 1d;
        add_header Cache-Control "public, immutable";
    }
}
```

### 2. HTTPS 配置

```bash
# 使用 Let's Encrypt
certbot --nginx -d your-domain.com
```

### 3. 数据更新流程

生产环境更新医保规则或药品数据：

```bash
# 1. 更新数据文件
vim data/insurance_rules_sample.yaml

# 2. 重启服务（无需重新构建镜像）
docker-compose restart api
```

### 4. 日志管理

```bash
# 查看实时日志
docker-compose logs -f

# 查看错误日志
docker-compose logs api | grep ERROR

# 导出日志
docker-compose logs api > api-$(date +%Y%m%d).log
```

### 5. 数据库备份

如需持久化存储查询历史：

```bash
# 备份数据卷
docker run --rm -v prescription-logs:/data -v $(pwd):/backup alpine tar czf /backup/logs-backup.tar.gz /data
```

## 故障排查

### 1. 求解器连接失败

```bash
# 检查求解器是否运行
docker-compose ps python-solver

# 查看求解器日志
docker-compose logs python-solver
```

### 2. API 返回 502

通常是因为 Python 求解器未就绪，等待健康检查通过：
```bash
docker-compose wait api
```

### 3. 端口冲突

修改 `.env` 中的 `API_PORT`：
```bash
API_PORT=3001
docker-compose up -d
```

## 开发模式

```bash
# 同时启动 API 和求解器，并开放端口用于调试
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up
```

## 卸载

```bash
# 停止并删除所有容器
docker-compose down

# 删除数据卷（如需）
docker-compose down -v

# 删除镜像
docker rmi prescription-path-csp-api prescription-solver
```