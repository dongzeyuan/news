# -*- coding: utf-8 -*-
"""API 蓝图包"""
from .topics import topics_bp
from .todos import todos_bp
from .tasks import tasks_bp
from .reminders import reminders_bp
from .supervision import supervision_bp

__all__ = ['topics_bp', 'todos_bp', 'tasks_bp', 'reminders_bp', 'supervision_bp']
