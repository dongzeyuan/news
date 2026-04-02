# -*- coding: utf-8 -*-
"""微信发送辅助模块"""
import time
import json
import pyperclip
import pyautogui
import pygetwindow as gw
import os
from config_loader import get_config

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 从配置加载微信参数
WECHAT_CONFIG = get_config('wechat', {})
SEARCH_BOX_OFFSET_X = WECHAT_CONFIG.get('search_box_offset_x', 140)
SEARCH_BOX_OFFSET_Y = WECHAT_CONFIG.get('search_box_offset_y', 50)
INPUT_BOX_OFFSET_X = WECHAT_CONFIG.get('input_box_offset_x', 475)
INPUT_BOX_OFFSET_Y = WECHAT_CONFIG.get('input_box_offset_y', 620)
WINDOW_WIDTH = WECHAT_CONFIG.get('window_width', 900)
WINDOW_HEIGHT = WECHAT_CONFIG.get('window_height', 700)
WINDOW_TITLE = WECHAT_CONFIG.get('window_title', '微信')
HOTKEY_ACTIVATE = WECHAT_CONFIG.get('hotkey_activate', ['ctrl', 'alt', 'w'])
ACTIVATION_DELAY = WECHAT_CONFIG.get('activation_delay', 2)
SEND_DELAY = WECHAT_CONFIG.get('send_delay', 0.3)
FAILSAFE = WECHAT_CONFIG.get('failsafe', False)

# 消息模板配置
MESSAGE_CONFIG = get_config('message', {})
MESSAGE_TEMPLATE = MESSAGE_CONFIG.get('template', '')
TASK_FORMAT = MESSAGE_CONFIG.get('task_format', '')
REMARK_FORMAT = MESSAGE_CONFIG.get('remark_format', '')
INTERVAL_SECONDS = MESSAGE_CONFIG.get('interval_seconds', 5)

pyautogui.FAILSAFE = FAILSAFE
pyautogui.PAUSE = SEND_DELAY


def get_wechat_window():
    """获取微信窗口"""
    for win in gw.getWindowsWithTitle('微信'):
        if win.title == '微信':
            return win
    return None


def activate_wechat():
    """激活微信窗口并固定大小"""
    pyautogui.hotkey('ctrl', 'alt', 'w')
    time.sleep(2)

    # 固定窗口大小
    win = get_wechat_window()
    if win:
        win.resizeTo(WINDOW_WIDTH, WINDOW_HEIGHT)
        time.sleep(0.3)


def send_to_wechat(contact_name, message, activate=True):
    """
    发送消息到微信

    Args:
        contact_name: 联系人/科室名称
        message: 消息内容
        activate: 是否激活窗口（首次发送设为True）

    Returns:
        (bool, str): (是否成功, 结果信息)
    """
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

    # 输入联系人
    pyautogui.click(search_x, search_y)
    time.sleep(0.5)
    pyautogui.click(search_x, search_y)
    time.sleep(0.5)
    pyperclip.copy(contact_name)
    pyautogui.hotkey('ctrl', 'v')
    time.sleep(0.5)
    pyautogui.press('enter')
    time.sleep(0.5)

    # 输入消息
    pyautogui.click(input_x, input_y)
    time.sleep(0.5)
    pyperclip.copy(message)
    pyautogui.hotkey('ctrl', 'v')
    time.sleep(0.5)
    pyautogui.press('enter')

    return True, "发送成功"


def build_reminder_message(tasks, dept_name):
    """
    构建提醒消息内容（使用配置模板）

    Args:
        tasks: 任务列表 [{'name': str, 'due': str, 'remark': str}, ...]
        dept_name: 科室名称

    Returns:
        str: 消息内容
    """
    task_count = len(tasks)

    # 构建任务列表字符串
    tasks_str = ""
    for idx, t in enumerate(tasks, 1):
        tasks_str += TASK_FORMAT.format(index=idx, name=t['name'], due=t['due']) + "\n"

    # 构建备注字符串
    remarks_str = ""
    for t in tasks:
        if t.get('remark'):
            remarks_str += REMARK_FORMAT.format(remark=t['remark']) + "\n"

    # 填充模板
    message = MESSAGE_TEMPLATE.format(
        count=task_count,
        tasks=tasks_str.strip(),
        remarks=remarks_str.strip()
    )

    return message


def group_by_wechat(assignments):
    """
    将分配记录按微信名/科室分组

    Args:
        assignments: 分配记录列表，每条包含 dept_name, wechat_name, task_name, due_date, remark 等

    Returns:
        dict: {wechat_name: {dept_name, assign_ids, tasks, remarks}}
    """
    groups = {}
    for a in assignments:
        key = a.get('wechat_name') or a['dept_name']
        if key not in groups:
            groups[key] = {
                'dept_name': a['dept_name'],
                'assign_ids': [],
                'tasks': [],
                'remarks': []
            }
        groups[key]['assign_ids'].append(a['id'])
        groups[key]['tasks'].append({
            'name': a['task_name'],
            'due': str(a['due_date']),
            'remark': a.get('remark', '')
        })
        if a.get('remark'):
            groups[key]['remarks'].append(a['remark'])
    return groups