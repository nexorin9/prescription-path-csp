# -*- coding: utf-8 -*-
"""
日志配置模块
支持记录求解器运行日志、错误日志、审计日志
"""

import os
import sys
import logging
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, List
from logging.handlers import RotatingFileHandler
from functools import wraps

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
LOGS_DIR = PROJECT_ROOT / "logs"
LOGS_DIR.mkdir(exist_ok=True)

# 日志级别配置
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()

# 日志格式
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# 日志文件配置
SOLVER_LOG_FILE = LOGS_DIR / "solver.log"
ERROR_LOG_FILE = LOGS_DIR / "error.log"
AUDIT_LOG_FILE = LOGS_DIR / "audit.log"

# 日志轮转配置
MAX_LOG_SIZE = 10 * 1024 * 1024  # 10MB
BACKUP_COUNT = 5


class ColoredFormatter(logging.Formatter):
    """带颜色的日志格式化器"""

    COLORS = {
        "DEBUG": "\033[36m",    # 青色
        "INFO": "\033[92m",     # 绿色
        "WARNING": "\033[93m", # 黄色
        "ERROR": "\033[91m",    # 红色
        "CRITICAL": "\033[91m\033[1m",  # 红色加粗
    }
    RESET = "\033[0m"

    def format(self, record):
        if hasattr(sys, "_ crayons_disabled") and sys._crayons_disabled:
            return super().format(record)

        levelname = record.levelname
        if levelname in self.COLORS:
            record.levelname = f"{self.COLORS[levelname]}{levelname}{self.RESET}"
            record.msg = f"{self.COLORS[levelname]}{record.msg}{self.RESET}"

        return super().format(record)


class PrescriptionLogger:
    """处方路径求解器日志系统"""

    _instance: Optional["PrescriptionLogger"] = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._initialized = True
        self._setup_loggers()

    def _setup_loggers(self):
        """初始化所有日志器"""
        # 求解器日志器
        self.solver_logger = self._create_file_logger(
            "prescription_solver",
            SOLVER_LOG_FILE,
            "求解器运行日志"
        )

        # 错误日志器
        self.error_logger = self._create_file_logger(
            "prescription_error",
            ERROR_LOG_FILE,
            "错误日志"
        )

        # 审计日志器
        self.audit_logger = self._create_file_logger(
            "prescription_audit",
            AUDIT_LOG_FILE,
            "审计日志"
        )

        # 控制台日志器
        self.console_logger = self._create_console_logger("prescription_console")

    def _create_file_logger(
        self,
        name: str,
        log_file: Path,
        description: str
    ) -> logging.Logger:
        """创建文件日志器（带轮转）"""
        logger = logging.getLogger(name)
        logger.setLevel(getattr(logging, LOG_LEVEL))
        logger.propagate = False

        # 避免重复添加 handler
        if logger.handlers:
            return logger

        # 文件处理器（带轮转）
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=MAX_LOG_SIZE,
            backupCount=BACKUP_COUNT,
            encoding="utf-8"
        )
        file_handler.setLevel(getattr(logging, LOG_LEVEL))

        # 格式化器
        file_formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)
        file_handler.setFormatter(file_formatter)

        logger.addHandler(file_handler)

        return logger

    def _create_console_logger(self, name: str) -> logging.Logger:
        """创建控制台日志器"""
        logger = logging.getLogger(name)
        logger.setLevel(getattr(logging, LOG_LEVEL))
        logger.propagate = False

        if logger.handlers:
            return logger

        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, LOG_LEVEL))

        console_formatter = ColoredFormatter(LOG_FORMAT, datefmt=DATE_FORMAT)
        console_handler.setFormatter(console_formatter)

        logger.addHandler(console_handler)

        return logger

    def log_solver_run(
        self,
        patient_id: str,
        patient_name: str,
        diagnoses: List[str],
        allergies: List[str],
        current_medications: List[str],
        candidate_drugs: List[str],
        solve_time_ms: float,
        solutions_count: int,
        safe_count: int,
        warning_count: int,
        contraindicated_count: int,
        status: str = "success"
    ) -> None:
        """
        记录求解器运行日志

        Args:
            patient_id: 患者ID
            patient_name: 患者姓名
            diagnoses: 诊断列表
            allergies: 过敏列表
            current_medications: 当前用药列表
            candidate_drugs: 候选药品列表
            solve_time_ms: 求解时间（毫秒）
            solutions_count: 解的数量
            safe_count: 安全药品数
            warning_count: 警告药品数
            contraindicated_count: 禁忌药品数
            status: 运行状态 (success/error/timeout)
        """
        log_data = {
            "event": "solver_run",
            "timestamp": datetime.now().isoformat(),
            "patient_id": patient_id,
            "patient_name": patient_name,
            "diagnoses": diagnoses,
            "allergies": allergies,
            "current_medications": current_medications,
            "candidate_drugs_count": len(candidate_drugs),
            "solve_time_ms": round(solve_time_ms, 3),
            "solutions_count": solutions_count,
            "safe_count": safe_count,
            "warning_count": warning_count,
            "contraindicated_count": contraindicated_count,
            "status": status
        }

        log_message = json.dumps(log_data, ensure_ascii=False)

        if status == "error":
            self.error_logger.error(f"求解器运行失败: {log_message}")
        else:
            self.solver_logger.info(log_message)

        self.console_logger.info(
            f"求解完成: 患者 {patient_name}, "
            f"安全药品 {safe_count}, 警告 {warning_count}, "
            f"禁忌 {contraindicated_count}, 耗时 {solve_time_ms:.1f}ms"
        )

    def log_error(
        self,
        error_type: str,
        error_message: str,
        context: Optional[Dict[str, Any]] = None,
        stack_trace: Optional[str] = None
    ) -> None:
        """
        记录错误日志

        Args:
            error_type: 错误类型
            error_message: 错误信息
            context: 错误上下文
            stack_trace: 堆栈跟踪
        """
        log_data = {
            "event": "error",
            "timestamp": datetime.now().isoformat(),
            "error_type": error_type,
            "error_message": error_message,
            "context": context or {},
            "stack_trace": stack_trace
        }

        log_message = json.dumps(log_data, ensure_ascii=False)
        self.error_logger.error(log_message)

        if stack_trace:
            self.error_logger.debug(stack_trace)

    def log_audit(
        self,
        user_id: str,
        user_name: str,
        action: str,
        target_type: str,
        target_id: str,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> None:
        """
        记录审计日志

        Args:
            user_id: 用户ID
            user_name: 用户名
            action: 操作类型 (query/prescribe/batch/history/check_interaction/check_rules)
            target_type: 目标类型 (patient/drug/rule/system)
            target_id: 目标ID
            details: 详细信息
            ip_address: IP 地址
            user_agent: User Agent
        """
        log_data = {
            "event": "audit",
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "user_name": user_name,
            "action": action,
            "target_type": target_type,
            "target_id": target_id,
            "details": details or {},
            "ip_address": ip_address,
            "user_agent": user_agent
        }

        log_message = json.dumps(log_data, ensure_ascii=False)
        self.audit_logger.info(log_message)

    def log_batch_process(
        self,
        batch_id: str,
        total_count: int,
        success_count: int,
        error_count: int,
        total_time_ms: float,
        status: str = "success"
    ) -> None:
        """
        记录批量处理日志

        Args:
            batch_id: 批次ID
            total_count: 总数
            success_count: 成功数
            error_count: 错误数
            total_time_ms: 总耗时（毫秒）
            status: 处理状态
        """
        log_data = {
            "event": "batch_process",
            "timestamp": datetime.now().isoformat(),
            "batch_id": batch_id,
            "total_count": total_count,
            "success_count": success_count,
            "error_count": error_count,
            "total_time_ms": round(total_time_ms, 3),
            "status": status
        }

        log_message = json.dumps(log_data, ensure_ascii=False)
        self.solver_logger.info(log_message)

        self.console_logger.info(
            f"批量处理完成: 批次 {batch_id}, "
            f"成功 {success_count}/{total_count}, "
            f"耗时 {total_time_ms:.1f}ms"
        )


def get_logger() -> PrescriptionLogger:
    """获取日志器单例"""
    return PrescriptionLogger()


def log_solver_run_decorator(func):
    """求解器运行日志装饰器"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        logger = get_logger()
        start_time = time.time()

        patient_info = kwargs.get("patient", None)
        patient_id = getattr(patient_info, "id", "unknown") if patient_info else "unknown"
        patient_name = getattr(patient_info, "name", "未知患者") if patient_info else "未知患者"

        diagnoses = [d.code for d in patient_info.diagnoses] if patient_info else []
        allergies = [a.drug_code for a in patient_info.allergies] if patient_info else []
        current_meds = patient_info.get_current_drug_codes() if patient_info else []

        try:
            result = func(*args, **kwargs)
            solve_time_ms = (time.time() - start_time) * 1000

            summary = result.get("summary", {}) if result else {}
            safe_count = summary.get("safe_count", 0)
            warning_count = summary.get("warning_count", 0)
            contra_count = summary.get("contraindicated_count", 0)

            logger.log_solver_run(
                patient_id=patient_id,
                patient_name=patient_name,
                diagnoses=diagnoses,
                allergies=allergies,
                current_medications=current_meds,
                candidate_drugs=kwargs.get("candidate_drugs", []),
                solve_time_ms=solve_time_ms,
                solutions_count=summary.get("total_candidates", 0),
                safe_count=safe_count,
                warning_count=warning_count,
                contraindicated_count=contra_count,
                status="success"
            )

            return result

        except Exception as e:
            solve_time_ms = (time.time() - start_time) * 1000
            import traceback

            logger.log_error(
                error_type=type(e).__name__,
                error_message=str(e),
                context={
                    "patient_id": patient_id,
                    "function": func.__name__
                },
                stack_trace=traceback.format_exc()
            )

            logger.log_solver_run(
                patient_id=patient_id,
                patient_name=patient_name,
                diagnoses=diagnoses,
                allergies=allergies,
                current_medications=current_meds,
                candidate_drugs=kwargs.get("candidate_drugs", []),
                solve_time_ms=solve_time_ms,
                solutions_count=0,
                safe_count=0,
                warning_count=0,
                contraindicated_count=0,
                status="error"
            )

            raise

    return wrapper


# 全局日志器实例
_default_logger: Optional[PrescriptionLogger] = None


def default_logger() -> PrescriptionLogger:
    """获取默认日志器实例"""
    global _default_logger
    if _default_logger is None:
        _default_logger = get_logger()
    return _default_logger


# 便捷函数
def log_solver_run(*args, **kwargs):
    """记录求解器运行日志"""
    default_logger().log_solver_run(*args, **kwargs)


def log_error(*args, **kwargs):
    """记录错误日志"""
    default_logger().log_error(*args, **kwargs)


def log_audit(*args, **kwargs):
    """记录审计日志"""
    default_logger().log_audit(*args, **kwargs)