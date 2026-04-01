# -*- coding: utf-8 -*-
"""督办提醒 API 蓝图"""
import sys
import os
import json
import logging
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'scripts'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Blueprint, jsonify, request
from db_helper import (
    get_db,
    add_department, get_all_departments, update_department, delete_department,
    add_assignment_v2, get_all_assignments_v2, update_assignment_v2, delete_assignment_v2,
    get_today_pending_assignments_v2, mark_assignment_reminded_v2, get_reminder_logs_v2
)

logger = logging.getLogger(__name__)

# 加载微信配置
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONFIG_PATH = os.path.join(BASE_DIR, 'config', 'wechat_config.json')
with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
    wechat_cfg = json.load(f)

SEARCH_BOX_OFFSET_X = wechat_cfg['wechat']['search_box_offset_x']
SEARCH_BOX_OFFSET_Y = wechat_cfg['wechat']['search_box_offset_y']
INPUT_BOX_OFFSET_X = wechat_cfg['wechat']['input_box_offset_x']
INPUT_BOX_OFFSET_Y = wechat_cfg['wechat']['input_box_offset_y']

# 创建蓝图
supervision_bp = Blueprint('supervision', __name__)

# ========== 扁平化分配表 API ==========
@supervision_bp.route('/api/supervision/assignments', methods=['GET', 'POST'])
def supervision_assignments():
    """获取或创建分配（扁平化单表）"""
    if request.method == 'GET':
        assignments = get_all_assignments_v2()
        return jsonify(assignments)
    else:
        data = request.json
        task_code = data.get('task_code', '').strip()
        task_name = data.get('task_name', '').strip()
        dept_name = data.get('dept_name', '').strip()
        due_date = data.get('due_date', '').strip()
        remark = data.get('remark', '').strip()

        if not task_code or not task_name or not dept_name or not due_date:
            return jsonify({'error': '事项编号、名称、科室和截止日期不能为空'}), 400

        new_id = add_assignment_v2(task_code, task_name, dept_name, due_date, 'pending', remark)
        return jsonify({'id': new_id}), 201

@supervision_bp.route('/api/supervision/assignments/<int:assignment_id>', methods=['PUT', 'DELETE'])
def supervision_assignment_detail(assignment_id):
    """更新或删除分配"""
    if request.method == 'PUT':
        data = request.json
        due_date = data.get('due_date', '').strip()
        status = data.get('status', '').strip()
        remark = data.get('remark', '')

        if not due_date and not status and remark is None:
            return jsonify({'error': '截止日期、状态或备注不能为空'}), 400

        update_assignment_v2(
            assignment_id,
            due_date if due_date else None,
            status if status else None,
            remark if remark is not None else None
        )
        return jsonify({'status': 'ok'})
    else:
        delete_assignment_v2(assignment_id)
        return jsonify({'status': 'ok'})

# ========== 科室管理 ==========
@supervision_bp.route('/api/supervision/departments', methods=['GET', 'POST'])
def supervision_departments():
    """获取或创建科室"""
    if request.method == 'GET':
        depts = get_all_departments()
        return jsonify(depts)
    else:
        data = request.json
        dept_name = data.get('dept_name', '').strip()
        wechat_name = data.get('wechat_name', '').strip()
        if not dept_name or not wechat_name:
            return jsonify({'error': '科室名称和微信名不能为空'}), 400
        new_id = add_department(dept_name, wechat_name)
        return jsonify({'id': new_id, 'dept_name': dept_name, 'wechat_name': wechat_name}), 201

@supervision_bp.route('/api/supervision/departments/<int:dept_id>', methods=['PUT', 'DELETE'])
def supervision_department_detail(dept_id):
    """更新或删除科室"""
    if request.method == 'PUT':
        data = request.json
        dept_name = data.get('dept_name', '').strip()
        wechat_name = data.get('wechat_name', '').strip()
        if not dept_name or not wechat_name:
            return jsonify({'error': '科室名称和微信名不能为空'}), 400
        update_department(dept_id, dept_name, wechat_name)
        return jsonify({'status': 'ok'})
    else:
        delete_department(dept_id)
        return jsonify({'status': 'ok'})

# ========== 今日提醒 ==========
@supervision_bp.route('/api/supervision/pending', methods=['GET'])
def supervision_pending():
    """获取今日待提醒"""
    assignments = get_today_pending_assignments_v2()
    return jsonify(assignments)

# ========== 手动触发发送 ==========
@supervision_bp.route('/api/supervision/send-now', methods=['POST'])
def supervision_send_now():
    """手动触发发送今日提醒"""
    import threading
    import time
    import pyperclip
    import pyautogui
    import pygetwindow as gw

    def get_wechat_window():
        for win in gw.getWindowsWithTitle('微信'):
            if win.title == '微信':
                return win
        return None

    def activate_wechat():
        pyautogui.hotkey('ctrl', 'alt', 'w')
        time.sleep(3)

    def send_to_wechat(contact_name, message, activate=True):
        if activate:
            activate_wechat()
            win = get_wechat_window()
            if not win:
                return False, "未找到微信窗口"
        else:
            win = get_wechat_window()
            if not win:
                activate_wechat()
                win = get_wechat_window()
                if not win:
                    return False, "未找到微信窗口"

        search_x = win.left + SEARCH_BOX_OFFSET_X
        search_y = win.top + SEARCH_BOX_OFFSET_Y
        input_x = win.left + INPUT_BOX_OFFSET_X
        input_y = win.top + INPUT_BOX_OFFSET_Y

        pyautogui.click(search_x, search_y)
        time.sleep(0.5)
        pyautogui.click(search_x, search_y)
        time.sleep(0.5)

        pyperclip.copy(contact_name)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.5)

        pyautogui.press('enter')
        time.sleep(0.5)

        pyautogui.click(input_x, input_y)
        time.sleep(0.5)

        pyperclip.copy(message)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.5)

        pyautogui.press('enter')
        return True, "发送成功"

    def do_send():
        try:
            assignments = get_today_pending_assignments_v2()
            if not assignments:
                logger.info("今日无需要提醒的事项")
                return

            logger.info(f"找到 {len(assignments)} 条待提醒记录")

            # 按科室分组（按微信名）
            groups = {}
            for a in assignments:
                # 优先使用微信名，否则使用科室名
                key = a.get('wechat_name') or a['dept_name']
                if key not in groups:
                    groups[key] = {'dept_name': a['dept_name'], 'assign_ids': [], 'tasks': [], 'remarks': []}
                groups[key]['assign_ids'].append(a['id'])
                groups[key]['tasks'].append({'name': a['task_name'], 'due': str(a['due_date'])})
                if a.get('remark'):
                    groups[key]['remarks'].append(a['remark'])

            logger.info(f"按科室分组: {list(groups.keys())}")

            for i, (wechat_name, data) in enumerate(groups.items()):
                logger.info(f"正在发送至: {wechat_name}")
                # 生成消息
                tasks = data['tasks']
                dept_name = data['dept_name']
                task_count = len(tasks)
                remarks = data.get('remarks', [])
                lines = [f"【工作提醒】"]
                lines.append(f"您科室今日有{task_count}项工作事项即将到期，请及时处理：")
                for idx, t in enumerate(tasks, 1):
                    lines.append(f"{idx}. 事项名称：{t['name']}")
                    lines.append(f"截止时间：{t['due']}")
                # 添加备注（如果有）
                for remark in remarks:
                    if remark:
                        lines.append(remark)
                lines.append("请务必于今日完成并反馈办理情况，收到请回复。")
                msg = "\n".join(lines)
                logger.info(f"消息内容: {msg[:50]}...")

                try:
                    # 第一次发送时激活窗口，后续不再重复激活
                    success, result = send_to_wechat(wechat_name, msg, activate=(i==0))
                    logger.info(f"发送结果: {success}, {result}")
                    if success:
                        for aid in data['assign_ids']:
                            mark_assignment_reminded_v2(aid)
                        logger.info(f"{data['dept_name']}: 发送成功")
                    else:
                        logger.error(f"{data['dept_name']}: 发送失败 - {result}")
                except Exception as e:
                    logger.error(f"发送异常: {e}")

        except Exception as e:
            logger.error(f"do_send 异常: {e}")

    # 后台执行
    thread = threading.Thread(target=do_send)
    thread.daemon = True
    thread.start()

    return jsonify({'status': 'started', 'message': '发送任务已启动'})

# ========== 单独发送某项提醒 ==========
@supervision_bp.route('/api/supervision/send-one/<int:assignment_id>', methods=['POST'])
def supervision_send_one(assignment_id):
    """单独发送某项提醒"""
    import threading
    import time
    import pyperclip
    import pyautogui
    import pygetwindow as gw

    def get_wechat_window():
        for win in gw.getWindowsWithTitle('微信'):
            if win.title == '微信':
                return win
        return None

    def activate_wechat():
        pyautogui.hotkey('ctrl', 'alt', 'w')
        time.sleep(3)

    def send_to_wechat(contact_name, message, activate=True):
        if activate:
            activate_wechat()
            win = get_wechat_window()
            if not win:
                return False, "未找到微信窗口"
        else:
            win = get_wechat_window()
            if not win:
                activate_wechat()
                win = get_wechat_window()
                if not win:
                    return False, "未找到微信窗口"

        search_x = win.left + SEARCH_BOX_OFFSET_X
        search_y = win.top + SEARCH_BOX_OFFSET_Y
        input_x = win.left + INPUT_BOX_OFFSET_X
        input_y = win.top + INPUT_BOX_OFFSET_Y

        pyautogui.click(search_x, search_y)
        time.sleep(0.5)
        pyautogui.click(search_x, search_y)
        time.sleep(0.5)

        pyperclip.copy(contact_name)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.5)

        pyautogui.press('enter')
        time.sleep(0.5)

        pyautogui.click(input_x, input_y)
        time.sleep(0.5)

        pyperclip.copy(message)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.5)

        pyautogui.press('enter')
        return True, "发送成功"

    # 获取分配记录
    conn = get_db()
    row = conn.execute('''
        SELECT a.id, a.task_code, a.task_name, a.dept_name, a.due_date, d.wechat_name, a.remark
        FROM supervision_assignments a
        LEFT JOIN supervision_departments d ON a.dept_name = d.dept_name
        WHERE a.id = ?
    ''', (assignment_id,)).fetchone()
    conn.close()

    if not row:
        return jsonify({'error': '未找到该事项'}), 404

    assignment = dict(row)
    wechat_name = assignment.get('wechat_name') or assignment['dept_name']

    # 生成消息
    lines = [f"【工作提醒】"]
    lines.append("您科室今日有1项工作事项即将到期，请及时处理：")
    lines.append(f"1. 事项名称：{assignment['task_name']}")
    lines.append(f"截止时间：{assignment['due_date']}")
    if assignment.get('remark'):
        lines.append(assignment['remark'])
    lines.append("请务必于今日完成并反馈办理情况，收到请回复。")
    msg = "\n".join(lines)

    # 发送
    success, result = send_to_wechat(wechat_name, msg, activate=True)

    if success:
        mark_assignment_reminded_v2(assignment_id)
        return jsonify({'message': f'已发送给 {wechat_name}'})
    else:
        return jsonify({'error': result}), 500

# ========== 日志查询 ==========
@supervision_bp.route('/api/supervision/logs', methods=['GET'])
def supervision_logs():
    """获取发送日志"""
    logs = get_reminder_logs_v2()
    return jsonify(logs)