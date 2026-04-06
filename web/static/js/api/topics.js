/**
 * 要点 API
 */

const TopicsApi = {
    /**
     * 获取所有要点列表
     * @returns {Promise}
     */
    list: function() {
        return API.get('/api/topics');
    },

    /**
     * 获取指定要点的关联新闻
     * @param {number} topicId - 要点 ID
     * @returns {Promise}
     */
    getNews: function(topicId) {
        return API.get(`/api/topics/${topicId}/news`);
    },

    /**
     * 获取所有要点（用于下拉选择）
     * @returns {Promise}
     */
    getAll: function() {
        return API.get('/api/topics');
    }
};

window.TopicsApi = TopicsApi;