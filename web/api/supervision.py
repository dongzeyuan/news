# -*- coding: utf-8 -*-
"""督办提醒 API 蓝图"""
import sys
import os
import threading
import json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'scripts'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Blueprint, jsonify, request
from db_helper import (
    get_db,
    get_db_dict,
    create_department, list_departments, update_department, delete_department,
    create_assignment, list_assignments, get_assignment_by_id, get_assignment_with_wechat,
    update_assignment, delete_assignment,
    get_due_today_assignments, mark_as_reminded, list_reminder_logs, get_pending_scheduled
)
from wechat_helper import send_to_wechat, build_reminder_message, group_by_wechat
from logging_config import get_logger
from validators import (
    validate_required_fields, validate_date, sanitize_input,
    SUPERVISION_ASSIGNMENT_SCHEMA, DEPARTMENT_SCHEMA, validate_json_schema
)

logger = get_logger(__name__)

# 加载调度配置
from config_loader import get_config
SCHEDULER_HOUR = get_config('scheduler.hour', 12)
SCHEDULER_MINUTE = get_config('scheduler.minute', 30)

# 创建蓝图
supervision_bp = Blueprint('supervision', __name__)


# ========== 分配管理 API ==========
@supervision_bp.route('/api/supervision/assignments', methods=['GET', 'POST'])
@validate_json_schema(SUPERVISION_ASSIGNMENT_SCHEMA)
def get_or_create_assignment():
    """获取或创建分配"""
    if request.method == 'GET':
        assignments = list_assignments()
        return jsonify(assignments)
    else:
        data = request.json
        
        # 清理输入
        task_code = sanitize_input(data.get('task_code'), max_length=50)
        task_name = sanitize_input(data.get('task_name'), max_length=200)
        dept_name = sanitize_input(data.get('dept_name'), max_length=100)
        due_date = sanitize_input(data.get('due_date'), max_length=10)
        remark = sanitize_input(data.get('remark'), max_length=500)
        
        # 验证日期格式
        if not validate_date(due_date):
            return jsonify({'error': '日期格式无效，请使用YYYY-MM-DD格式'}), 400
        
        new_id = create_assignment(task_code, task_name, dept_name, due_date, 'pending', remark)
        return jsonify({'id': new_id}), 201


@supervision_bp.route('/api/supervision/assignments/<int:assignment_id>', methods=['PUT', 'DELETE'])
def handle_assignment(assignment_id):
    """更新或删除分配"""
    if request.method == 'PUT':
        try:
            if not request.is_json:
                return jsonify({'error': '请求必须是JSON格式'}), 400
            
            data = request.json
            update_kwargs = {}
            
            # 清理和验证输入
            if 'task_name' in data and data['task_name']:
                task_name = sanitize_input(data['task_name'], max_length=200)
                if task_name:
                    update_kwargs['task_name'] = task_name
            
            if 'dept_name' in data and data['dept_name']:
                dept_name = sanitize_input(data['dept_name'], max_length=100)
                if dept_name:
                    update_kwargs['dept_name'] = dept_name
            
            if 'due_date' in data and data['due_date']:
                due_date = sanitize_input(data['due_date'], max_length=10)
                if due_date and validate_date(due_date):
                    update_kwargs['due_date'] = due_date
                elif due_date:
                    return jsonify({'error': '日期格式无效，请使用YYYY-MM-DD格式'}), 400
            
            if 'status' in data and data['status']:
                status = sanitize_input(data['status'], max_length=20)
                if status:
                    update_kwargs['status'] = status
            
            if 'remark' in data:
                remark = sanitize_input(data['remark'], max_length=500)
                if remark is not None:
                    update_kwargs['remark'] = remark
            
            if 'schedule_time' in data and data['schedule_time']:
                schedule_time = sanitize_input(data['schedule_time'], max_length=16)
                if schedule_time:
                    update_kwargs['schedule_time'] = schedule_time
            
            if 'schedule_status' in data and data['schedule_status']:
                schedule_status = sanitize_input(data['schedule_status'], max_length=20)
                if schedule_status:
                    update_kwargs['schedule_status'] = schedule_status

            update_assignment(assignment_id, **update_kwargs)
            return jsonify({'status': 'ok'})
        except Exception as e:
            logger.error(f'更新分配失败: {e}')
            return jsonify({'error': str(e)}), 500
    else:
        delete_assignment(assignment_id)
        return jsonify({'status': 'ok'})


# ========== 定时任务管理 ==========
@supervision_bp.route('/api/supervision/assignments/<int:assignment_id>/schedule', methods=['POST'])
def set_schedule(assignment_id):
    """设置定时发送"""
    from datetime import datetime, timedelta

    assignment = get_assignment_by_id(assignment_id)
    if not assignment:
        return jsonify({'error': '事项不存在'}), 404

    due_date = assignment['due_date']
    due = datetime.strptime(due_date, '%Y-%m-%d')
    schedule_dt = due - timedelta(days=1)
    schedule_time = schedule_dt.strftime('%Y-%m-%d') + f' {SCHEDULER_HOUR}:{SCHEDULER_MINUTE:02d}'

    update_assignment(assignment_id, schedule_time=schedule_time, schedule_status='pending')
    return jsonify({'status': 'ok', 'schedule_time': schedule_time})


@supervision_bp.route('/api/supervision/assignments/<int:assignment_id>/schedule', methods=['DELETE'])
def cancel_schedule(assignment_id):
    """取消定时发送"""
    with get_db_dict() as conn:
        conn.execute('UPDATE supervision_assignments SET schedule_time = NULL, schedule_status = NULL WHERE id = ?', (assignment_id,))
        conn.commit()
    return jsonify({'status': 'ok'})


    # ========== 科室管理 ==========
@supervision_bp.route('/api/supervision/departments', methods=['GET', 'POST'])
@validate_json_schema(DEPARTMENT_SCHEMA)
def get_or_create_department():
    """获取或创建科室"""
    if request.method == 'GET':
        depts = list_departments()
        return jsonify(depts)
    else:
        data = request.json
        
        # 清理输入
        dept_name = sanitize_input(data.get('dept_name'), max_length=100)
        wechat_name = sanitize_input(data.get('wechat_name'), max_length=100)
        
        new_id = create_department(dept_name, wechat_name)
        return jsonify({'id': new_id, 'dept_name': dept_name, 'wechat_name': wechat_name}), 201


@supervision_bp.route('/api/supervision/departments/<int:dept_id>', methods=['PUT', 'DELETE'])
def handle_department(dept_id):
    """更新或删除科室"""
    if request.method == 'PUT':
        if not request.is_json:
            return jsonify({'error': '请求必须是JSON格式'}), 400
        
        data = request.json
        
        # 清理和验证输入
        dept_name = sanitize_input(data.get('dept_name'), max_length=100)
        wechat_name = sanitize_input(data.get('wechat_name'), max_length=100)
        
        if not dept_name or not wechat_name:
            return jsonify({'error': '科室名称和微信名不能为空'}), 400
        
        update_department(dept_id, dept_name, wechat_name)
        return jsonify({'status': 'ok'})
    else:
        delete_department(dept_id)
        return jsonify({'status': 'ok'})


# ========== 今日提醒 ==========
@supervision_bp.route('/api/supervision/pending', methods=['GET'])
def get_pending():
    """获取今日待提醒"""
    assignments = get_due_today_assignments()
    return jsonify(assignments)


# ========== 手动触发发送 ==========
@supervision_bp.route('/api/supervision/send-now', methods=['POST'])
def send_daily_reminder():
    """手动触发发送今日提醒"""
    def do_send():
        try:
            assignments = get_due_today_assignments()
            if not assignments:
                logger.info("今日无需要提醒的事项")
                return

            logger.info(f"找到 {len(assignments)} 条待提醒记录")
            groups = group_by_wechat(assignments)
            logger.info(f"按科室分组: {list(groups.keys())}")

            for i, (wechat_name, data) in enumerate(groups.items()):
                logger.info(f"正在发送至: {wechat_name}")
                msg = build_reminder_message(data['tasks'], data['dept_name'])
                logger.info(f"消息内容: {msg[:50]}...")

                try:
                    success, result = send_to_wechat(wechat_name, msg, activate=(i==0))
                    logger.info(f"发送结果: {success}, {result}")
                    if success:
                        for aid in data['assign_ids']:
                            mark_as_reminded(aid)
                        logger.info(f"{data['dept_name']}: 发送成功")
                    else:
                        logger.error(f"{data['dept_name']}: 发送失败 - {result}")
                except Exception as e:
                    logger.error(f"发送异常: {e}")

        except Exception as e:
            logger.error(f"do_send 异常: {e}")

    thread = threading.Thread(target=do_send, daemon=True)
    thread.start()

    return jsonify({'status': 'started', 'message': '发送任务已启动'})


# ========== 单独发送 ==========
@supervision_bp.route('/api/supervision/send-one/<int:assignment_id>', methods=['POST'])
def send_single_reminder(assignment_id):
    """单独发送某项提醒"""
    assignment = get_assignment_with_wechat(assignment_id)

    if not assignment:
        return jsonify({'error': '未找到该事项'}), 404

    wechat_name = assignment.get('wechat_name') or assignment['dept_name']
    msg = build_reminder_message(
        [{'name': assignment['task_name'], 'due': str(assignment['due_date'])}],
        assignment['dept_name']
    )

    success, result = send_to_wechat(wechat_name, msg, activate=True)

    if success:
        mark_as_reminded(assignment_id)
        return jsonify({'message': f'已发送给 {wechat_name}'})
    else:
        return jsonify({'error': result}), 500


# ========== 日志查询 ==========
@supervision_bp.route('/api/supervision/logs', methods=['GET'])
def get_logs():
    """获取发送日志"""
    logs = list_reminder_logs()
    return jsonify(logs)