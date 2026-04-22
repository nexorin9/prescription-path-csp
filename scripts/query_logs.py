# -*- coding: utf-8 -*-
"""
日志查询 CLI 工具
支持查询求解器日志、错误日志、审计日志
"""

import argparse
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from collections import defaultdict

# 添加 src 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))


def get_logs_dir() -> Path:
    """获取日志目录"""
    return project_root / "logs"


def read_log_file(file_path: Path) -> List[Dict[str, Any]]:
    """读取日志文件（支持 .log 和 .log.N 轮转文件）"""
    logs = []
    if not file_path.exists():
        return logs

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    # 尝试直接解析为 JSON
                    log_entry = json.loads(line)
                    logs.append(log_entry)
                except json.JSONDecodeError:
                    # 如果失败，尝试找到 JSON 部分（logging 格式: "... - INFO - {json}")
                    json_start = line.find('{')
                    if json_start != -1:
                        json_str = line[json_start:]
                        try:
                            log_entry = json.loads(json_str)
                            logs.append(log_entry)
                        except json.JSONDecodeError:
                            # 忽略无法解析的行
                            continue
                    else:
                        # 忽略无法解析的行
                        continue
    except Exception as e:
        print(f"读取日志文件失败: {file_path}, 错误: {e}")

    return logs


def read_all_rotated_logs(base_path: Path) -> List[Dict[str, Any]]:
    """读取所有轮转日志文件"""
    all_logs = []

    # 主日志文件
    all_logs.extend(read_log_file(base_path))

    # 轮转日志文件 (.log.1, .log.2, ...)
    if base_path.exists():
        for i in range(1, 100):
            rotated_path = Path(str(base_path) + f".{i}")
            if rotated_path.exists():
                all_logs.extend(read_log_file(rotated_path))
            else:
                break

    return all_logs


def filter_logs(
    logs: List[Dict[str, Any]],
    event_type: Optional[str] = None,
    patient_id: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    status: Optional[str] = None,
    search_text: Optional[str] = None
) -> List[Dict[str, Any]]:
    """过滤日志"""
    filtered = logs

    if event_type:
        filtered = [l for l in filtered if l.get("event") == event_type]

    if patient_id:
        filtered = [l for l in filtered if l.get("patient_id") == patient_id]

    if start_time:
        filtered = [
            l for l in filtered
            if datetime.fromisoformat(l.get("timestamp", "2000-01-01")) >= start_time
        ]

    if end_time:
        filtered = [
            l for l in filtered
            if datetime.fromisoformat(l.get("timestamp", "2000-01-01")) <= end_time
        ]

    if status:
        filtered = [l for l in filtered if l.get("status") == status]

    if search_text:
        search_lower = search_text.lower()
        filtered = [
            l for l in filtered
            if search_lower in json.dumps(l, ensure_ascii=False).lower()
        ]

    return filtered


def query_solver_logs(args) -> None:
    """查询求解器日志"""
    logs_dir = get_logs_dir()
    solver_log = logs_dir / "solver.log"

    logs = read_all_rotated_logs(solver_log)
    logs = filter_logs(
        logs,
        event_type="solver_run",
        patient_id=args.patient_id,
        start_time=args.start_time,
        end_time=args.end_time,
        status=args.status,
        search_text=args.search
    )

    # 排序（按时间倒序）
    logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

    # 限制数量
    if args.limit:
        logs = logs[:args.limit]

    if args.output_format == "json":
        print(json.dumps(logs, ensure_ascii=False, indent=2))
    else:
        if not logs:
            print("没有找到匹配的求解器日志")
            return

        print("=" * 80)
        print(f"求解器日志 (共 {len(logs)} 条)")
        print("=" * 80)

        for log in logs:
            timestamp = log.get("timestamp", "")
            patient_name = log.get("patient_name", "")
            solve_time = log.get("solve_time_ms", 0)
            status = log.get("status", "")
            safe = log.get("safe_count", 0)
            warning = log.get("warning_count", 0)
            contra = log.get("contraindicated_count", 0)

            status_symbol = "✓" if status == "success" else "✗"

            print(f"\n{status_symbol} [{timestamp}]")
            print(f"  患者: {patient_name}")
            print(f"  求解时间: {solve_time}ms")
            print(f"  安全: {safe}, 警告: {warning}, 禁忌: {contra}")


def query_error_logs(args) -> None:
    """查询错误日志"""
    logs_dir = get_logs_dir()
    error_log = logs_dir / "error.log"

    logs = read_all_rotated_logs(error_log)
    logs = filter_logs(
        logs,
        event_type="error",
        start_time=args.start_time,
        end_time=args.end_time,
        search_text=args.search
    )

    # 排序
    logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

    if args.limit:
        logs = logs[:args.limit]

    if args.output_format == "json":
        print(json.dumps(logs, ensure_ascii=False, indent=2))
    else:
        if not logs:
            print("没有找到匹配的错误日志")
            return

        print("=" * 80)
        print(f"错误日志 (共 {len(logs)} 条)")
        print("=" * 80)

        for log in logs:
            timestamp = log.get("timestamp", "")
            error_type = log.get("error_type", "")
            error_message = log.get("error_message", "")
            context = log.get("context", {})

            print(f"\n✗ [{timestamp}] {error_type}")
            print(f"  错误: {error_message}")
            if context:
                print(f"  上下文: {json.dumps(context, ensure_ascii=False)}")


def query_audit_logs(args) -> None:
    """查询审计日志"""
    logs_dir = get_logs_dir()
    audit_log = logs_dir / "audit.log"

    logs = read_all_rotated_logs(audit_log)
    logs = filter_logs(
        logs,
        event_type="audit",
        start_time=args.start_time,
        end_time=args.end_time,
        search_text=args.search
    )

    # 排序
    logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

    if args.limit:
        logs = logs[:args.limit]

    if args.output_format == "json":
        print(json.dumps(logs, ensure_ascii=False, indent=2))
    else:
        if not logs:
            print("没有找到匹配的审计日志")
            return

        print("=" * 80)
        print(f"审计日志 (共 {len(logs)} 条)")
        print("=" * 80)

        for log in logs:
            timestamp = log.get("timestamp", "")
            user_name = log.get("user_name", "")
            action = log.get("action", "")
            target_type = log.get("target_type", "")
            target_id = log.get("target_id", "")

            print(f"\n• [{timestamp}]")
            print(f"  用户: {user_name}")
            print(f"  操作: {action}")
            print(f"  目标: {target_type} / {target_id}")


def show_statistics(args) -> None:
    """显示日志统计信息"""
    logs_dir = get_logs_dir()

    # 读取所有日志
    solver_logs = read_all_rotated_logs(logs_dir / "solver.log")
    error_logs = read_all_rotated_logs(logs_dir / "error.log")
    audit_logs = read_all_rotated_logs(logs_dir / "audit.log")

    # 过滤时间范围
    if args.start_time:
        solver_logs = [l for l in solver_logs if datetime.fromisoformat(l.get("timestamp", "2000-01-01")) >= args.start_time]
        error_logs = [l for l in error_logs if datetime.fromisoformat(l.get("timestamp", "2000-01-01")) >= args.start_time]
        audit_logs = [l for l in audit_logs if datetime.fromisoformat(l.get("timestamp", "2000-01-01")) >= args.start_time]

    if args.end_time:
        solver_logs = [l for l in solver_logs if datetime.fromisoformat(l.get("timestamp", "2000-01-01")) <= args.end_time]
        error_logs = [l for l in error_logs if datetime.fromisoformat(l.get("timestamp", "2000-01-01")) <= args.end_time]
        audit_logs = [l for l in audit_logs if datetime.fromisoformat(l.get("timestamp", "2000-01-01")) <= args.end_time]

    print("=" * 80)
    print("日志统计信息")
    print("=" * 80)
    print(f"\n求解器日志: {len(solver_logs)} 条")
    print(f"错误日志: {len(error_logs)} 条")
    print(f"审计日志: {len(audit_logs)} 条")

    if solver_logs:
        print("\n【求解器统计】")
        success_count = sum(1 for l in solver_logs if l.get("status") == "success")
        error_count = sum(1 for l in solver_logs if l.get("status") == "error")
        print(f"  成功: {success_count}")
        print(f"  失败: {error_count}")

        total_time = sum(l.get("solve_time_ms", 0) for l in solver_logs)
        avg_time = total_time / len(solver_logs) if solver_logs else 0
        print(f"  平均求解时间: {avg_time:.1f}ms")

        total_safe = sum(l.get("safe_count", 0) for l in solver_logs)
        total_warning = sum(l.get("warning_count", 0) for l in solver_logs)
        total_contra = sum(l.get("contraindicated_count", 0) for l in solver_logs)
        print(f"  安全药品总数: {total_safe}")
        print(f"  警告药品总数: {total_warning}")
        print(f"  禁忌药品总数: {total_contra}")

    if error_logs:
        print("\n【错误类型统计】")
        error_types = defaultdict(int)
        for log in error_logs:
            error_types[log.get("error_type", "Unknown")] += 1
        for error_type, count in sorted(error_types.items(), key=lambda x: x[1], reverse=True):
            print(f"  {error_type}: {count}")

    if audit_logs:
        print("\n【审计操作统计】")
        actions = defaultdict(int)
        for log in audit_logs:
            actions[log.get("action", "Unknown")] += 1
        for action, count in sorted(actions.items(), key=lambda x: x[1], reverse=True):
            print(f"  {action}: {count}")


def main():
    parser = argparse.ArgumentParser(
        description="日志查询工具",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        "--start-time", "-s",
        type=lambda x: datetime.fromisoformat(x),
        help="开始时间 (ISO 格式: YYYY-MM-DD 或 YYYY-MM-DDTHH:MM:SS)"
    )
    parser.add_argument(
        "--end-time", "-e",
        type=lambda x: datetime.fromisoformat(x),
        help="结束时间 (ISO 格式: YYYY-MM-DD 或 YYYY-MM-DDTHH:MM:SS)"
    )
    parser.add_argument(
        "--output-format", "-f",
        choices=["text", "json"],
        default="text",
        help="输出格式 (默认: text)"
    )
    parser.add_argument(
        "--limit", "-n",
        type=int,
        help="限制返回条数"
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # solver 子命令
    solver_parser = subparsers.add_parser("solver", help="查询求解器日志")
    solver_parser.add_argument("--patient-id", "-p", type=str, help="患者ID")
    solver_parser.add_argument("--status", type=str, choices=["success", "error", "timeout"], help="运行状态")
    solver_parser.add_argument("--search", type=str, help="搜索文本")

    # error 子命令
    error_parser = subparsers.add_parser("error", help="查询错误日志")
    error_parser.add_argument("--search", type=str, help="搜索文本")

    # audit 子命令
    audit_parser = subparsers.add_parser("audit", help="查询审计日志")
    audit_parser.add_argument("--search", type=str, help="搜索文本")

    # stats 子命令
    stats_parser = subparsers.add_parser("stats", help="显示日志统计")

    args = parser.parse_args()

    if args.command == "solver":
        query_solver_logs(args)
    elif args.command == "error":
        query_error_logs(args)
    elif args.command == "audit":
        query_audit_logs(args)
    elif args.command == "stats":
        show_statistics(args)
    else:
        parser.print_help()
        print("\n示例用法:")
        print("  python scripts/query_logs.py solver")
        print("  python scripts/query_logs.py solver --patient-id P001")
        print("  python scripts/query_logs.py solver --status error")
        print("  python scripts/query_logs.py solver -s 2024-01-01 -e 2024-01-31")
        print("  python scripts/query_logs.py solver -n 10 -f json")
        print("  python scripts/query_logs.py error")
        print("  python scripts/query_logs.py error --search 'timeout'")
        print("  python scripts/query_logs.py audit")
        print("  python scripts/query_logs.py stats")
        print("  python scripts/query_logs.py stats -s 2024-01-01")


if __name__ == "__main__":
    main()
