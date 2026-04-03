# -*- coding: utf-8 -*-
"""统一路径管理模块（Windows环境专用）"""
import os
import sys


def get_project_root():
    """获取项目根目录绝对路径"""
    # 当前文件所在目录（scripts目录）
    scripts_dir = os.path.dirname(os.path.abspath(__file__))
    # 项目根目录（scripts的父目录）
    project_root = os.path.dirname(scripts_dir)
    return project_root


def get_config_dir():
    """获取配置目录绝对路径"""
    project_root = get_project_root()
    return os.path.join(project_root, 'config')


def get_data_dir():
    """获取数据目录绝对路径"""
    project_root = get_project_root()
    return os.path.join(project_root, 'data')


def get_logs_dir():
    """获取日志目录绝对路径"""
    project_root = get_project_root()
    return os.path.join(project_root, 'logs')


def get_web_dir():
    """获取web目录绝对路径"""
    project_root = get_project_root()
    return os.path.join(project_root, 'web')


def get_api_dir():
    """获取api目录绝对路径"""
    web_dir = get_web_dir()
    return os.path.join(web_dir, 'api')


def setup_sys_path():
    """设置系统路径（避免重复添加）"""
    project_root = get_project_root()
    scripts_dir = os.path.join(project_root, 'scripts')
    web_dir = os.path.join(project_root, 'web')
    
    # 只添加一次，避免重复
    paths_to_add = []
    
    # 添加scripts目录
    if scripts_dir not in sys.path:
        paths_to_add.append(scripts_dir)
    
    # 添加web目录（用于导入api模块）
    if web_dir not in sys.path:
        paths_to_add.append(web_dir)
    
    # 添加到sys.path开头
    for path in paths_to_add:
        sys.path.insert(0, path)
    
    return paths_to_add


# 预计算常用路径（提高性能）
PROJECT_ROOT = get_project_root()
CONFIG_DIR = get_config_dir()
DATA_DIR = get_data_dir()
LOGS_DIR = get_logs_dir()
WEB_DIR = get_web_dir()
API_DIR = get_api_dir()
SCRIPTS_DIR = os.path.join(PROJECT_ROOT, 'scripts')

# 导出常用路径
__all__ = [
    'PROJECT_ROOT',
    'CONFIG_DIR',
    'DATA_DIR',
    'LOGS_DIR',
    'WEB_DIR',
    'API_DIR',
    'SCRIPTS_DIR',
    'get_project_root',
    'get_config_dir',
    'get_data_dir',
    'get_logs_dir',
    'get_web_dir',
    'get_api_dir',
    'setup_sys_path'
]