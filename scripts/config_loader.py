#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一配置加载模块"""
import os
import json
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

class ConfigLoader:
    """配置加载器"""
    
    _instance = None
    _config = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ConfigLoader, cls).__new__(cls)
            cls._instance._load_config()
        return cls._instance
    
    def _load_config(self):
        """加载配置文件"""
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        config_path = os.path.join(BASE_DIR, 'config', 'app_config.json')
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                self._config = json.load(f)
            logger.info(f"配置文件加载成功: {config_path}")
        except FileNotFoundError:
            logger.warning(f"配置文件不存在: {config_path}，使用默认配置")
            self._config = self._get_default_config()
        except json.JSONDecodeError as e:
            logger.error(f"配置文件JSON格式错误: {e}")
            self._config = self._get_default_config()
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            self._config = self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "app": {
                "name": "province_news",
                "debug": True,
                "host": "0.0.0.0",
                "port": 5000,
                "secret_key": "province_news_secret_key_2024"
            },
            "database": {
                "path": "data/news.db",
                "max_connections": 20,
                "initial_connections": 5,
                "wal_mode": True,
                "foreign_keys": True
            },
            "logging": {
                "log_dir": "logs",
                "log_level": "INFO",
                "console_output": True,
                "backup_count": 30,
                "log_format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "date_format": "%Y-%m-%d %H:%M:%S"
            },
            "web": {
                "homepage_news_limit": 200,
                "recent_news_days": 5,
                "region_order": ["华东地区", "西南地区", "华北地区", "华南地区", "华中地区", "东北地区", "西北地区"],
                "fetch_task_timeout": 3600
            },
            "wechat": {
                "window_title": "微信",
                "search_box_offset_x": 140,
                "search_box_offset_y": 50,
                "input_box_offset_x": 475,
                "input_box_offset_y": 620,
                "window_width": 900,
                "window_height": 700,
                "hotkey_activate": ["ctrl", "alt", "w"],
                "activation_delay": 2,
                "send_delay": 0.3,
                "failsafe": False
            },
            "scheduler": {
                "hour": 12,
                "minute": 30,
                "check_window_start": 20,
                "check_window_end": 40,
                "reminder_days_before": 1
            },
            "message": {
                "template": "【工作提醒】\n您科室有{count}项工作事项即将到期，请及时处理：\n{tasks}\n{remarks}\n请尽快完成并反馈办理情况，收到请回复。",
                "task_format": "{index}．{name}\n截止时间：{due}",
                "remark_format": "{remark}",
                "interval_seconds": 5
            },
            "validation": {
                "max_lengths": {
                    "task_code": 50,
                    "task_name": 200,
                    "dept_name": 100,
                    "due_date": 10,
                    "remark": 500,
                    "wechat_name": 100
                },
                "date_format": "%Y-%m-%d",
                "datetime_format": "%Y-%m-%d %H:%M"
            },
            "fetcher": {
                "max_retries": 3,
                "retry_delay": 5,
                "timeout": 30,
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "concurrent_requests": 5
            }
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值
        
        Args:
            key: 配置键，支持点分隔符，如 "app.debug"
            default: 默认值
        
        Returns:
            配置值
        """
        if self._config is None:
            self._load_config()
        
        keys = key.split('.')
        value = self._config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """
        获取配置节
        
        Args:
            section: 配置节名称
        
        Returns:
            配置节字典
        """
        return self.get(section, {})
    
    def reload(self):
        """重新加载配置"""
        self._load_config()
    
    def get_all(self) -> Dict[str, Any]:
        """获取所有配置"""
        if self._config is None:
            self._load_config()
        return self._config.copy()


# 全局配置实例
config = ConfigLoader()

# 快捷函数
def get_config(key: str, default: Any = None) -> Any:
    """获取配置值的快捷函数"""
    return config.get(key, default)

def get_section(section: str) -> Dict[str, Any]:
    """获取配置节的快捷函数"""
    return config.get_section(section)

def reload_config():
    """重新加载配置的快捷函数"""
    config.reload()

def get_all_config() -> Dict[str, Any]:
    """获取所有配置的快捷函数"""
    return config.get_all()


if __name__ == '__main__':
    # 测试配置加载
    import logging
    logging.basicConfig(level=logging.INFO)
    
    print("=== 配置测试 ===")
    print(f"应用名称: {get_config('app.name')}")
    print(f"数据库路径: {get_config('database.path')}")
    print(f"日志级别: {get_config('logging.log_level')}")
    print(f"首页新闻限制: {get_config('web.homepage_news_limit')}")
    print(f"调度器时间: {get_config('scheduler.hour')}:{get_config('scheduler.minute')}")
    
    print("\n=== 完整配置 ===")
    print(json.dumps(get_all_config(), ensure_ascii=False, indent=2))