# -*- coding: utf-8 -*-
"""微信发送模块 - 使用pyautogui模拟鼠标键盘操作"""
import time
import os
import json
import pyautogui
import pygetwindow as gw
import pyperclip

# 项目根目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, 'config', 'wechat_config.json')

# 加载配置
with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
    wechat_cfg = json.load(f)

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.3

# 微信窗口位置偏移量
SEARCH_BOX_OFFSET_X = wechat_cfg['wechat']['search_box_offset_x']
SEARCH_BOX_OFFSET_Y = wechat_cfg['wechat']['search_box_offset_y']
INPUT_BOX_OFFSET_X = wechat_cfg['wechat']['input_box_offset_x']
INPUT_BOX_OFFSET_Y = wechat_cfg['wechat']['input_box_offset_y']

WINDOW_TITLE = wechat_cfg['wechat']['window_title']
MESSAGE_TEMPLATE = wechat_cfg['message']['template']
INTERVAL_SECONDS = wechat_cfg['message']['interval_seconds']


def get_wechat_window():
    """获取微信窗口"""
    windows = gw.getWindowsWithTitle("微信")
    if not windows:
        return None
    return windows[0]


def activate_wechat():
    """激活微信窗口 - 使用组合键 Ctrl+Alt+W"""
    pyautogui.hotkey('ctrl', 'alt', 'w')
    time.sleep(3)
    return True


def send_to_wechat(contact_name, message, activate=True):
    """向指定联系人发送消息
    
    Args:
        contact_name: 联系人名称
        message: 消息内容
        activate: 是否激活窗口（第一次发送时为True，后续为False）
    """
    try:
        # 激活微信窗口（仅第一次发送时需要）
        if activate:
            activate_wechat()
            win = get_wechat_window()
            if not win:
                return False, "未找到微信窗口"
        else:
            win = get_wechat_window()
            if not win:
                # 如果窗口不存在，需要重新激活
                activate_wechat()
                win = get_wechat_window()
                if not win:
                    return False, "未找到微信窗口"

        # 计算实际坐标
        search_x = win.left + SEARCH_BOX_OFFSET_X
        search_y = win.top + SEARCH_BOX_OFFSET_Y
        input_x = win.left + INPUT_BOX_OFFSET_X
        input_y = win.top + INPUT_BOX_OFFSET_Y

        # 点击搜索框并聚焦
        pyautogui.click(search_x, search_y)
        time.sleep(0.5)
        pyautogui.click(search_x, search_y)  # 再次点击确保进入搜索模式
        time.sleep(0.5)

        # 输入联系人名称
        pyperclip.copy(contact_name)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.5)

        # 按回车进入聊天
        pyautogui.press('enter')
        time.sleep(0.5)

        # 点击输入框
        pyautogui.click(input_x, input_y)
        time.sleep(0.5)

        # 输入消息
        pyperclip.copy(message)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.5)

        # 发送消息
        pyautogui.press('enter')
        return True, f"已发送消息给 {contact_name}"

    except Exception as e:
        return False, f"发送失败: {str(e)}"


def send_reminder(reminder, targets):
    """
    发送提醒给多个目标

    Args:
        reminder: 提醒 dict，包含 content, required_time 等
        targets: 目标人员列表，每个是 dict，包含 target_name

    Returns:
        (success, message)
    """
    # 构造消息内容
    content = reminder.get('content', '')
    required_time = reminder.get('required_time', '')

    # 使用模板格式
    if required_time:
        message = MESSAGE_TEMPLATE.format(content=content, required_time=required_time)
    else:
        message = f"【提醒】{content}，请尽快安排。"

    # 逐个发送给目标
    results = []
    for i, target in enumerate(targets):
        target_name = target.get('target_name', '')
        if not target_name:
            continue

        # 第一次发送时激活窗口，后续不再重复激活
        success, msg = send_to_wechat(target_name, message, activate=(i==0))
        results.append(f"{target_name}: {msg}")

        # 每个人之间间隔（除了最后一个）
        if i < len(targets) - 1:
            time.sleep(INTERVAL_SECONDS)

    # 判断是否全部成功
    all_success = all('已发送' in r for r in results)
    return all_success, '\n'.join(results)


# 测试用
if __name__ == "__main__":
    print("3秒后向文件传输助手发送测试消息...")
    time.sleep(3)
    test_reminder = {'content': '测试提醒', 'required_time': '今天下午'}
    test_targets = [{'target_name': '文件传输助手'}]
    success, msg = send_reminder(test_reminder, test_targets)
    print(f"结果: {msg}")