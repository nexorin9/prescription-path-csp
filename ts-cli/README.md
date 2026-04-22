# 处方路径约束求解器 CLI

TypeScript/Node.js 跨平台命令行工具，调用 Python 求解器进行处方路径分析。

## 安装

```bash
# 安装依赖
npm install

# 编译 TypeScript
npm run build
```

## 使用方法

```bash
# 编译并运行
npm run dev -- prescribe --patient-id P001

# 列出所有药品
npm start -- list-drugs

# 检查药物相互作用
npm start -- check-interaction --drug-a D001 --drug-b D002

# JSON 格式输出
npm start -- prescribe --patient-id P001 --output-format json

# 指定过敏药品
npm start -- prescribe --patient-id P001 --allergies D003,D005

# 指定当前用药
npm start -- prescribe --patient-id P001 --current-meds D007,D011
```

## 命令

### prescribe

查询安全处方路径。

```bash
npx ts-node src/index.ts prescribe [options]
```

选项：
- `--patient-id <id>` - 患者ID
- `--diagnosis <code>` - 诊断代码
- `--allergies <codes>` - 过敏药品代码（逗号分隔）
- `--current-meds <codes>` - 当前用药代码（逗号分隔）
- `--drugs <codes...>` - 候选药品代码列表
- `--output <path>` - 输出文件路径
- `--output-format <format>` - 输出格式 (text|json)

### list-drugs

列出所有可用药品。

```bash
npx ts-node src/index.ts list-drugs [options]
```

选项：
- `--output-format <format>` - 输出格式 (text|json)

### check-interaction

检查两种药物的相互作用。

```bash
npx ts-node src/index.ts check-interaction --drug-a <code> --drug-b <code> [options]
```

选项：
- `--drug-a <code>` - 药品A代码（必填）
- `--drug-b <code>` - 药品B代码（必填）
- `--output-format <format>` - 输出格式 (text|json)

## 系统要求

- Node.js >= 16
- Python >= 3.8
- Python 依赖：ortools, pyyaml, pytest

## 项目结构

```
ts-cli/
├── package.json
├── tsconfig.json
├── README.md
└── src/
    ├── index.ts          # CLI 主入口
    ├── prescribe.ts      # 处方命令
    ├── list-drugs.ts     # 药品列表命令
    └── check-interaction.ts  # 相互作用检查命令
```

## 许可

MIT
