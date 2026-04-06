/**
 * 提示消息工具
 * 自定义轻量级消息提示，不依赖 Materialize
 */

const Toast = {
    /**
     * 显示提示消息
     * @param {string} message - 提示消息
     * @param {string} type - 类型: success, error, info, warning
     * @param {number} duration - 显示时长(毫秒)
     */
    show: function(message, type = 'info', duration = 3000) {
        // 移除已存在的 toast
        const existing = document.querySelector('.custom-toast');
        if (existing) existing.remove();

        // 创建 toast 元素
        const toast = document.createElement('div');
        toast.className = `custom-toast toast-${type}`;
        toast.textContent = message;

        // 样式
        const colors = {
            success: '#16a34a',
            error: '#dc2626',
            info: '#2563eb',
            warning: '#f59e0b'
        };
        toast.style.cssText = `
            position: fixed;
            top: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: ${colors[type]};
            color: #fff;
            padding: 12px 24px;
            border-radius: 6px;
            font-size: 14px;
            z-index: 10000;
            opacity: 0;
            transition: opacity 0.3s ease;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            max-width: 90%;
            word-wrap: break-word;
        `;

        document.body.appendChild(toast);

        // 淡入
        requestAnimationFrame(() => {
            toast.style.opacity = '1';
        });

        // 自动隐藏
        if (duration > 0) {
            setTimeout(() => {
                toast.style.opacity = '0';
                setTimeout(() => toast.remove(), 300);
            }, duration);
        }
    },

    /**
     * 显示成功提示
     */
    success: function(message = '操作成功') {
        this.show(message, 'success');
    },

    /**
     * 显示错误提示
     */
    error: function(message = '操作失败') {
        this.show(message, 'error');
    },

    /**
     * 显示信息提示
     */
    info: function(message = '') {
        this.show(message, 'info');
    },

    /**
     * 显示警告提示
     */
    warning: function(message = '') {
        this.show(message, 'warning');
    },

    /**
     * 显示加载提示
     */
    loading: function(message = '加载中...') {
        this.show(message, 'info', 0); // 0 表示不自动隐藏
    },

    /**
     * 隐藏加载提示
     */
    hide: function() {
        const existing = document.querySelector('.custom-toast');
        if (existing) {
            existing.style.opacity = '0';
            setTimeout(() => existing.remove(), 300);
        }
    },

    /**
     * 显示 API 错误信息
     */
    apiError: function(error, fallbackMessage = '操作失败') {
        const message = error.message || fallbackMessage;
        this.error(message);
    }
};

// 加载指示器
let loadingToast = null;

const Loading = {
    show: function(message = '加载中...') {
        this.hide();
        loadingToast = Toast.loading(message);
    },

    hide: function() {
        if (loadingToast) {
            Toast.hide();
            loadingToast = null;
        }
    }
};

// 导出供全局使用
window.Toast = Toast;
window.Loading = Loading;