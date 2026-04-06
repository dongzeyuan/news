/**
 * 要点模块
 */

const TopicsModule = {
    // 状态
    data: [],

    /**
     * 加载要点数据
     */
    load: async function() {
        try {
            this.data = await TopicsApi.list();
            this.render();
        } catch (err) {
            Toast.error('加载要点失败: ' + err.message);
        }
    },

    /**
     * 渲染要点列表
     */
    render: function() {
        const container = document.getElementById('topicList');
        if (!container) return;

        if (this.data.length === 0) {
            container.innerHTML = '<p style="color: var(--text-light); text-align: center;">暂无报送要点</p>';
            return;
        }

        container.innerHTML = this.data.map(t => `
            <div class="prompt-chip">
                <span onclick="viewTopicNews(${t.id})">${t.title}</span>
                <div class="list-btns">
                    <i class="material-icons" style="font-size: 14px; color: #dc2626;" onclick="TopicsModule.delete(${t.id})">delete</i>
                </div>
            </div>
        `).join('');
    },

    /**
     * 查看要点的关联新闻
     * @param {number} topicId - 要点 ID
     */
    viewNews: async function(topicId) {
        const news = await TopicsApi.getNews(topicId);
        const topic = this.data.find(t => t.id === topicId);

        let html = `<p style="font-weight: 600; margin-bottom: 10px;">${topic.title}（${topic.department}）</p>`;
        
        if (news.length === 0) {
            html += '<p style="color: var(--text-light);">暂无关联新闻</p>';
        } else {
            html += '<ul style="font-size: 0.8rem; padding-left: 20px;">';
            news.forEach(n => {
                html += `<li style="margin-bottom: 5px;"><a href="${n.url}" target="_blank" style="color: var(--color-link);">${n.title}</a></li>`;
            });
            html += '</ul>';
        }

        document.getElementById('newsTableWrapper').innerHTML = html;
    },

    /**
     * 删除要点
     * @param {number} id - 要点 ID
     */
    delete: async function(id) {
        if (!confirm('确定要删除此要点吗？')) return;
        try {
            await API.delete(`/api/topics/${id}`);
            await this.load();
            Toast.success('已删除');
        } catch (err) {
            Toast.error('删除失败');
        }
    },

    /**
     * 打开添加要点弹窗（从新闻添加）
     * @param {number} newsId - 新闻 ID
     * @param {string} newsTitle - 新闻标题
     */
    openAddModal: function(newsId, newsTitle) {
        document.getElementById('topicNewsId').value = newsId;
        document.getElementById('topicTitle').value = '';
        document.getElementById('topicDepartment').value = '';
        document.getElementById('topicDescription').value = '';
        const modalElem = document.getElementById('addTopicModal');
        let modalInstance = M.Modal.getInstance(modalElem);
        if (!modalInstance) {
            modalInstance = M.Modal.init(modalElem, {
                dismissible: true,
                startingTop: '10%'
            });
        }
        modalInstance.open();
    },

    /**
     * 提交添加要点
     */
    submitAdd: async function() {
        const newsId = document.getElementById('topicNewsId').value;
        const title = document.getElementById('topicTitle').value.trim();
        const department = document.getElementById('topicDepartment').value.trim();
        const description = document.getElementById('topicDescription').value.trim();

        if (!title) {
            Toast.error('请输入要点标题');
            return;
        }
        if (!department) {
            Toast.error('请输入报送科室');
            return;
        }

        try {
            await NewsApi.addToTopic({
                news_id: parseInt(newsId),
                title: title,
                department: department,
                description: description || ''
            });
            M.Modal.getInstance(document.getElementById('addTopicModal'))?.close();
            Toast.success(`已添加到要点"${title}"`);
            this.load();
        } catch (err) {
            Toast.error('添加失败：' + (err.message || '未知错误'));
        }
    }
};

// 挂载到全局
window.TopicsModule = TopicsModule;

// 兼容旧代码
window.loadTopics = TopicsModule.load.bind(TopicsModule);
window.viewTopicNews = TopicsModule.viewNews.bind(TopicsModule);
window.addToTopic = function(id, title) { TopicsModule.openAddModal(id, title); };
window.submitAddTopic = TopicsModule.submitAdd.bind(TopicsModule);