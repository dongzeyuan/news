# -*- coding: utf-8 -*-
"""统一日志配置模块"""
import os
import logging
import logging.handlers
from datetime import datetime
from config_loader import get_config


def setup_logging(app_name=None, log_level=None, console_output=None):
    """
    统一日志配置
    
    Args:
        app_name: 应用名称，用于日志文件名，如果为None则从配置读取
        log_level: 日志级别，如果为None则从配置读取
        console_output: 是否输出到控制台，如果为None则从配置读取
    """
    # 从配置读取参数
    if app_name is None:
        app_name = get_config('app.name', 'province_news')
    if log_level is None:
        log_level_str = get_config('logging.log_level', 'INFO')
        log_level = getattr(logging, log_level_str.upper(), logging.INFO)
    if console_output is None:
        console_output = get_config('logging.console_output', True)
    
    # 创建logs目录
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    log_dir = get_config('logging.log_dir', 'logs')
    log_dir = os.path.join(BASE_DIR, log_dir)
    os.makedirs(log_dir, exist_ok=True)
    
    # 日志文件名（按月分割）
    log_file = os.path.join(log_dir, f'{app_name}_{datetime.now().strftime("%Y%m")}.log')
    
    # 从配置读取日志格式
    log_format = get_config('logging.log_format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    date_format = get_config('logging.date_format', '%Y-%m-%d %H:%M:%S')
    
    # 创建formatter
    formatter = logging.Formatter(log_format, datefmt=date_format)
    
    # 配置根logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # 清除现有的handler（避免重复）
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # 从配置读取备份天数
    backup_count = get_config('logging.backup_count', 30)
    
    # 文件处理器（按日期滚动）
    file_handler = logging.handlers.TimedRotatingFileHandler(
        log_file, 
        when='midnight', 
        interval=1, 
        backupCount=backup_count, 
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(log_level)
    root_logger.addHandler(file_handler)
    
    # 控制台处理器（开发环境）
    if console_output:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.setLevel(log_level)
        root_logger.addHandler(console_handler)
    
    # 禁用第三方库的冗余日志
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)
    logging.getLogger('apscheduler').setLevel(logging.WARNING)
    
    # 设置SQLite日志级别
    logging.getLogger('sqlite3').setLevel(logging.WARNING)
    
    root_logger.info(f"日志系统初始化完成，日志文件: {log_file}, 日志级别: {logging.getLevelName(log_level)}")
    return root_logger


def get_logger(name):
    """
    获取指定名称的logger
    
    Args:
        name: logger名称，通常是模块名 __name__
    
    Returns:
        logging.Logger: 配置好的logger实例
    """
    return logging.getLogger(name)


def set_log_level(level_name):
    """
    动态设置日志级别
    
    Args:
        level_name: 日志级别名称，如 'DEBUG', 'INFO', 'WARNING', 'ERROR'
    """
    level = getattr(logging, level_name.upper(), logging.INFO)
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    for handler in root_logger.handlers:
        handler.setLevel(level)
    
    root_logger.info(f"日志级别已设置为: {level_name}")


def add_file_handler(file_path, level=logging.INFO, formatter=None):
    """
    添加额外的文件处理器
    
    Args:
        file_path: 日志文件路径
        level: 日志级别
        formatter: 自定义formatter，默认为None使用默认formatter
    """
    # 确保目录存在
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    root_logger = logging.getLogger()
    
    # 创建文件处理器
    file_handler = logging.FileHandler(file_path, encoding='utf-8')
    file_handler.setLevel(level)
    
    if formatter is None:
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    
    root_logger.info(f"添加额外日志文件: {file_path}")


# 默认初始化
if __name__ != '__main__':
    # 自动初始化日志系统（如果未初始化）
    root_logger = logging.getLogger()
    if not root_logger.handlers:
        # 根据环境变量设置日志级别
        env_level = os.getenv('LOG_LEVEL', 'INFO').upper()
        log_level = getattr(logging, env_level, logging.INFO)
        
        # 是否输出到控制台
        console_output = os.getenv('LOG_CONSOLE', 'true').lower() == 'true'
        
        setup_logging(
            app_name='province_news',
            log_level=log_level,
            console_output=console_output
        )