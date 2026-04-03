# -*- coding: utf-8 -*-
"""配置验证模块"""
import os
import json
import re
from typing import Dict, Any, List, Optional
from config_loader import get_config, get_all_config
from paths import CONFIG_DIR


class ConfigValidator:
    """配置验证器"""
    
    # 配置schema定义
    SCHEMA = {
        'app': {
            'type': 'object',
            'required': True,
            'properties': {
                'name': {'type': 'string', 'required': True, 'min_length': 1},
                'debug': {'type': 'boolean', 'required': True},
                'host': {'type': 'string', 'required': True, 'pattern': r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$|^localhost$'},
                'port': {'type': 'integer', 'required': True, 'minimum': 1, 'maximum': 65535},
                'secret_key': {'type': 'string', 'required': True, 'min_length': 8}
            }
        },
        'database': {
            'type': 'object',
            'required': True,
            'properties': {
                'path': {'type': 'string', 'required': True, 'min_length': 1},
                'max_connections': {'type': 'integer', 'required': True, 'minimum': 1, 'maximum': 100},
                'initial_connections': {'type': 'integer', 'required': True, 'minimum': 1, 'maximum': 20},
                'wal_mode': {'type': 'boolean', 'required': True},
                'foreign_keys': {'type': 'boolean', 'required': True}
            }
        },
        'logging': {
            'type': 'object',
            'required': True,
            'properties': {
                'log_dir': {'type': 'string', 'required': True, 'min_length': 1},
                'log_level': {'type': 'string', 'required': True, 'enum': ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']},
                'console_output': {'type': 'boolean', 'required': True},
                'backup_count': {'type': 'integer', 'required': True, 'minimum': 1, 'maximum': 365},
                'log_format': {'type': 'string', 'required': True, 'min_length': 1},
                'date_format': {'type': 'string', 'required': True, 'min_length': 1}
            }
        },
        'web': {
            'type': 'object',
            'required': True,
            'properties': {
                'homepage_news_limit': {'type': 'integer', 'required': True, 'minimum': 1, 'maximum': 1000},
                'recent_news_days': {'type': 'integer', 'required': True, 'minimum': 1, 'maximum': 30},
                'region_order': {'type': 'array', 'required': True, 'min_items': 1},
                'fetch_task_timeout': {'type': 'integer', 'required': True, 'minimum': 60, 'maximum': 86400}
            }
        },
        'wechat': {
            'type': 'object',
            'required': True,
            'properties': {
                'window_title': {'type': 'string', 'required': True, 'min_length': 1},
                'search_box_offset_x': {'type': 'integer', 'required': True, 'minimum': 0, 'maximum': 1920},
                'search_box_offset_y': {'type': 'integer', 'required': True, 'minimum': 0, 'maximum': 1080},
                'input_box_offset_x': {'type': 'integer', 'required': True, 'minimum': 0, 'maximum': 1920},
                'input_box_offset_y': {'type': 'integer', 'required': True, 'minimum': 0, 'maximum': 1080},
                'window_width': {'type': 'integer', 'required': True, 'minimum': 100, 'maximum': 1920},
                'window_height': {'type': 'integer', 'required': True, 'minimum': 100, 'maximum': 1080},
                'hotkey_activate': {'type': 'array', 'required': True, 'min_items': 1},
                'activation_delay': {'type': 'number', 'required': True, 'minimum': 0, 'maximum': 10},
                'send_delay': {'type': 'number', 'required': True, 'minimum': 0, 'maximum': 5},
                'failsafe': {'type': 'boolean', 'required': True}
            }
        },
        'scheduler': {
            'type': 'object',
            'required': True,
            'properties': {
                'hour': {'type': 'integer', 'required': True, 'minimum': 0, 'maximum': 23},
                'minute': {'type': 'integer', 'required': True, 'minimum': 0, 'maximum': 59},
                'check_window_start': {'type': 'integer', 'required': True, 'minimum': 0, 'maximum': 59},
                'check_window_end': {'type': 'integer', 'required': True, 'minimum': 0, 'maximum': 59},
                'reminder_days_before': {'type': 'integer', 'required': True, 'minimum': 0, 'maximum': 30}
            }
        },
        'message': {
            'type': 'object',
            'required': True,
            'properties': {
                'template': {'type': 'string', 'required': True, 'min_length': 1},
                'task_format': {'type': 'string', 'required': True, 'min_length': 1},
                'remark_format': {'type': 'string', 'required': True, 'min_length': 1},
                'interval_seconds': {'type': 'integer', 'required': True, 'minimum': 1, 'maximum': 60}
            }
        },
        'validation': {
            'type': 'object',
            'required': True,
            'properties': {
                'max_lengths': {'type': 'object', 'required': True},
                'date_format': {'type': 'string', 'required': True, 'min_length': 1},
                'datetime_format': {'type': 'string', 'required': True, 'min_length': 1}
            }
        },
        'fetcher': {
            'type': 'object',
            'required': True,
            'properties': {
                'max_retries': {'type': 'integer', 'required': True, 'minimum': 0, 'maximum': 10},
                'retry_delay': {'type': 'integer', 'required': True, 'minimum': 1, 'maximum': 60},
                'timeout': {'type': 'integer', 'required': True, 'minimum': 1, 'maximum': 300},
                'user_agent': {'type': 'string', 'required': True, 'min_length': 1},
                'concurrent_requests': {'type': 'integer', 'required': True, 'minimum': 1, 'maximum': 20}
            }
        }
    }
    
    @classmethod
    def validate_config(cls, config: Dict[str, Any]) -> List[str]:
        """
        验证配置
        
        Args:
            config: 配置字典
            
        Returns:
            错误消息列表，如果验证通过则返回空列表
        """
        errors = []
        
        # 检查必需的主节
        for section_name, section_schema in cls.SCHEMA.items():
            if section_schema.get('required', False) and section_name not in config:
                errors.append(f"缺少必需的配置节: {section_name}")
                continue
            
            if section_name in config:
                section_errors = cls._validate_section(
                    config[section_name], section_schema, section_name
                )
                errors.extend(section_errors)
        
        return errors
    
    @classmethod
    def _validate_section(cls, section: Any, schema: Dict[str, Any], path: str) -> List[str]:
        """验证配置节"""
        errors = []
        
        # 检查类型
        expected_type = schema.get('type')
        if expected_type:
            type_valid = cls._check_type(section, expected_type)
            if not type_valid:
                errors.append(f"{path}: 期望类型 {expected_type}, 实际类型 {type(section).__name__}")
                return errors  # 类型错误，不再继续验证
        
        # 验证对象属性
        if expected_type == 'object' and isinstance(section, dict):
            properties = schema.get('properties', {})
            
            # 检查必需属性
            for prop_name, prop_schema in properties.items():
                if prop_schema.get('required', False) and prop_name not in section:
                    errors.append(f"{path}.{prop_name}: 必需的属性缺失")
            
            # 验证存在的属性
            for prop_name, prop_value in section.items():
                if prop_name in properties:
                    prop_errors = cls._validate_property(
                        prop_value, properties[prop_name], f"{path}.{prop_name}"
                    )
                    errors.extend(prop_errors)
        
        # 验证数组
        elif expected_type == 'array' and isinstance(section, list):
            min_items = schema.get('min_items')
            if min_items is not None and len(section) < min_items:
                errors.append(f"{path}: 数组长度不能小于 {min_items}")
            
            max_items = schema.get('max_items')
            if max_items is not None and len(section) > max_items:
                errors.append(f"{path}: 数组长度不能大于 {max_items}")
        
        # 验证字符串
        elif expected_type == 'string' and isinstance(section, str):
            min_length = schema.get('min_length')
            if min_length is not None and len(section) < min_length:
                errors.append(f"{path}: 字符串长度不能小于 {min_length}")
            
            max_length = schema.get('max_length')
            if max_length is not None and len(section) > max_length:
                errors.append(f"{path}: 字符串长度不能大于 {max_length}")
            
            pattern = schema.get('pattern')
            if pattern and not re.match(pattern, section):
                errors.append(f"{path}: 字符串格式无效")
            
            enum = schema.get('enum')
            if enum and section not in enum:
                errors.append(f"{path}: 必须是以下值之一: {', '.join(enum)}")
        
        # 验证整数
        elif expected_type == 'integer' and isinstance(section, int):
            minimum = schema.get('minimum')
            if minimum is not None and section < minimum:
                errors.append(f"{path}: 不能小于 {minimum}")
            
            maximum = schema.get('maximum')
            if maximum is not None and section > maximum:
                errors.append(f"{path}: 不能大于 {maximum}")
        
        # 验证数字
        elif expected_type == 'number' and isinstance(section, (int, float)):
            minimum = schema.get('minimum')
            if minimum is not None and section < minimum:
                errors.append(f"{path}: 不能小于 {minimum}")
            
            maximum = schema.get('maximum')
            if maximum is not None and section > maximum:
                errors.append(f"{path}: 不能大于 {maximum}")
        
        # 验证布尔值
        elif expected_type == 'boolean' and not isinstance(section, bool):
            errors.append(f"{path}: 必须是布尔值")
        
        return errors
    
    @classmethod
    def _validate_property(cls, value: Any, schema: Dict[str, Any], path: str) -> List[str]:
        """验证属性"""
        return cls._validate_section(value, schema, path)
    
    @classmethod
    def _check_type(cls, value: Any, expected_type: str) -> bool:
        """检查类型"""
        type_map = {
            'string': str,
            'integer': int,
            'number': (int, float),
            'boolean': bool,
            'array': list,
            'object': dict
        }
        
        expected = type_map.get(expected_type)
        if not expected:
            return True  # 未知类型，跳过检查
        
        if isinstance(expected, tuple):
            return isinstance(value, expected)
        return isinstance(value, expected)
    
    @classmethod
    def validate_file(cls, config_path: Optional[str] = None) -> List[str]:
        """
        验证配置文件
        
        Args:
            config_path: 配置文件路径，如果为None则使用默认路径
            
        Returns:
            错误消息列表
        """
        if config_path is None:
            config_path = os.path.join(CONFIG_DIR, 'app_config.json')
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            return cls.validate_config(config)
        except FileNotFoundError:
            return [f"配置文件不存在: {config_path}"]
        except json.JSONDecodeError as e:
            return [f"配置文件JSON格式错误: {e}"]
        except Exception as e:
            return [f"验证配置文件时出错: {e}"]
    
    @classmethod
    def validate_current_config(cls) -> List[str]:
        """验证当前加载的配置"""
        config = get_all_config()
        return cls.validate_config(config)


# 快捷函数
def validate_config(config: Dict[str, Any]) -> List[str]:
    """验证配置的快捷函数"""
    return ConfigValidator.validate_config(config)


def validate_file(config_path: Optional[str] = None) -> List[str]:
    """验证配置文件的快捷函数"""
    return ConfigValidator.validate_file(config_path)


def validate_current() -> List[str]:
    """验证当前配置的快捷函数"""
    return ConfigValidator.validate_current_config()


def is_valid(config: Dict[str, Any]) -> bool:
    """检查配置是否有效"""
    return len(validate_config(config)) == 0


def is_file_valid(config_path: Optional[str] = None) -> bool:
    """检查配置文件是否有效"""
    return len(validate_file(config_path)) == 0


def is_current_valid() -> bool:
    """检查当前配置是否有效"""
    return len(validate_current()) == 0


if __name__ == '__main__':
    # 测试配置验证
    print("=== 配置验证测试 ===")
    
    # 验证当前配置
    errors = validate_current()
    if errors:
        print("配置验证失败:")
        for error in errors:
            print(f"  - {error}")
    else:
        print("配置验证通过!")
    
    # 验证配置文件
    config_file = os.path.join(CONFIG_DIR, 'app_config.json')
    if os.path.exists(config_file):
        print(f"\n验证配置文件: {config_file}")
        file_errors = validate_file(config_file)
        if file_errors:
            print("配置文件验证失败:")
            for error in file_errors:
                print(f"  - {error}")
        else:
            print("配置文件验证通过!")
    else:
        print(f"\n配置文件不存在: {config_file}")