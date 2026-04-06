/**
 * 本地存储工具
 * 封装 localStorage，提供类型转换和错误处理
 */

const Storage = {
    /**
     * 存储数据
     * @param {string} key - 键名
     * @param {any} value - 值（会自动 JSON 序列化）
     */
    set: function(key, value) {
        try {
            const data = JSON.stringify(value);
            localStorage.setItem(key, data);
        } catch (e) {
            console.error(`Storage.set Error: ${key}`, e);
        }
    },

    /**
     * 获取数据
     * @param {string} key - 键名
     * @param {any} defaultValue - 默认值（数据不存在时返回）
     * @returns {any}
     */
    get: function(key, defaultValue = null) {
        try {
            const data = localStorage.getItem(key);
            if (data === null) {
                return defaultValue;
            }
            return JSON.parse(data);
        } catch (e) {
            console.error(`Storage.get Error: ${key}`, e);
            return defaultValue;
        }
    },

    /**
     * 删除数据
     * @param {string} key - 键名
     */
    remove: function(key) {
        try {
            localStorage.removeItem(key);
        } catch (e) {
            console.error(`Storage.remove Error: ${key}`, e);
        }
    },

    /**
     * 清空所有数据
     */
    clear: function() {
        try {
            localStorage.clear();
        } catch (e) {
            console.error('Storage.clear Error:', e);
        }
    },

    /**
     * 检查键是否存在
     * @param {string} key - 键名
     * @returns {boolean}
     */
    has: function(key) {
        return localStorage.getItem(key) !== null;
    }
};

// 便捷方法：使用 APP_CONSTANTS 中的 key
Storage.getProvinces = function() {
    return this.get(APP_CONSTANTS.STORAGE_KEYS.PROVINCES, []);
};

Storage.setProvinces = function(provinces) {
    this.set(APP_CONSTANTS.STORAGE_KEYS.PROVINCES, provinces);
};

// 导出供全局使用
window.Storage = Storage;