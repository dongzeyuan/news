# -*- coding: utf-8 -*-
"""输入验证模块"""
import re
from datetime import datetime
from functools import wraps
from flask import request, jsonify
from config_loader import get_config


def validate_date(date_str, date_format=None):
    """
    验证日期格式
    
    Args:
        date_str: 日期字符串
        date_format: 日期格式，如果为None则从配置读取
    
    Returns:
        bool: 是否有效
    """
    if not date_str:
        return False
    
    if date_format is None:
        date_format = get_config('validation.date_format', '%Y-%m-%d')
    
    try:
        datetime.strptime(date_str, date_format)
        return True
    except ValueError:
        return False


def extract_date(date_str, output_format='%Y-%m-%d'):
    """
    从字符串中提取标准日期
    
    Args:
        date_str: 日期字符串（可能包含其他文本）
        output_format: 输出日期格式
    
    Returns:
        str: 提取的日期字符串，如果未找到则返回空字符串
    """
    if not date_str:
        return ''
    
    import re
    # 匹配YYYY-MM-DD或YYYY.MM.DD格式
    match = re.search(r'\d{4}[-.]\d{2}[-.]\d{2}', date_str)
    if match:
        date_found = match.group().replace('.', '-')
        try:
            # 验证并格式化日期
            dt = datetime.strptime(date_found, '%Y-%m-%d')
            return dt.strftime(output_format)
        except ValueError:
            return ''
    return ''


def validate_datetime(datetime_str, datetime_format=None):
    """
    验证日期时间格式
    
    Args:
        datetime_str: 日期时间字符串
        datetime_format: 日期时间格式，如果为None则从配置读取
    
    Returns:
        bool: 是否有效
    """
    if not datetime_str:
        return False
    
    if datetime_format is None:
        datetime_format = get_config('validation.datetime_format', '%Y-%m-%d %H:%M')
    
    try:
        datetime.strptime(datetime_str, datetime_format)
        return True
    except ValueError:
        return False


def validate_required_fields(fields):
    """
    验证必需字段装饰器
    
    Args:
        fields: 必需字段列表
    
    Returns:
        装饰器函数
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # 支持JSON和表单数据
            if request.is_json:
                data = request.get_json()
            else:
                data = request.form
            
            missing = []
            invalid = []
            
            for field in fields:
                if field not in data or data[field] is None:
                    missing.append(field)
                elif isinstance(data[field], str) and not data[field].strip():
                    missing.append(field)
            
            if missing:
                return jsonify({
                    'error': '缺少必需字段',
                    'missing': missing
                }), 400
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def sanitize_input(input_str, max_length=None, allow_html=False, field_type=None):
    """
    清理输入字符串
    
    Args:
        input_str: 输入字符串
        max_length: 最大长度，如果为None则根据field_type从配置读取
        allow_html: 是否允许HTML，默认为False
        field_type: 字段类型，用于从配置读取最大长度
    
    Returns:
        str: 清理后的字符串，如果无效则返回None
    """
    if input_str is None:
        return None
    
    # 转换为字符串
    if not isinstance(input_str, str):
        input_str = str(input_str)
    
    # 去除首尾空白
    sanitized = input_str.strip()
    
    # 确定最大长度
    if max_length is None and field_type:
        max_lengths = get_config('validation.max_lengths', {})
        max_length = max_lengths.get(field_type, 500)
    elif max_length is None:
        max_length = 500
    
    # 检查长度
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    
    # 如果不允许HTML，移除危险字符
    if not allow_html:
        # 移除HTML标签
        sanitized = re.sub(r'<[^>]*>', '', sanitized)
        # 移除危险字符
        sanitized = re.sub(r'[<>"\']', '', sanitized)
    
    return sanitized if sanitized else None


def validate_email(email):
    """
    验证邮箱格式
    
    Args:
        email: 邮箱地址
    
    Returns:
        bool: 是否有效
    """
    if not email:
        return False
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_phone(phone):
    """
    验证手机号格式（中国手机号）
    
    Args:
        phone: 手机号
    
    Returns:
        bool: 是否有效
    """
    if not phone:
        return False
    
    pattern = r'^1[3-9]\d{9}$'
    return bool(re.match(pattern, phone))


def validate_integer(value, min_value=None, max_value=None):
    """
    验证整数
    
    Args:
        value: 整数值
        min_value: 最小值
        max_value: 最大值
    
    Returns:
        bool: 是否有效
    """
    if value is None:
        return False
    
    try:
        int_value = int(value)
        
        if min_value is not None and int_value < min_value:
            return False
        
        if max_value is not None and int_value > max_value:
            return False
        
        return True
    except (ValueError, TypeError):
        return False


def validate_float(value, min_value=None, max_value=None):
    """
    验证浮点数
    
    Args:
        value: 浮点数值
        min_value: 最小值
        max_value: 最大值
    
    Returns:
        bool: 是否有效
    """
    if value is None:
        return False
    
    try:
        float_value = float(value)
        
        if min_value is not None and float_value < min_value:
            return False
        
        if max_value is not None and float_value > max_value:
            return False
        
        return True
    except (ValueError, TypeError):
        return False


def validate_choice(value, choices):
    """
    验证选择值
    
    Args:
        value: 值
        choices: 可选值列表
    
    Returns:
        bool: 是否有效
    """
    if value is None:
        return False
    
    return value in choices


def validate_json_schema(schema):
    """
    验证JSON schema装饰器
    
    Args:
        schema: JSON schema字典
    
    Returns:
        装饰器函数
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # 对于GET请求，不验证JSON
            if request.method == 'GET':
                return f(*args, **kwargs)
            
            if not request.is_json:
                return jsonify({'error': '请求必须是JSON格式'}), 400
            
            data = request.get_json()
            
            # 简单的schema验证
            errors = []
            
            for field, rules in schema.items():
                # 检查必需字段
                if rules.get('required', False) and field not in data:
                    errors.append(f"字段 '{field}' 是必需的")
                    continue
                
                if field in data:
                    value = data[field]
                    
                    # 类型验证
                    expected_type = rules.get('type')
                    if expected_type:
                        if expected_type == 'string' and not isinstance(value, str):
                            errors.append(f"字段 '{field}' 必须是字符串")
                        elif expected_type == 'integer' and not isinstance(value, int):
                            errors.append(f"字段 '{field}' 必须是整数")
                        elif expected_type == 'number' and not isinstance(value, (int, float)):
                            errors.append(f"字段 '{field}' 必须是数字")
                        elif expected_type == 'boolean' and not isinstance(value, bool):
                            errors.append(f"字段 '{field}' 必须是布尔值")
                        elif expected_type == 'array' and not isinstance(value, list):
                            errors.append(f"字段 '{field}' 必须是数组")
                        elif expected_type == 'object' and not isinstance(value, dict):
                            errors.append(f"字段 '{field}' 必须是对象")
                    
                    # 长度验证
                    if isinstance(value, str):
                        min_length = rules.get('min_length')
                        max_length = rules.get('max_length')
                        
                        if min_length is not None and len(value) < min_length:
                            errors.append(f"字段 '{field}' 长度不能小于 {min_length}")
                        
                        if max_length is not None and len(value) > max_length:
                            errors.append(f"字段 '{field}' 长度不能大于 {max_length}")
                    
                    # 范围验证
                    if isinstance(value, (int, float)):
                        minimum = rules.get('minimum')
                        maximum = rules.get('maximum')
                        
                        if minimum is not None and value < minimum:
                            errors.append(f"字段 '{field}' 不能小于 {minimum}")
                        
                        if maximum is not None and value > maximum:
                            errors.append(f"字段 '{field}' 不能大于 {maximum}")
                    
                    # 模式验证
                    pattern = rules.get('pattern')
                    if pattern and isinstance(value, str):
                        if not re.match(pattern, value):
                            errors.append(f"字段 '{field}' 格式无效")
                    
                    # 枚举验证
                    enum = rules.get('enum')
                    if enum and value not in enum:
                        errors.append(f"字段 '{field}' 必须是以下值之一: {', '.join(map(str, enum))}")
            
            if errors:
                return jsonify({
                    'error': '数据验证失败',
                    'details': errors
                }), 400
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


# 常用的schema定义
SUPERVISION_ASSIGNMENT_SCHEMA = {
    'task_code': {
        'type': 'string',
        'required': True,
        'min_length': 1,
        'max_length': 50
    },
    'task_name': {
        'type': 'string',
        'required': True,
        'min_length': 1,
        'max_length': 200
    },
    'dept_name': {
        'type': 'string',
        'required': True,
        'min_length': 1,
        'max_length': 100
    },
    'due_date': {
        'type': 'string',
        'required': True,
        'pattern': r'^\d{4}-\d{2}-\d{2}$'  # YYYY-MM-DD
    },
    'remark': {
        'type': 'string',
        'required': False,
        'max_length': 500
    }
}

DEPARTMENT_SCHEMA = {
    'dept_name': {
        'type': 'string',
        'required': True,
        'min_length': 1,
        'max_length': 100
    },
    'wechat_name': {
        'type': 'string',
        'required': True,
        'min_length': 1,
        'max_length': 100
    }
}