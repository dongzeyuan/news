# -*- coding: utf-8 -*-
"""待办/指令集锦 API 蓝图"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'scripts'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Blueprint, jsonify, request
from db_helper import get_db

# 创建蓝图
todos_bp = Blueprint('todos', __name__)

@todos_bp.route('/api/todos', methods=['GET', 'POST'])
def todos():
    """获取或创建待办事项"""
    with get_db() as conn:
        if request.method == 'GET':
            todos = conn.execute('''
                SELECT id, content, status, created_at
                FROM todos
                ORDER BY status ASC, created_at DESC
            ''').fetchall()
            return jsonify([dict(t) for t in todos])
        else:
            data = request.json
            content = data.get('content', '').strip()
            if not content:
                return jsonify({'error': '内容不能为空'}), 400
            cursor = conn.execute('INSERT INTO todos (content) VALUES (?)', (content,))
            conn.commit()
            new_id = cursor.lastrowid
            return jsonify({'id': new_id, 'content': content, 'status': 0}), 201

@todos_bp.route('/api/todos/<int:todo_id>', methods=['PUT'])
def update_todo(todo_id):
    """更新待办事项"""
    with get_db() as conn:
        data = request.json
        status = data.get('status')
        content = data.get('content', '').strip()

        if status is None and not content:
            return jsonify({'error': 'status or content required'}), 400

        if content:
            if status is not None:
                conn.execute('UPDATE todos SET content = ?, status = ? WHERE id = ?', (content, status, todo_id))
            else:
                conn.execute('UPDATE todos SET content = ? WHERE id = ?', (content, todo_id))
        else:
            conn.execute('UPDATE todos SET status = ? WHERE id = ?', (status, todo_id))
        conn.commit()
        return jsonify({'status': 'ok'})

@todos_bp.route('/api/todos/<int:todo_id>', methods=['DELETE'])
def delete_todo(todo_id):
    """删除待办事项"""
    with get_db() as conn:
        conn.execute('DELETE FROM todos WHERE id = ?', (todo_id,))
        conn.commit()
        return jsonify({'status': 'ok'})

    # ========== 助手指令 API ==========
@todos_bp.route('/api/prompts', methods=['GET', 'POST'])
def prompts():
    """获取或创建指令"""
    with get_db() as conn:
        if request.method == 'GET':
            prompts = conn.execute('SELECT id, name, content, created_at FROM prompts ORDER BY id').fetchall()
            return jsonify([dict(p) for p in prompts])
        else:
            data = request.json
            name = data.get('name', '').strip()
            content = data.get('content', '').strip()
            if not name or not content:
                return jsonify({'error': '指令名称和内容不能为空'}), 400
            cursor = conn.execute('INSERT INTO prompts (name, content) VALUES (?, ?)', (name, content))
            conn.commit()
            new_id = cursor.lastrowid
            return jsonify({'id': new_id, 'name': name, 'content': content}), 201

@todos_bp.route('/api/prompts/<int:prompt_id>', methods=['PUT', 'DELETE'])
def prompt_detail(prompt_id):
    """更新或删除指令"""
    with get_db() as conn:
        if request.method == 'PUT':
            data = request.json
            name = data.get('name', '').strip()
            content = data.get('content', '').strip()
            if not name or not content:
                return jsonify({'error': '指令名称和内容不能为空'}), 400
            conn.execute('UPDATE prompts SET name = ?, content = ? WHERE id = ?', (name, content, prompt_id))
            conn.commit()
            return jsonify({'status': 'ok'})
        else:
            conn.execute('DELETE FROM prompts WHERE id = ?', (prompt_id,))
            conn.commit()
            return jsonify({'status': 'ok'})
