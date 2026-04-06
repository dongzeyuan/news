/**
 * 网络请求工具
 * 统一管理 API 调用，封装超时和错误处理
 */

const API = {
    /**
     * 带超时的 fetch 封装
     * @param {string} url - 请求URL
     * @param {Object} options - fetch 选项
     * @param {number} timeout - 超时时间(毫秒)
     * @returns {Promise<Response>}
     */
    fetchWithTimeout: async function(url, options = {}, timeout = APP_CONSTANTS.API_CONFIG.TIMEOUT) {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), timeout);

        try {
            const response = await fetch(url, {
                ...options,
                signal: controller.signal
            });
            clearTimeout(timeoutId);
            return response;
        } catch (err) {
            clearTimeout(timeoutId);
            if (err.name === 'AbortError') {
                throw new Error('请求超时，请稍后重试');
            }
            throw new Error('网络错误，请检查网络连接');
        }
    },

    /**
     * 通用 GET 请求
     * @param {string} url - 请求URL
     * @returns {Promise<any>}
     */
    get: async function(url) {
        const response = await this.fetchWithTimeout(url);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        return await response.json();
    },

    /**
     * 通用 POST 请求
     * @param {string} url - 请求URL
     * @param {Object} data - 请求数据
     * @returns {Promise<any>}
     */
    post: async function(url, data = {}) {
        const response = await this.fetchWithTimeout(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        return await response.json();
    },

    /**
     * 通用 PUT 请求
     * @param {string} url - 请求URL
     * @param {Object} data - 请求数据
     * @returns {Promise<any>}
     */
    put: async function(url, data = {}) {
        const response = await this.fetchWithTimeout(url, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        return await response.json();
    },

    /**
     * 通用 DELETE 请求
     * @param {string} url - 请求URL
     * @returns {Promise<any>}
     */
    delete: async function(url) {
        const response = await this.fetchWithTimeout(url, {
            method: 'DELETE'
        });
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        return await response.json();
    }
};

// 导出供全局使用
window.API = API;