# -*- coding: utf-8 -*-
"""微信提醒 API 蓝图"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'scripts'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Blueprint, jsonify, request
from datetime import datetime
from db_helper import get_db

# 创建蓝图
reminders_bp = Blueprint('reminders', __name__)

@reminders_bp.route('/api/wechat-reminders', methods=['GET', 'POST'])
def wechat_reminders():
    """获取或创建微信提醒"""
    conn = get_db()
    if request.method == 'GET':
        reminders = conn.execute('SELECT * FROM wechat_reminders ORDER BY created_at DESC').fetchall()
        result = []
        for r in reminders:
            reminder = dict(r)
            targets = conn.execute('SELECT * FROM wechat_reminder_targets WHERE reminder_id = ?', (r['id'],)).fetchall()
            reminder['targets'] = [dict(t) for t in targets]
            result.append(reminder)
        conn.close()
        return jsonify(result)
    else:
        data = request.get_json()
        content = data.get('content', '').strip()
        required_time = data.get('required_time', '').strip()
        targets = data.get('targets', [])
        send_time = data.get('send_time', '').strip()

        if not content:
            return jsonify({'error': '提醒内容不能为空'}), 400

        cursor = conn.execute(
            'INSERT INTO wechat_reminders (content, required_time, send_time, status) VALUES (?, ?, ?, ?)',
            (content, required_time, send_time, 0 if send_time else -1)
        )
        reminder_id = cursor.lastrowid

        for target_name in targets:
            if target_name.strip():
                conn.execute(
                    'INSERT INTO wechat_reminder_targets (reminder_id, target_name, status) VALUES (?, ?, 0)',
                    (reminder_id, target_name.strip())
                )

        conn.commit()
        conn.close()
        return jsonify({'id': reminder_id}), 201

@reminders_bp.route('/api/wechat-reminders/<int:reminder_id>', methods=['DELETE'])
def delete_wechat_reminder(reminder_id):
    """删除微信提醒"""
    try:
        conn = get_db()
        conn.execute('DELETE FROM wechat_reminder_targets WHERE reminder_id = ?', (reminder_id,))
        conn.execute('DELETE FROM wechat_reminders WHERE id = ?', (reminder_id,))
        conn.commit()
        conn.close()
        return jsonify({'status': 'ok'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@reminders_bp.route('/api/wechat-reminders/<int:reminder_id>/send-now', methods=['POST'])
def send_wechat_reminder_now(reminder_id):
    """立即发送提醒"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'scripts'))
    from wechat_sender import send_reminder
    conn = get_db()
    reminder = conn.execute('SELECT * FROM wechat_reminders WHERE id = ?', (reminder_id,)).fetchone()
    if not reminder:
        conn.close()
        return jsonify({'error': '提醒不存在'}), 404

    targets = conn.execute('SELECT * FROM wechat_reminder_targets WHERE reminder_id = ?', (reminder_id,)).fetchall()
    conn.close()

    success, message = send_reminder(dict(reminder), [dict(t) for t in targets])

    if success:
        conn = get_db()
        conn.execute('UPDATE wechat_reminders SET status = 1 WHERE id = ?', (reminder_id,))
        for t in targets:
            conn.execute('UPDATE wechat_reminder_targets SET status = 1, sent_at = datetime("now") WHERE id = ?', (t['id'],))
        conn.commit()
        conn.close()
        return jsonify({'status': 'ok', 'message': message})
    else:
        return jsonify({'error': message}), 500

@reminders_bp.route('/api/wechat-reminders/pending', methods=['GET'])
def get_pending_reminders():
    """获取待发送的定时提醒"""
    conn = get_db()
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    reminders = conn.execute('''
        SELECT * FROM wechat_reminders
        WHERE status = 0 AND send_time IS NOT NULL AND send_time <= ?
        ORDER BY send_time ASC
    ''', (now,)).fetchall()
    result = []
    for r in reminders:
        reminder = dict(r)
        targets = conn.execute('SELECT * FROM wechat_reminder_targets WHERE reminder_id = ?', (r['id'],)).fetchall()
        reminder['targets'] = [dict(t) for t in targets]
        result.append(reminder)
    conn.close()
    return jsonify(result)

@reminders_bp.route('/api/wechat-reminder-templates', methods=['GET', 'POST'])
def wechat_reminder_templates():
    """获取或创建消息模板"""
    conn = get_db()
    if request.method == 'GET':
        templates = conn.execute('SELECT * FROM wechat_reminder_templates ORDER BY id').fetchall()
        conn.close()
        return jsonify([dict(t) for t in templates])
    else:
        data = request.get_json()
        name = data.get('name', '').strip()
        content_template = data.get('content_template', '').strip()
        if not name or not content_template:
            return jsonify({'error': '模板名称和内容不能为空'}), 400
        cursor = conn.execute('INSERT INTO wechat_reminder_templates (name, content_template) VALUES (?, ?)', (name, content_template))
        conn.commit()
        conn.close()
        return jsonify({'id': cursor.lastrowid}), 201

@reminders_bp.route('/api/wechat-reminder-templates/<int:template_id>', methods=['DELETE'])
def delete_wechat_reminder_template(template_id):
    """删除消息模板"""
    conn = get_db()
    conn.execute('DELETE FROM wechat_reminder_templates WHERE id = ?', (template_id,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'ok'})
