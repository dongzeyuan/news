/**
 * 常量配置
 * 统一管理项目中使用的常量
 */

const API_CONFIG = {
    TIMEOUT: 10000,           // API 请求超时时间 (毫秒)
    BASE_URL: ''              // API 基础路径 (空字符串表示同源)
};

const PAGINATION = {
    NEWS_PAGE_SIZE: 5,        // 新闻列表每页显示数量
    DEFAULT_PAGE_SIZE: 10     // 默认分页大小
};

const DATE_FORMAT = {
    ISO_FORMAT: 'YYYY-MM-DD',
    DATETIME_FORMAT: 'YYYY-MM-DD HH:mm:ss',
    TASK_CODE_PREFIX: 'DB'    // 任务编号前缀
};

const UI_CONFIG = {
    TOAST_DURATION: 3000,     // 提示框显示时长 (毫秒)
    MODAL_ANIMATION_TIME: 300 // 弹窗动画时长 (毫秒)
};

const STORAGE_KEYS = {
    PROVINCES: 'selectedProvinces',
    EXPANDED_NEWS: 'newsExpanded',
    TODOS_FILTER: 'todosFilter',
    TASKS_FILTER: 'tasksFilter'
};

// 导出供全局使用
window.APP_CONSTANTS = {
    API_CONFIG,
    PAGINATION,
    DATE_FORMAT,
    UI_CONFIG,
    STORAGE_KEYS
};