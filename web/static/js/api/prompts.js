/**
 * 指令 API
 */

const PromptsApi = {
    /**
     * 获取所有指令
     * @returns {Promise}
     */
    list: function() {
        return API.get('/api/prompts');
    },

    /**
     * 创建指令
     * @param {string} name - 指令名称
     * @param {string} content - 指令内容
     * @returns {Promise}
     */
    create: function(name, content) {
        return API.post('/api/prompts', { name, content });
    },

    /**
     * 更新指令
     * @param {number} id - 指令 ID
     * @param {Object} data - 更新数据 { name?, content? }
     * @returns {Promise}
     */
    update: function(id, data) {
        return API.put(`/api/prompts/${id}`, data);
    },

    /**
     * 删除指令
     * @param {number} id - 指令 ID
     * @returns {Promise}
     */
    delete: function(id) {
        return API.delete(`/api/prompts/${id}`);
    }
};

window.PromptsApi = PromptsApi;