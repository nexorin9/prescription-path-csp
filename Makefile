.PHONY: help install dev test lint format clean build run-cli run-api health-check benchmark

help:
	@echo "处方路径约束求解器 - 常用命令"
	@echo ""
	@echo "make install       安装项目依赖"
	@echo "make dev          安装开发依赖"
	@echo "make test         运行所有测试"
	@echo "make lint         运行代码风格检查"
	@echo "make format       格式化代码"
	@echo "make clean        清理缓存和构建产物"
	@echo "make build        构建项目"
	@echo "make run-cli      运行 CLI 工具"
	@echo "make run-api      运行 API 服务"
	@echo "make health-check 运行系统健康检查"
	@echo "make benchmark    运行性能基准测试"

install:
	pip install -r requirements.txt

dev:
	pip install -r requirements.txt
	pip install pytest pytest-cov flake8 black mypy

test:
	cd prescription-path-csp && pytest tests/ -v

lint:
	flake8 src/ tests/
	mypy src/

format:
	black src/ tests/

clean:
	rm -rf __pycache__
	rm -rf .pytest_cache
	rm -rf .mypy_cache
	rm -rf .ruff_cache
	rm -rf build dist *.egg-info
	rm -rf src/__pycache__ src/*/__pycache__
	rm -rf tests/__pycache__
	rm -rf ts-cli/dist ts-cli/node_modules/.cache
	rm -rf ts-api/dist ts-api/node_modules/.cache
	find . -name "*.pyc" -delete
	find . -name "*.pyo" -delete

build:
	cd ts-cli && npm run build
	cd ts-api && npm run build

run-cli:
	python -m src.cli --help

run-api:
	cd ts-api && npm run dev

health-check:
	python scripts/health_check.py

benchmark:
	python scripts/benchmark.py