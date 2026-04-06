/**
 * 重点工作 API
 */

const KeyTasksApi = {
    /**
     * 获取所有重点工作
     * @returns {Promise}
     */
    list: function() {
        return API.get('/api/key_tasks');
    },

    /**
     * 创建重点工作
     * @param {Object} data - { name, sort_order, nodes, tag_ids }
     * @returns {Promise}
     */
    create: function(data) {
        return API.post('/api/key_tasks', data);
    },

    /**
     * 更新重点工作
     * @param {number} id - 任务 ID
     * @param {Object} data - 更新数据
     * @returns {Promise}
     */
    update: function(id, data) {
        return API.put(`/api/key_tasks/${id}`, data);
    },

    /**
     * 删除重点工作
     * @param {number} id - 任务 ID
     * @returns {Promise}
     */
    delete: function(id) {
        return API.delete(`/api/key_tasks/${id}`);
    },

    // 标签相关
    /**
     * 获取所有标签
     * @returns {Promise}
     */
    listTags: function() {
        return API.get('/api/task_tags');
    },

    /**
     * 创建标签
     * @param {Object} data - { name, color }
     * @returns {Promise}
     */
    createTag: function(data) {
        return API.post('/api/task_tags', data);
    },

    /**
     * 删除标签
     * @param {number} id - 标签 ID
     * @returns {Promise}
     */
    deleteTag: function(id) {
        return API.delete(`/api/task_tags/${id}`);
    }
};

window.KeyTasksApi = KeyTasksApi;