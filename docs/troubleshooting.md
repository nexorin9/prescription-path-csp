# 故障排除指南

## 目录

- [安装问题](#安装问题)
- [运行问题](#运行问题)
- [数据问题](#数据问题)
- [API 问题](#api问题)
- [性能问题](#性能问题)
- [日志分析](#日志分析)

---

## 安装问题

### 1. Python 依赖安装失败

**症状**：运行 `pip install ortools` 报错

**可能原因**：
- 网络连接问题
- Python 版本不兼容
- 权限问题

**解决方案**：

```bash
# 使用国内镜像
pip install ortools -i https://pypi.tuna.tsinghua.edu.cn/simple

# 或指定版本
pip install ortools==9.0.0

# 检查 Python 版本
python --version  # 需要 3.8+
```

### 2. Node.js 依赖安装失败

**症状**：`npm install` 报错

**解决方案**：

```bash
# 清除缓存重新安装
cd ts-cli  # 或 ts-api
rm -rf node_modules package-lock.json
npm cache clean --force
npm install
```

### 3. TypeScript 编译错误

**症状**：`npm run build` 失败

**解决方案**：

```bash
# 检查 TypeScript 版本
npx tsc --version  # 需要 4.0+

# 重新安装 TypeScript
npm install typescript@latest --save-dev

# 重新编译
npm run build
```

### 4. ortools 导入错误

**症状**：`ImportError: ortools` 或 `ModuleNotFoundError`

**解决方案**：

```bash
# 确认 ortools 安装成功
pip show ortools

# 重新安装
pip uninstall ortools
pip install ortools
```

---

## 运行问题

### 1. Python CLI 命令无响应

**症状**：`python -m src.cli` 没有任何输出

**诊断步骤**：

```bash
# 检查 Python 环境
python --version
python -c "import ortools; print(ortools.__version__)"

# 检查源码路径
cd prescription-path-csp
python -m src.cli --help
```

### 2. 患者 ID 找不到

**症状**：`错误: 找不到患者 P001`

**可能原因**：
- 患者ID拼写错误
- 患者数据文件不存在或格式错误

**解决方案**：

```bash
# 先列出所有可用患者
python -m src.cli list-patients  # 如果有此命令

# 或直接查看数据文件
cat data/patients_sample.json

# 确认患者ID格式
```

### 3. 输出格式异常

**症状**：输出显示乱码或格式错乱

**解决方案**：

```bash
# 指定 UTF-8 编码
export PYTHONIOENCODING=utf-8
python -m src.cli prescribe --patient-id P001

# 或使用 JSON 输出
python -m src.cli prescribe --patient-id P001 -f json
```

### 4. 批量处理失败

**症状**：`错误: 输入文件必须是 JSON 或 YAML 格式`

**解决方案**：

```bash
# 检查文件存在
ls -la batch_requests.json

# 检查文件格式
cat batch_requests.json | python -m json.tool > /dev/null

# 确认是数组格式
head -5 batch_requests.json
```

---

## 数据问题

### 1. 药品字典为空

**症状**：求解器返回 0 个候选药品

**诊断**：

```bash
# 检查药品数据文件
cat data/drugs_sample.json | python -m json.tool | head -20

# 运行健康检查
python scripts/health_check.py
```

### 2. 药物相互作用数据缺失

**症状**：应该显示警告的药品没有警告

**诊断**：

```bash
# 检查相互作用数据
cat data/interactions_sample.json | python -m json.tool

# 验证数据完整性
python -c "
import json
with open('data/interactions_sample.json') as f:
    data = json.load(f)
    print(f'相互作用对数: {len(data.get(\"interactions\", []))}')
"
```

### 3. 医保规则未生效

**症状**：医保限价规则没有触发警告

**诊断**：

```bash
# 检查规则文件
cat data/insurance_rules_sample.yaml

# 使用 check-rules 命令检测规则冲突
python -m src.cli check-rules
```

### 4. 数据文件格式错误

**症状**：`JSONDecodeError` 或 YAML 解析错误

**解决方案**：

```bash
# 验证 JSON 格式
python -c "
import json
with open('data/drugs_sample.json') as f:
    json.load(f)
print('JSON 格式正确')
"

# 验证 YAML 格式
python -c "
import yaml
with open('data/insurance_rules_sample.yaml') as f:
    yaml.safe_load(f)
print('YAML 格式正确')
"
```

---

## API 问题

### 1. API 服务启动失败

**症状**：`npm start` 报错或端口被占用

**诊断**：

```bash
# 检查端口占用
netstat -ano | findstr :3000

# Windows
netstat -ano | findstr :3000

# Linux/Mac
lsof -i :3000
```

**解决方案**：

```bash
# 杀死占用进程
taskkill /PID <process_id> /F

# 或使用其他端口
PORT=3001 npm start
```

### 2. API 返回 500 错误

**症状**：API 请求返回 500 Internal Server Error

**诊断**：

```bash
# 检查 Python 求解器是否可用
python -c "from ortools.sat.python import cp_model"

# 检查 API 日志
tail -f ts-api/logs/error.log
```

### 3. 前端页面无法加载

**症状**：访问 http://localhost:3000 显示空白

**诊断**：

```bash
# 检查静态文件目录
ls -la ts-api/public/

# 检查 API 是否正常运行
curl http://localhost:3000/api/health
```

### 4. API 请求超时

**症状**：处方求解请求超时

**解决方案**：

```bash
# 增加超时时间（修改 app.ts）
# 或使用 CLI 工具代替
python -m src.cli prescribe --patient-id P001 -o result.json -f json
```

---

## 性能问题

### 1. 求解器运行缓慢

**症状**：处方求解耗时超过 30 秒

**可能原因**：
- 候选药品数量过多
- 约束条件过于复杂
- 求解器参数配置不当

**解决方案**：

```bash
# 减少候选药品数量
python -m src.cli prescribe --patient-id P001 --drugs D001 D002 D003

# 检查求解器配置
cat config.yaml.example
```

### 2. 内存占用过高

**症状**：运行一段时间后内存不足

**诊断**：

```bash
# 监控内存使用
# Windows
powershell "Get-Process python | Select-Object Name, @{N='Mem(MB)';E={[math]::round($_.WorkingSet/1MB,2)}}"

# Linux/Mac
ps aux | grep python
```

### 3. 批量处理效率低

**症状**：批量处理大量请求耗时过长

**解决方案**：

```bash
# 分批处理
# 每次处理 50 条
split -l 50 batch_requests.json batch_part_

# 并行处理（需要修改代码）
```

---

## 日志分析

### 日志文件位置

```
logs/
├── solver.log      # 求解器运行日志
├── error.log       # 错误日志
├── audit.log       # 审计日志
└── batch.log       # 批量处理日志
```

### 查看日志

```bash
# 实时查看求解日志
tail -f logs/solver.log

# 查看最近 100 行错误日志
tail -n 100 logs/error.log

# 搜索错误关键词
grep -i "error\|exception\|failed" logs/error.log

# 统计错误类型
grep "ERROR" logs/error.log | cut -d' ' -f4- | sort | uniq -c
```

### 日志级别

在 `config.yaml` 中配置：

```yaml
logging:
  level: INFO  # DEBUG, INFO, WARNING, ERROR
```

### 常见错误类型

| 错误关键词 | 可能原因 | 解决方案 |
|-----------|---------|---------|
| `ConstraintNotSatisfied` | 约束条件冲突 | 检查规则配置 |
| `TimeoutError` | 求解超时 | 减少候选药品或放宽约束 |
| `FileNotFoundError` | 数据文件缺失 | 检查 data/ 目录 |
| `JSONDecodeError` | 数据格式错误 | 验证 JSON/YAML 文件 |
| `ConnectionRefused` | API 服务未启动 | 运行 `npm start` |

---

## 健康检查

运行系统自检脚本：

```bash
python scripts/health_check.py
```

检查项目：
- [ ] 数据加载正常
- [ ] 约束模型创建成功
- [ ] 求解器可用
- [ ] API 服务可连接

---

## 获取帮助

1. 检查日志文件 `logs/` 目录
2. 运行健康检查 `python scripts/health_check.py`
3. 验证数据文件完整性
4. 查看 [常见问题](./user_guide.md#常见问题)