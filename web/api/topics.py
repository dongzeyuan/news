# -*- coding: utf-8 -*-
"""报送要点 API 蓝图"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'scripts'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Blueprint, jsonify, request, send_file
from db_helper import get_db
from word_generator import generate_report

# 创建蓝图
topics_bp = Blueprint('topics', __name__)

@topics_bp.route('/api/topics', methods=['GET', 'POST'])
def api_topics():
    """获取或创建报送要点"""
    with get_db() as conn:
        if request.method == 'GET':
            topics = conn.execute('SELECT * FROM report_topics ORDER BY created_at DESC').fetchall()
            return jsonify([dict(t) for t in topics])
        else:
            data = request.json
            cursor = conn.execute(
                'INSERT INTO report_topics (title, department, description) VALUES (?, ?, ?)',
                (data['title'], data['department'], data.get('description', ''))
            )
            conn.commit()
            new_id = cursor.lastrowid
            return jsonify({'id': new_id}), 201

@topics_bp.route('/api/topics/<int:topic_id>/news', methods=['GET', 'POST', 'DELETE'])
def topic_news_handler(topic_id):
    """获取/添加/删除要点的新闻"""
    with get_db() as conn:
        if request.method == 'GET':
            news = conn.execute('''
                SELECT n.id, n.title, n.url, n.province, n.publish_date
                FROM news n
                JOIN topic_news tn ON n.id = tn.news_id
                WHERE tn.topic_id = ?
                ORDER BY n.publish_date DESC
            ''', (topic_id,)).fetchall()
            return jsonify([dict(n) for n in news])
        elif request.method == 'POST':
            data = request.json
            news_id = data.get('news_id')
            if not news_id:
                return jsonify({'error': 'news_id required'}), 400
            conn.execute('INSERT OR IGNORE INTO topic_news (topic_id, news_id) VALUES (?, ?)', (topic_id, news_id))
            conn.commit()
            return jsonify({'status': 'ok'}), 200
        elif request.method == 'DELETE':
            data = request.json
            news_id = data.get('news_id')
            if not news_id:
                return jsonify({'error': 'news_id required'}), 400
            conn.execute('DELETE FROM topic_news WHERE topic_id=? AND news_id=?', (topic_id, news_id))
            conn.commit()
            return jsonify({'status': 'ok'}), 200
        else:
            return jsonify({'error': 'Method not allowed'}), 405

@topics_bp.route('/api/topics/<int:topic_id>', methods=['PUT', 'DELETE'])
def topic_detail(topic_id):
    """更新或删除报送要点"""
    with get_db() as conn:
        if request.method == 'PUT':
            data = request.json
            conn.execute(
                'UPDATE report_topics SET title=?, department=?, description=? WHERE id=?',
                (data['title'], data['department'], data.get('description', ''), topic_id)
            )
            conn.commit()
            return jsonify({'status': 'ok'})
        else:
            conn.execute('DELETE FROM topic_news WHERE topic_id=?', (topic_id,))
            conn.execute('DELETE FROM report_topics WHERE id=?', (topic_id,))
            conn.commit()
            return jsonify({'status': 'ok'})

@topics_bp.route('/api/add_news_to_topic', methods=['POST'])
def add_news_to_topic():
    """添加新闻到要点"""
    data = request.json
    news_id = data.get('news_id')
    title = data.get('title', '').strip()
    department = data.get('department', '').strip()
    description = data.get('description', '').strip()

    if not news_id or not title or not department:
        return jsonify({'error': '新闻ID、要点标题和报送科室不能为空'}), 400

    with get_db() as conn:
        topic = conn.execute('SELECT id FROM report_topics WHERE title = ?', (title,)).fetchone()

        if topic:
            topic_id = topic['id']
        else:
            cursor = conn.execute(
                'INSERT INTO report_topics (title, department, description) VALUES (?, ?, ?)',
                (title, department, description)
            )
            topic_id = cursor.lastrowid

        conn.execute('INSERT OR IGNORE INTO topic_news (topic_id, news_id) VALUES (?, ?)', (topic_id, news_id))
        conn.commit()

        return jsonify({'status': 'ok', 'topic_id': topic_id}), 200

@topics_bp.route('/api/export_word', methods=['POST'])
def export_word():
    """导出Word文档"""
    data = request.json
    topic_ids = data.get('topic_ids', [])
    issue = data.get('issue', '')
    deadline = data.get('deadline', '3月26日（周三）')

    if not topic_ids:
        return "请选择至少一个报送要点", 400

    with get_db() as conn:
        placeholders = ','.join('?' for _ in topic_ids)
        topics = conn.execute(f'SELECT * FROM report_topics WHERE id IN ({placeholders})', topic_ids).fetchall()

        topic_news_map = {}
        for topic in topics:
            news_list = conn.execute('''
                SELECT n.id, n.title, n.url, n.province, n.publish_date
                FROM news n
                JOIN topic_news tn ON n.id = tn.news_id
                WHERE tn.topic_id = ?
                ORDER BY n.publish_date DESC
            ''', (topic['id'],)).fetchall()
            topic_news_map[topic['id']] = news_list

        file_stream = generate_report(topics, topic_news_map, issue, deadline)
        filename = f"政务信息报送要点提示_{issue}.docx"
        return send_file(file_stream, as_attachment=True, download_name=filename, mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
