# 处方路径约束求解器 - 全栈部署
# Node.js API 服务 + Python 求解器

FROM node:20-alpine AS api

WORKDIR /app

# 安装 Python 和依赖
RUN apk add --no-cache python3 py3-pip

# 复制 package.json
COPY ts-api/package*.json ./

# 安装 Node.js 依赖
RUN npm ci --only=production

# 复制 TypeScript 源码
COPY ts-api/src ./src
COPY ts-api/tsconfig.json ./

# 编译 TypeScript
RUN npm run build

# 复制 Python 求解器
COPY src ./src
COPY requirements.txt ./

# 安装 Python 依赖
RUN pip3 install --no-cache-dir -r requirements.txt

# 复制静态文件
COPY ts-api/public ./public

# 暴露端口
EXPOSE 3000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD node -e "require('http').get('http://localhost:3000/api/health', (r) => process.exit(r.statusCode === 200 ? 0 : 1))"

# 启动命令
CMD ["node", "dist/app.js"]