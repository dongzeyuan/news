/**
 * 新闻模块
 */

const NewsModule = {
    // 状态
    data: [],
    expanded: false,

    /**
     * 显示新闻列表
     * @param {HTMLElement} el - Tab 元素
     * @param {string} province - 省份
     */
    show: function(el, province) {
        document.querySelectorAll('.p-tab').forEach(t => t.classList.remove('active'));
        el.classList.add('active');
        const newsList = window.provinceNews[province];
        this.data = newsList || [];
        this.expanded = false;
        this.render();
    },

    /**
     * 渲染新闻列表
     */
    render: function() {
        const displayList = this.expanded ? this.data : this.data.slice(0, 5);
        const hasMore = this.data.length > 11;
        const container = document.getElementById('newsTableWrapper');

        if (!this.data || this.data.length === 0) {
            container.innerHTML = '<div style="text-align:center; padding:40px 0; color:var(--text-sub);">暂无情报</div>';
            return;
        }

        let html = `
            <table class="highlight" style="font-size: 0.85rem;">
                <thead>
                    <tr><th style="padding: 10px;">情报摘要</th><th width="95" style="padding: 10px;">日期</th><th width="75" style="padding: 10px;">操作</th></tr>
                </thead>
                <tbody>
        `;

        displayList.forEach(item => {
            const escapedTitle = item.title.replace(/'/g, "\\'");
            html += `
                <tr style="line-height: 1.8;">
                    <td style="padding: 8px 10px;"><a href="${item.url}" target="_blank" style="color: var(--color-link);">${item.title}</a></td>
                    <td class="grey-text" style="padding: 8px 10px; font-size: 0.8rem;">${item.publish_date}</td>
                    <td style="padding: 8px 10px;"><i class="material-icons small blue-text" style="cursor:pointer; font-size: 20px;" onclick="addToTopic(${item.id}, '${escapedTitle}')">bookmark_add</i></td>
                </tr>
            `;
        });

        html += '</tbody></table>';

        if (hasMore) {
            const arrowHtml = this.expanded
                ? '<div onclick="toggleNews()" style="text-align:center;padding:10px;cursor:pointer;color:var(--primary);">▲ 收起</div>'
                : '<div onclick="toggleNews()" style="text-align:center;padding:10px;cursor:pointer;color:var(--primary);">▼ 查看更多（还剩 ' + (this.data.length - 5) + ' 条）</div>';
            html += arrowHtml;
        }

        container.innerHTML = html;
    },

    /**
     * 切换展开/收起
     */
    toggle: function() {
        this.expanded = !this.expanded;
        this.render();
    }
};

// 挂载到全局
window.NewsModule = NewsModule;

// 兼容旧代码
window.showNews = NewsModule.show.bind(NewsModule);
window.toggleNews = NewsModule.toggle.bind(NewsModule);