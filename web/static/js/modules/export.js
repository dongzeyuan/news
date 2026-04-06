/**
 * 导出模块
 */

const ExportModule = {
    // 状态
    allTopics: [],

    /**
     * 打开导出弹窗
     */
    openModal: async function() {
        // 加载所有要点
        try {
            this.allTopics = await TopicsApi.list();
            const topicList = document.getElementById('exportTopicList');
            if (this.allTopics.length === 0) {
                topicList.innerHTML = '<p style="color: var(--text-light);">暂无报送要点，请先从情报库中添加新闻到要点</p>';
            } else {
                topicList.innerHTML = this.allTopics.map(t => `
                    <p style="margin: 8px 0;">
                        <label for="topic_${t.id}" style="display: flex; align-items: center; cursor: pointer;">
                            <input type="checkbox" id="topic_${t.id}" value="${t.id}" class="filled-in" style="margin-right: 10px;">
                            <span style="font-size: 0.85rem;">${t.title}</span>
                        </label>
                    </p>
                `).join('');
            }
        } catch (err) {
            console.error('加载要点失败', err);
        }

        document.getElementById('exportIssue').value = '';
        document.getElementById('exportDeadline').value = '';
        const modalElem = document.getElementById('exportModal');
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
     * 导出 Word
     */
    exportWord: async function() {
        const issue = document.getElementById('exportIssue').value.trim();
        const deadline = document.getElementById('exportDeadline').value.trim();
        const selectedTopics = Array.from(document.querySelectorAll('#exportTopicList input[type="checkbox"]:checked')).map(cb => parseInt(cb.value));

        if (!issue) {
            Toast.error('请输入期号');
            return;
        }
        if (selectedTopics.length === 0) {
            Toast.error('请选择至少一个要点');
            return;
        }

        try {
            const res = await fetch('/api/export_word', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    topic_ids: selectedTopics,
                    issue: issue,
                    deadline: deadline || '3月26日（周三）'
                })
            });
            if (res.ok) {
                M.Modal.getInstance(document.getElementById('exportModal'))?.close();
                // 自动下载
                const blob = await res.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `政务信息报送要点提示_${issue}.docx`;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                a.remove();
                Toast.success('导出成功');
            } else {
                Toast.error('导出失败');
            }
        } catch (err) {
            Toast.error('导出失败: ' + err);
        }
    }
};

// 挂载到全局
window.ExportModule = ExportModule;

// 兼容旧代码
window.openExportModal = ExportModule.openModal.bind(ExportModule);
window.exportWord = ExportModule.exportWord.bind(ExportModule);