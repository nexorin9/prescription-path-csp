#!/bin/bash
# 运行系统自检脚本

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT" || exit 1

echo "========================================"
echo "运行系统自检"
echo "========================================"

# 运行 Python 健康检查
python scripts/health_check.py
EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo ""
    echo "所有检查通过！"
else
    echo ""
    echo "部分检查失败，请查看上述错误信息"
fi

exit $EXIT_CODE