/**
 * 督办提醒 API
 */

const SupervisionApi = {
    /**
     * 获取所有督办清单
     * @returns {Promise}
     */
    listAssignments: function() {
        return API.get('/api/supervision/assignments');
    },

    /**
     * 创建督办事项
     * @param {Object} data - { task_code, task_name, dept_name, due_date, remark }
     * @returns {Promise}
     */
    createAssignment: function(data) {
        return API.post('/api/supervision/assignments', data);
    },

    /**
     * 更新督办事项
     * @param {number} id - 事项 ID
     * @param {Object} data - { task_name, dept_name, due_date, remark }
     * @returns {Promise}
     */
    updateAssignment: function(id, data) {
        return API.put(`/api/supervision/assignments/${id}`, data);
    },

    /**
     * 删除督办事项
     * @param {number} id - 事项 ID
     * @returns {Promise}
     */
    deleteAssignment: function(id) {
        return API.delete(`/api/supervision/assignments/${id}`);
    },

    /**
     * 设置定时发送
     * @param {number} id - 事项 ID
     * @returns {Promise}
     */
    setSchedule: function(id) {
        return API.post(`/api/supervision/assignments/${id}/schedule`);
    },

    /**
     * 取消定时发送
     * @param {number} id - 事项 ID
     * @returns {Promise}
     */
    cancelSchedule: function(id) {
        return API.delete(`/api/supervision/assignments/${id}/schedule`);
    },

    /**
     * 手动发送单个提醒
     * @param {number} id - 事项 ID
     * @returns {Promise}
     */
    sendOne: function(id) {
        return API.post(`/api/supervision/send-one/${id}`);
    },

    /**
     * 发送今日所有提醒
     * @returns {Promise}
     */
    sendNow: function() {
        return API.post('/api/supervision/send-now');
    },

    // 科室映射相关
    /**
     * 获取所有科室映射
     * @returns {Promise}
     */
    listDepartments: function() {
        return API.get('/api/supervision/departments');
    },

    /**
     * 创建科室映射
     * @param {Object} data - { dept_name, wechat_name }
     * @returns {Promise}
     */
    createDepartment: function(data) {
        return API.post('/api/supervision/departments', data);
    },

    /**
     * 更新科室映射
     * @param {number} id - 科室 ID
     * @param {Object} data - { dept_name, wechat_name }
     * @returns {Promise}
     */
    updateDepartment: function(id, data) {
        return API.put(`/api/supervision/departments/${id}`, data);
    },

    /**
     * 删除科室映射
     * @param {number} id - 科室 ID
     * @returns {Promise}
     */
    deleteDepartment: function(id) {
        return API.delete(`/api/supervision/departments/${id}`);
    },

    // 日志相关
    /**
     * 获取发送日志
     * @returns {Promise}
     */
    listLogs: function() {
        return API.get('/api/supervision/logs');
    }
};

window.SupervisionApi = SupervisionApi;