# -*- coding: utf-8 -*-
"""重点工作/标签 API 蓝图"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'scripts'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Blueprint, jsonify, request
from db_helper import get_db

# 创建蓝图
tasks_bp = Blueprint('tasks', __name__)

@tasks_bp.route('/api/key_tasks', methods=['GET', 'POST'])
def key_tasks():
    """获取或创建重点工作"""
    conn = get_db()
    if request.method == 'GET':
        tasks = conn.execute('SELECT * FROM key_tasks ORDER BY sort_order ASC, created_at DESC').fetchall()
        result = []
        for t in tasks:
            task = dict(t)
            nodes = conn.execute('SELECT * FROM task_nodes WHERE task_id = ? ORDER BY node_date ASC', (t['id'],)).fetchall()
            task['nodes'] = [dict(n) for n in nodes]
            tags = conn.execute('''
                SELECT kt.* FROM task_tags kt
                JOIN task_tag_relations ktr ON kt.id = ktr.tag_id
                WHERE ktr.task_id = ?
            ''', (t['id'],)).fetchall()
            task['tags'] = [dict(tag) for tag in tags]
            result.append(task)
        conn.close()
        return jsonify(result)
    else:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Invalid JSON'}), 400

        cursor = conn.execute('''
            INSERT INTO key_tasks (name, progress, sort_order)
            VALUES (?, ?, ?)
        ''', (data.get('name', ''), data.get('progress', ''), data.get('sort_order', 0)))
        task_id = cursor.lastrowid

        if 'nodes' in data and data['nodes']:
            for node in data['nodes']:
                conn.execute('''
                    INSERT INTO task_nodes (task_id, node_date, description, progress)
                    VALUES (?, ?, ?, ?)
                ''', (task_id, node.get('date', ''), node.get('description', ''), node.get('progress', '')))

        if 'tag_ids' in data and data['tag_ids']:
            for tag_id in data['tag_ids']:
                conn.execute('INSERT INTO task_tag_relations (task_id, tag_id) VALUES (?, ?)', (task_id, tag_id))

        conn.commit()
        conn.close()
        return jsonify({'id': task_id}), 201

@tasks_bp.route('/api/key_tasks/<int:task_id>', methods=['PUT', 'DELETE'])
def key_task_detail(task_id):
    """更新或删除重点工作"""
    conn = get_db()
    if request.method == 'PUT':
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Invalid JSON'}), 400

        conn.execute('''
            UPDATE key_tasks SET name = ?, progress = ?, sort_order = ?
            WHERE id = ?
        ''', (data.get('name', ''), data.get('progress', ''), data.get('sort_order', 0), task_id))

        if 'nodes' in data and data['nodes']:
            conn.execute('DELETE FROM task_nodes WHERE task_id = ?', (task_id,))
            for node in data['nodes']:
                conn.execute('''
                    INSERT INTO task_nodes (task_id, node_date, description, progress)
                    VALUES (?, ?, ?, ?)
                ''', (task_id, node.get('date', ''), node.get('description', ''), node.get('progress', '')))

        if 'tag_ids' in data and data['tag_ids']:
            conn.execute('DELETE FROM task_tag_relations WHERE task_id = ?', (task_id,))
            for tag_id in data['tag_ids']:
                conn.execute('INSERT INTO task_tag_relations (task_id, tag_id) VALUES (?, ?)', (task_id, tag_id))

        conn.commit()
        conn.close()
        return jsonify({'status': 'ok'})
    else:
        conn.execute('DELETE FROM key_tasks WHERE id = ?', (task_id,))
        conn.execute('DELETE FROM task_nodes WHERE task_id = ?', (task_id,))
        conn.execute('DELETE FROM task_tag_relations WHERE task_id = ?', (task_id,))
        conn.commit()
        conn.close()
        return jsonify({'status': 'ok'})

@tasks_bp.route('/api/task_tags', methods=['GET', 'POST'])
def task_tags():
    """获取或创建任务标签"""
    conn = get_db()
    if request.method == 'GET':
        tags = conn.execute('SELECT * FROM task_tags ORDER BY name').fetchall()
        conn.close()
        return jsonify([dict(t) for t in tags])
    else:
        data = request.json
        cursor = conn.execute('INSERT INTO task_tags (name, color) VALUES (?, ?)',
                             (data['name'], data.get('color', '#3f51b5')))
        conn.commit()
        conn.close()
        return jsonify({'id': cursor.lastrowid}), 201

@tasks_bp.route('/api/task_tags/<int:tag_id>', methods=['DELETE'])
def delete_task_tag(tag_id):
    """删除任务标签"""
    conn = get_db()
    conn.execute('DELETE FROM task_tags WHERE id = ?', (tag_id,))
    conn.execute('DELETE FROM task_tag_relations WHERE tag_id = ?', (tag_id,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'ok'})
