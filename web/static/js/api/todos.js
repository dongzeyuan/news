/**
 * 待办 API
 */

const TodosApi = {
    /**
     * 获取所有待办
     * @returns {Promise}
     */
    list: function() {
        return API.get('/api/todos');
    },

    /**
     * 创建待办
     * @param {string} content - 待办内容
     * @returns {Promise}
     */
    create: function(content) {
        return API.post('/api/todos', { content: content });
    },

    /**
     * 更新待办
     * @param {number} id - 待办 ID
     * @param {Object} data - 更新数据 { content?, status? }
     * @returns {Promise}
     */
    update: function(id, data) {
        return API.put(`/api/todos/${id}`, data);
    },

    /**
     * 删除待办
     * @param {number} id - 待办 ID
     * @returns {Promise}
     */
    delete: function(id) {
        return API.delete(`/api/todos/${id}`);
    }
};

window.TodosApi = TodosApi;