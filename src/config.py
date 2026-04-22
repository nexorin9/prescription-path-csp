# -*- coding: utf-8 -*-
"""
配置管理系统
支持通过 YAML 配置文件管理药品字典路径、医保规则路径、求解器参数等配置
"""

import os
import yaml
import time
from pathlib import Path
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field


# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# 默认配置文件路径
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.yaml"
EXAMPLE_CONFIG_PATH = PROJECT_ROOT / "config.yaml.example"


@dataclass
class SolverConfig:
    """求解器配置"""
    time_limit_ms: int = 5000          # 求解时间限制（毫秒）
    num_solutions: int = 100           # 返回的最大解数量
    enable_logging: bool = True        # 是否启用日志
    log_level: str = "INFO"            # 日志级别
    parallel_workers: int = 1           # 并行工作线程数


@dataclass
class DataSourceConfig:
    """数据源配置"""
    drug_dict_path: str = "data/drugs_sample.json"        # 药品字典路径
    interaction_dict_path: str = "data/interactions_sample.json"  # 相互作用数据路径
    patient_data_path: str = "data/patients_sample.json"  # 患者数据路径
    insurance_rules_path: str = "data/insurance_rules_sample.yaml"  # 医保规则路径
    test_scenarios_path: str = "data/test_scenarios.json"  # 测试场景路径
    history_data_path: str = "data/history/"              # 历史数据路径


@dataclass
class APIConfig:
    """API服务配置"""
    host: str = "0.0.0.0"              # 监听地址
    port: int = 8080                  # 监听端口
    enable_cors: bool = True           # 是否启用CORS
    api_key_required: bool = False    # 是否需要API Key
    rate_limit_per_minute: int = 60    # 每分钟请求限制


@dataclass
class WebUIConfig:
    """Web前端配置"""
    static_files_path: str = "ts-api/public"  # 静态文件目录
    enable_interaction_checker: bool = True   # 是否启用相互作用查询工具


@dataclass
class SystemConfig:
    """系统配置"""
    log_dir: str = "logs"              # 日志目录
    data_output_dir: str = "data/output"  # 数据输出目录
    temp_dir: str = "tmp"              # 临时文件目录
    max_batch_size: int = 100         # 最大批量处理数量


class Config:
    """
    配置管理类（单例模式）
    支持从 YAML 加载配置、获取配置项、配置热更新
    """

    _instance: Optional["Config"] = None
    _initialized: bool = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._initialized = True
        self._config_file_path: Optional[Path] = None
        self._last_load_time: float = 0
        self._config_data: Dict[str, Any] = {}
        self._hot_reload_callbacks: List[Callable[[Dict[str, Any]], None]] = []

        # 子配置对象
        self.solver: SolverConfig = SolverConfig()
        self.data_source: DataSourceConfig = DataSourceConfig()
        self.api: APIConfig = APIConfig()
        self.web_ui: WebUIConfig = WebUIConfig()
        self.system: SystemConfig = SystemConfig()

        # 尝试从默认配置加载
        if DEFAULT_CONFIG_PATH.exists():
            self.load_config(str(DEFAULT_CONFIG_PATH))

    def load_config(self, config_path: Optional[str] = None) -> None:
        """
        从 YAML 文件加载配置

        Args:
            config_path: 配置文件路径，若为 None 则使用默认路径
        """
        if config_path:
            self._config_file_path = Path(config_path)
        else:
            self._config_file_path = DEFAULT_CONFIG_PATH

        if not self._config_file_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {self._config_file_path}")

        with open(self._config_file_path, 'r', encoding='utf-8') as f:
            self._config_data = yaml.safe_load(f) or {}

        self._apply_config()
        self._last_load_time = time.time()

    def _apply_config(self) -> None:
        """将配置数据应用到各个子配置对象"""
        # 应用求解器配置
        solver_data = self._config_data.get('solver', {})
        self.solver = SolverConfig(
            time_limit_ms=solver_data.get('time_limit_ms', 5000),
            num_solutions=solver_data.get('num_solutions', 100),
            enable_logging=solver_data.get('enable_logging', True),
            log_level=solver_data.get('log_level', 'INFO'),
            parallel_workers=solver_data.get('parallel_workers', 1)
        )

        # 应用数据源配置
        data_source_data = self._config_data.get('data_source', {})
        self.data_source = DataSourceConfig(
            drug_dict_path=data_source_data.get('drug_dict_path', 'data/drugs_sample.json'),
            interaction_dict_path=data_source_data.get('interaction_dict_path', 'data/interactions_sample.json'),
            patient_data_path=data_source_data.get('patient_data_path', 'data/patients_sample.json'),
            insurance_rules_path=data_source_data.get('insurance_rules_path', 'data/insurance_rules_sample.yaml'),
            test_scenarios_path=data_source_data.get('test_scenarios_path', 'data/test_scenarios.json'),
            history_data_path=data_source_data.get('history_data_path', 'data/history/')
        )

        # 应用API配置
        api_data = self._config_data.get('api', {})
        self.api = APIConfig(
            host=api_data.get('host', '0.0.0.0'),
            port=api_data.get('port', 8080),
            enable_cors=api_data.get('enable_cors', True),
            api_key_required=api_data.get('api_key_required', False),
            rate_limit_per_minute=api_data.get('rate_limit_per_minute', 60)
        )

        # 应用Web UI配置
        web_ui_data = self._config_data.get('web_ui', {})
        self.web_ui = WebUIConfig(
            static_files_path=web_ui_data.get('static_files_path', 'ts-api/public'),
            enable_interaction_checker=web_ui_data.get('enable_interaction_checker', True)
        )

        # 应用系统配置
        system_data = self._config_data.get('system', {})
        self.system = SystemConfig(
            log_dir=system_data.get('log_dir', 'logs'),
            data_output_dir=system_data.get('data_output_dir', 'data/output'),
            temp_dir=system_data.get('temp_dir', 'tmp'),
            max_batch_size=system_data.get('max_batch_size', 100)
        )

    def get_config(self, key: Optional[str] = None, default: Any = None) -> Any:
        """
        获取配置项

        Args:
            key: 配置键，支持点号分隔的嵌套键（如 'solver.time_limit_ms'）
                 若为 None，返回全部配置
            default: 默认值，当键不存在时返回

        Returns:
            配置值或默认
        """
        if key is None:
            return self._config_data

        keys = key.split('.')
        value = self._config_data

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def set_config(self, key: str, value: Any) -> None:
        """
        设置配置项（仅影响内存，不持久化）

        Args:
            key: 配置键，支持点号分隔的嵌套键
            value: 配置值
        """
        keys = key.split('.')
        config = self._config_data

        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]

        config[keys[-1]] = value

        # 重新应用配置
        self._apply_config()

        # 触发热更新回调
        self._notify_hot_reload()

    def validate_config(self) -> Dict[str, List[str]]:
        """
        验证配置完整性

        Returns:
            验证结果字典，格式为 {'valid': bool, 'errors': List[str], 'warnings': List[str]}
        """
        errors: List[str] = []
        warnings: List[str] = []

        # 检查必需的数据源路径
        data_root = PROJECT_ROOT

        # 检查药品字典
        drug_path = data_root / self.data_source.drug_dict_path
        if not drug_path.exists():
            errors.append(f"药品字典文件不存在: {self.data_source.drug_dict_path}")

        # 检查相互作用数据
        interaction_path = data_root / self.data_source.interaction_dict_path
        if not interaction_path.exists():
            errors.append(f"相互作用数据文件不存在: {self.data_source.interaction_dict_path}")

        # 检查患者数据
        patient_path = data_root / self.data_source.patient_data_path
        if not patient_path.exists():
            warnings.append(f"患者数据文件不存在: {self.data_source.patient_data_path}")

        # 检查医保规则
        rules_path = data_root / self.data_source.insurance_rules_path
        if not rules_path.exists():
            errors.append(f"医保规则文件不存在: {self.data_source.insurance_rules_path}")

        # 检查求解器参数合理性
        if self.solver.time_limit_ms <= 0:
            errors.append("求解器时间限制必须大于0")
        elif self.solver.time_limit_ms > 60000:
            warnings.append("求解器时间限制超过60秒，可能影响响应速度")

        if self.solver.num_solutions <= 0:
            errors.append("求解器解数量必须大于0")

        if self.solver.log_level not in ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']:
            errors.append(f"无效的日志级别: {self.solver.log_level}")

        # 检查API配置
        if self.api.port <= 0 or self.api.port > 65535:
            errors.append("API端口必须在1-65535之间")

        if self.api.rate_limit_per_minute <= 0:
            errors.append("API限流必须大于0")

        # 检查系统配置
        if self.system.max_batch_size <= 0:
            errors.append("最大批量处理数量必须大于0")

        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }

    def hot_reload(self) -> bool:
        """
        热更新配置（重新加载配置文件）

        Returns:
            是否更新成功
        """
        if self._config_file_path is None:
            return False

        if not self._config_file_path.exists():
            return False

        try:
            self.load_config(str(self._config_file_path))
            return True
        except Exception:
            return False

    def register_hot_reload_callback(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        """
        注册配置热更新回调

        Args:
            callback: 回调函数，接收新配置字典作为参数
        """
        if callback not in self._hot_reload_callbacks:
            self._hot_reload_callbacks.append(callback)

    def unregister_hot_reload_callback(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        """
        取消注册配置热更新回调

        Args:
            callback: 回调函数
        """
        if callback in self._hot_reload_callbacks:
            self._hot_reload_callbacks.remove(callback)

    def _notify_hot_reload(self) -> None:
        """通知所有热更新回调"""
        for callback in self._hot_reload_callbacks:
            try:
                callback(self._config_data)
            except Exception:
                pass  # 忽略回调异常

    def get_config_summary(self) -> Dict[str, Any]:
        """
        获取配置摘要信息

        Returns:
            配置摘要字典
        """
        return {
            'config_file': str(self._config_file_path) if self._config_file_path else None,
            'last_load_time': self._last_load_time,
            'solver': {
                'time_limit_ms': self.solver.time_limit_ms,
                'num_solutions': self.solver.num_solutions,
                'enable_logging': self.solver.enable_logging,
                'log_level': self.solver.log_level
            },
            'data_source': {
                'drug_dict_path': self.data_source.drug_dict_path,
                'interaction_dict_path': self.data_source.interaction_dict_path,
                'insurance_rules_path': self.data_source.insurance_rules_path
            },
            'api': {
                'host': self.api.host,
                'port': self.api.port,
                'rate_limit_per_minute': self.api.rate_limit_per_minute
            }
        }

    def reset(self) -> None:
        """重置配置到默认值（仅内存）"""
        self._config_data = {}
        self._config_file_path = None
        self._last_load_time = 0
        self.solver = SolverConfig()
        self.data_source = DataSourceConfig()
        self.api = APIConfig()
        self.web_ui = WebUIConfig()
        self.system = SystemConfig()


def get_config() -> Config:
    """获取配置单例"""
    return Config()


# 便捷函数
def load_config(config_path: Optional[str] = None) -> None:
    """加载配置"""
    get_config().load_config(config_path)


def get_solver_config() -> SolverConfig:
    """获取求解器配置"""
    return get_config().solver


def get_data_source_config() -> DataSourceConfig:
    """获取数据源配置"""
    return get_config().data_source


def get_api_config() -> APIConfig:
    """获取API配置"""
    return get_config().api


def get_web_ui_config() -> WebUIConfig:
    """获取Web UI配置"""
    return get_config().web_ui


def get_system_config() -> SystemConfig:
    """获取系统配置"""
    return get_config().system


def validate_config() -> Dict[str, List[str]]:
    """验证配置完整性"""
    return get_config().validate_config()