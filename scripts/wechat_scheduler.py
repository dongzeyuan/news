# -*- coding: utf-8 -*-
"""微信提醒定时检查脚本 - 每30分钟检查一次待发送的提醒"""
import time
import tkinter as tk
from tkinter import messagebox
from datetime import datetime
import os
import sys
import json

# 添加项目根目录到路径
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
sys.path.insert(0, os.path.join(BASE_DIR, 'scripts'))

# 加载配置
CONFIG_PATH = os.path.join(BASE_DIR, 'config', 'wechat_config.json')
with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
    wechat_cfg = json.load(f)

CHECK_INTERVAL = wechat_cfg['scheduler']['check_interval_minutes'] * 60  # 转换为秒

from db_helper import get_db

def check_scheduled_reminders():
    """检查并发送定时提醒"""
    while True:
        try:
            time.sleep(CHECK_INTERVAL)

            conn = get_db()
            now = datetime.now().strftime('%Y-%m-%d %H:%M')

            # 找出需要发送的提醒
            reminders = conn.execute('''
                SELECT * FROM wechat_reminders
                WHERE status = 0 AND send_time IS NOT NULL AND send_time <= ?
            ''', (now,)).fetchall()

            for reminder in reminders:
                reminder_dict = dict(reminder)
                targets = conn.execute(
                    'SELECT * FROM wechat_reminder_targets WHERE reminder_id = ?',
                    (reminder['id'],)
                ).fetchall()
                reminder_dict['targets'] = [dict(t) for t in targets]

                target_names = [t['target_name'] for t in reminder_dict['targets']]
                content = reminder_dict['content']
                required_time = reminder_dict['required_time'] or ''
                send_time = reminder_dict['send_time'] or ''

                # 弹窗提醒
                root = tk.Tk()
                root.withdraw()
                root.attributes('-topmost', True)

                message = f"即将自动发送提醒：\n\n" \
                          f"提醒内容：{content}\n" \
                          f"要求时间：{required_time}\n" \
                          f"发送时间：{send_time}\n" \
                          f"发送对象：{', '.join(target_names)}\n\n" \
                          f"点击\"确定\"开始发送，点击\"取消\"取消发送。"

                result = messagebox.askokcancel("微信提醒发送确认", message)

                if result:
                    from wechat_sender import send_reminder
                    success, msg = send_reminder(reminder_dict, reminder_dict['targets'])

                    if success:
                        conn.execute('UPDATE wechat_reminders SET status = 1 WHERE id = ?', (reminder['id'],))
                        for t in targets:
                            conn.execute(
                                'UPDATE wechat_reminder_targets SET status = 1, sent_at = datetime("now") WHERE id = ?',
                                (t['id'],)
                            )
                        conn.commit()
                    else:
                        print(f"发送失败: {msg}")
                else:
                    print(f"用户取消发送提醒 {reminder['id']}")

                root.destroy()
                conn.close()

        except Exception as e:
            print(f"检查定时提醒出错: {e}")
            time.sleep(60)

if __name__ == "__main__":
    print("微信提醒定时检查服务已启动，每30分钟检查一次...")
    print("按 Ctrl+C 停止服务")
    check_scheduled_reminders()