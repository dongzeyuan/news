/**
 * 新闻 API
 */

const NewsApi = {
    /**
     * 将新闻添加到要点
     * @param {Object} data - { news_id, title, department, description }
     * @returns {Promise}
     */
    addToTopic: function(data) {
        return API.post('/api/add_news_to_topic', data);
    }
};

window.NewsApi = NewsApi;