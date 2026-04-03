# Province News API 文档

## 概述

Province News 是一个省级新闻抓取和督办提醒系统，提供以下功能：
- 省级新闻抓取和展示
- 督办事项管理
- 微信提醒发送
- 重点工作跟踪

## API 基础信息

- **基础URL**: `http://localhost:5000/api`
- **认证**: 目前无需认证
- **数据格式**: JSON

## API 端点

### 1. 新闻相关

#### 获取首页新闻
- **URL**: `/` (页面)
- **方法**: GET
- **描述**: 获取首页新闻列表页面

#### 启动抓取任务
- **URL**: `/fetch`
- **方法**: POST
- **描述**: 启动后台新闻抓取任务
- **响应**: 
  ```json
  {
    "status": "started",
    "message": "抓取任务已启动，请稍后查看结果"
  }
  ```

#### 获取抓取状态
- **URL**: `/fetch_status`
- **方法**: GET
- **描述**: 获取抓取任务状态
- **响应**:
  ```json
  {
    "running": false,
    "message": "抓取完成，共新增 15 条新闻",
    "total_inserted": 15,
    "start_time": 1712000000,
    "end_time": 1712000100
  }
  ```

### 2. 报送要点 API

#### 获取或创建报送要点
- **URL**: `/topics`
- **方法**: GET, POST
- **GET 响应**:
  ```json
  [
    {
      "id": 1,
      "title": "要点标题",
      "department": "报送科室",
      "description": "描述",
      "created_at": "2024-01-01 10:00:00"
    }
  ]
  ```
- **POST 请求**:
  ```json
  {
    "title": "要点标题",
    "department": "报送科室",
    "description": "描述"
  }
  ```

#### 管理要点新闻
- **URL**: `/topics/{topic_id}/news`
- **方法**: GET, POST, DELETE
- **GET**: 获取要点的新闻列表
- **POST**: 添加新闻到要点
- **DELETE**: 从要点移除新闻

#### 导出Word文档
- **URL**: `/export_word`
- **方法**: POST
- **请求**:
  ```json
  {
    "topic_ids": [1, 2, 3],
    "issue": "第10期",
    "deadline": "3月26日（周三）"
  }
  ```
- **响应**: Word文档文件流

### 3. 待办事项 API

#### 获取或创建待办事项
- **URL**: `/todos`
- **方法**: GET, POST
- **GET 响应**:
  ```json
  [
    {
      "id": 1,
      "content": "待办内容",
      "status": 0,
      "created_at": "2024-01-01 10:00:00"
    }
  ]
  ```

#### 更新待办事项
- **URL**: `/todos/{todo_id}`
- **方法**: PUT
- **请求**:
  ```json
  {
    "status": 1,
    "content": "更新后的内容"
  }
  ```

#### 删除待办事项
- **URL**: `/todos/{todo_id}`
- **方法**: DELETE

### 4. 重点工作 API

#### 获取或创建重点工作
- **URL**: `/key_tasks`
- **方法**: GET, POST
- **GET 响应**:
  ```json
  [
    {
      "id": 1,
      "name": "任务名称",
      "progress": "进展",
      "sort_order": 0,
      "created_at": "2024-01-01 10:00:00",
      "nodes": [
        {
          "id": 1,
          "task_id": 1,
          "node_date": "2024-01-15",
          "description": "节点描述",
          "progress": "节点进展"
        }
      ],
      "tags": [
        {
          "id": 1,
          "name": "标签名称",
          "color": "#3f51b5"
        }
      ]
    }
  ]
  ```

#### 任务标签管理
- **URL**: `/task_tags`
- **方法**: GET, POST
- **GET**: 获取所有标签
- **POST**: 创建新标签

### 5. 督办提醒 API

#### 分配管理

##### 获取或创建分配
- **URL**: `/supervision/assignments`
- **方法**: GET, POST
- **GET 响应**:
  ```json
  [
    {
      "id": 1,
      "task_code": "TASK001",
      "task_name": "事项名称",
      "dept_name": "科室名称",
      "due_date": "2024-01-15",
      "status": "pending",
      "remark": "备注",
      "schedule_time": "2024-01-14 12:30",
      "schedule_status": "pending"
    }
  ]
  ```
- **POST 请求**:
  ```json
  {
    "task_code": "TASK001",
    "task_name": "事项名称",
    "dept_name": "科室名称",
    "due_date": "2024-01-15",
    "remark": "备注"
  }
  ```

##### 更新或删除分配
- **URL**: `/supervision/assignments/{assignment_id}`
- **方法**: PUT, DELETE

##### 设置定时发送
- **URL**: `/supervision/assignments/{assignment_id}/schedule`
- **方法**: POST
- **描述**: 设置提前一天定时发送

##### 取消定时发送
- **URL**: `/supervision/assignments/{assignment_id}/schedule`
- **方法**: DELETE

#### 科室管理

##### 获取或创建科室
- **URL**: `/supervision/departments`
- **方法**: GET, POST
- **POST 请求**:
  ```json
  {
    "dept_name": "科室名称",
    "wechat_name": "微信名"
  }
  ```

##### 更新或删除科室
- **URL**: `/supervision/departments/{dept_id}`
- **方法**: PUT, DELETE

#### 提醒发送

##### 获取今日待提醒
- **URL**: `/supervision/pending`
- **方法**: GET

##### 手动触发发送今日提醒
- **URL**: `/supervision/send-now`
- **方法**: POST

##### 单独发送某项提醒
- **URL**: `/supervision/send-one/{assignment_id}`
- **方法**: POST

##### 获取发送日志
- **URL**: `/supervision/logs`
- **方法**: GET

### 6. 配置管理 API

#### 获取或更新配置
- **URL**: `/config/{filename}`
- **方法**: GET, POST
- **描述**: 管理配置文件（app_config.json, provinces.json）
- **GET**: 获取配置文件内容
- **POST**: 更新配置文件

## 数据验证

### 督办事项 Schema
```json
{
  "task_code": {
    "type": "string",
    "required": true,
    "min_length": 1,
    "max_length": 50
  },
  "task_name": {
    "type": "string",
    "required": true,
    "min_length": 1,
    "max_length": 200
  },
  "dept_name": {
    "type": "string",
    "required": true,
    "min_length": 1,
    "max_length": 100
  },
  "due_date": {
    "type": "string",
    "required": true,
    "pattern": "^\\d{4}-\\d{2}-\\d{2}$"
  },
  "remark": {
    "type": "string",
    "required": false,
    "max_length": 500
  }
}
```

### 科室 Schema
```json
{
  "dept_name": {
    "type": "string",
    "required": true,
    "min_length": 1,
    "max_length": 100
  },
  "wechat_name": {
    "type": "string",
    "required": true,
    "min_length": 1,
    "max_length": 100
  }
}
```

## 错误处理

### 错误响应格式
```json
{
  "error": "错误描述",
  "details": ["详细错误1", "详细错误2"]
}
```

### 常见错误码
- `400`: 请求参数错误
- `404`: 资源不存在
- `409`: 资源冲突（如任务已运行）
- `500`: 服务器内部错误

## 配置说明

### 主要配置文件
- `config/app_config.json`: 应用主配置
- `config/provinces.json`: 省份抓取配置

### 配置验证
系统提供配置验证功能，确保配置文件的完整性和正确性。

## 定时任务

### 新闻抓取
- 手动触发，无固定定时

### 督办提醒发送
- 每天在配置的时间窗口内检查并发送
- 默认：每天12:30，检查窗口20-40分钟

## 数据库结构

### 主要表
- `news`: 新闻数据
- `report_topics`: 报送要点
- `topic_news`: 要点-新闻关联
- `todos`: 待办事项
- `key_tasks`: 重点工作
- `task_nodes`: 任务节点
- `task_tags`: 任务标签
- `supervision_assignments`: 督办事项分配
- `supervision_departments`: 科室信息
- `supervision_logs`: 提醒日志

## 开发说明

### 项目结构
```
projects/province_news/
├── config/           # 配置文件
├── data/            # 数据库文件
├── logs/            # 日志文件
├── scripts/         # 脚本模块
│   ├── paths.py              # 统一路径管理
│   ├── database.py           # 统一数据库模块
│   ├── config_loader.py      # 配置加载
│   ├── config_validator.py   # 配置验证
│   ├── validators.py         # 输入验证
│   ├── logging_config.py     # 日志配置
│   └── run_fetcher.py        # 抓取脚本
├── web/             # Web应用
│   ├── app.py               # Flask主应用
│   ├── api/                 # API蓝图
│   ├── templates/           # 模板文件
│   ├── static/              # 静态文件
│   └── sources/             # 资源文件
└── API_DOCUMENTATION.md    # API文档
```

### 运行方式
1. 激活虚拟环境：`venv\Scripts\activate`
2. 启动Web应用：`python web\app.py`
3. 运行抓取脚本：`python scripts\run_fetcher.py`

### 依赖包
- Flask: Web框架
- APScheduler: 定时任务
- requests: HTTP请求
- beautifulsoup4: HTML解析
- python-docx: Word文档生成