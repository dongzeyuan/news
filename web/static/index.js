// ========== 通用工具函数 ==========
const API_TIMEOUT = 10000; // 10秒超时

// 带超时和错误处理的fetch封装
async function fetchWithTimeout(url, options = {}, timeout = API_TIMEOUT) {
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
}

// 显示/隐藏加载指示器
let loadingToast = null;
function showLoading(msg = '加载中...') {
    hideLoading();
    loadingToast = M.toast({html: msg, classes: 'rounded blue'});
}
function hideLoading() {
    if (loadingToast) {
        loadingToast.el.remove();
        loadingToast = null;
    }
}

// 通用列表项渲染模板
function renderListItem(item, fields) {
    return `
        <div class="list-item" style="line-height: 1.8;">
            <span class="text" style="font-size: 0.85rem; color: var(--color-link);">${item[fields.text]}</span>
            <div class="list-btns">
                ${fields.actions.map(a => `<i class="material-icons ${a.color}-text" onclick="${a.handler}(${item.id})">${a.icon}</i>`).join('')}
            </div>
        </div>
    `;
}

// ========== 新闻模块 ==========
let currentProvinceNews = [];
let newsExpanded = false;

function showNews(el, province) {
    document.querySelectorAll('.p-tab').forEach(t => t.classList.remove('active'));
    el.classList.add('active');
    const newsList = provinceNews[province];
    currentProvinceNews = newsList || [];
    newsExpanded = false;
    renderNewsList();
}

function renderNewsList() {
    const displayList = newsExpanded ? currentProvinceNews : currentProvinceNews.slice(0, 5);
    const hasMore = currentProvinceNews.length > 11;

    if (!currentProvinceNews || currentProvinceNews.length === 0) {
        document.getElementById('newsTableWrapper').innerHTML = '<div style="text-align:center; padding:40px 0; color:var(--text-sub);">暂无情报</div>';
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
    html += `</tbody></table>`;

    if (hasMore) {
        const arrowHtml = newsExpanded
            ? '<div onclick="toggleNews()" style="text-align:center;padding:10px;cursor:pointer;color:var(--primary);">▲ 收起</div>'
            : '<div onclick="toggleNews()" style="text-align:center;padding:10px;cursor:pointer;color:var(--primary);">▼ 查看更多（还剩 ' + (currentProvinceNews.length - 5) + ' 条）</div>';
        html += arrowHtml;
    }

    document.getElementById('newsTableWrapper').innerHTML = html;
}

function toggleNews() {
    newsExpanded = !newsExpanded;
    renderNewsList();
}

function addToTopic(newsId, newsTitle) {
    document.getElementById('topicNewsId').value = newsId;
    document.getElementById('topicTitle').value = '';
    document.getElementById('topicDepartment').value = '';
    document.getElementById('topicDescription').value = '';
    var modal = M.Modal.init(document.getElementById('addTopicModal'), {
        dismissible: true,
        startingTop: '10%'
    });
    modal.open();
}

async function submitAddTopic() {
    const newsId = document.getElementById('topicNewsId').value;
    const title = document.getElementById('topicTitle').value.trim();
    const department = document.getElementById('topicDepartment').value.trim();
    const description = document.getElementById('topicDescription').value.trim();

    if (!title) {
        M.toast({html: '请输入要点标题', classes: 'rounded red'});
        return;
    }
    if (!department) {
        M.toast({html: '请输入报送科室', classes: 'rounded red'});
        return;
    }

    fetch('/api/add_news_to_topic', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            news_id: parseInt(newsId),
            title: title,
            department: department,
            description: description || ''
        })
    })
    .then(res => res.json())
    .then(data => {
        if (data.status === 'ok') {
            M.Modal.getInstance(document.getElementById('addTopicModal')).close();
            M.toast({html: `✅ 已添加到要点"${title}"`, classes: 'rounded'});
            loadTopics();
        } else {
            M.toast({html: '添加失败：' + (data.error || '未知错误'), classes: 'rounded red'});
        }
    })
    .catch(err => M.toast({html: '添加失败：' + err, classes: 'rounded red'}));
}

// ========== 信息助手模块 ==========
let topicsData = [];

async function loadTopics() {
    try {
        const res = await fetch('/api/topics');
        topicsData = await res.json();
        renderTopics();
    } catch (err) {
        M.toast({html: '加载要点失败: ' + err.message, classes: 'rounded red'});
    }
}

function renderTopics() {
    const container = document.getElementById('topicList');
    if (!container) return;
    if (topicsData.length === 0) {
        container.innerHTML = '<p style="color: var(--text-light); text-align: center;">暂无报送要点</p>';
        return;
    }
    container.innerHTML = topicsData.map(t => `
        <div class="prompt-chip">
            <span onclick="viewTopicNews(${t.id})">${t.title}</span>
            <div class="list-btns">
                <i class="material-icons red-text" onclick="deleteTopic(${t.id})">delete</i>
            </div>
        </div>
    `).join('');
}

async function viewTopicNews(topicId) {
    const res = await fetch(`/api/topics/${topicId}/news`);
    const news = await res.json();
    const topic = topicsData.find(t => t.id === topicId);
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
}

async function deleteTopic(topicId) {
    if (!confirm('确定要删除此要点吗？')) return;
    const res = await fetch(`/api/topics/${topicId}`, { method: 'DELETE' });
    if (res.ok) {
        await loadTopics();
        M.toast({html: '已删除', classes: 'rounded'});
    } else {
        M.toast({html: '删除失败', classes: 'rounded red'});
    }
}

// ========== 待办模块 ==========
let todos = [], done = [];
let todoExpanded = false;

async function loadTodos() {
    try {
        const res = await fetch('/api/todos');
        const allTodos = await res.json();
        todos = allTodos.filter(t => t.status === 0);
        done = allTodos.filter(t => t.status === 1);
        renderTodos();
    } catch (err) {
        M.toast({html: '加载待办失败: ' + err.message, classes: 'rounded red'});
    }
}

function renderTodos() {
    const todoContainer = document.getElementById('todoContainer');
    if (todoContainer) {
        todoContainer.innerHTML = todos.map(t => `
            <div class="list-item" style="line-height: 1.8;">
                <span class="text" style="font-size: 0.85rem; color: var(--color-link);">${t.content}</span>
                <div class="list-btns">
                    <i class="material-icons blue-text" onclick="editTodo(${t.id})">edit</i>
                    <i class="material-icons green-text" onclick="completeTask(${t.id})">check_circle</i>
                    <i class="material-icons red-text" onclick="deleteTodo(${t.id})">delete</i>
                </div>
            </div>
        `).join('');
    }

    // 渲染已办工作
    const doneContainer = document.getElementById('doneContainer');
    if (doneContainer) {
        doneContainer.innerHTML = done.map(t => `
            <div class="list-item" style="line-height: 1.8; opacity: 0.7;">
                <span class="text" style="font-size: 0.85rem; color: var(--text-light); text-decoration: line-through;">${t.content}</span>
                <div class="list-btns">
                    <i class="material-icons green-text" onclick="undoTask(${t.id})">undo</i>
                    <i class="material-icons red-text" onclick="deleteTodo(${t.id})">delete</i>
                </div>
            </div>
        `).join('') || '<p style="color: var(--text-light); text-align: center; padding: 20px;">暂无已办工作</p>';
    }
}

function toggleTodoExpand() {
    todoExpanded = !todoExpanded;
    const todoCard = document.getElementById('todoCard');
    const doneCard = document.getElementById('doneCard');

    if (todoExpanded) {
        // 隐藏待办，显示已办
        todoCard.style.display = 'none';
        doneCard.style.display = 'block';
    } else {
        // 显示待办，隐藏已办
        todoCard.style.display = 'block';
        doneCard.style.display = 'none';
    }
}

async function handleTodoAction() {
    const group = document.getElementById('todoInputGroup');
    const input = document.getElementById('todoInput');
    const icon = document.getElementById('todoIcon');

    if (!group.classList.contains('active')) {
        group.classList.add('active');
        icon.innerText = 'check';
        input.focus();
    } else {
        if (input.value.trim()) {
            const res = await fetch('/api/todos', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ content: input.value.trim() })
            });
            if (res.ok) {
                input.value = '';
                await loadTodos();
                M.toast({html: '待办已添加', classes: 'rounded'});
            } else {
                M.toast({html: '添加失败', classes: 'rounded red'});
            }
        }
        group.classList.remove('active');
        icon.innerText = 'add';
    }
}

async function editTodo(id) {
    const todo = todos.find(t => t.id === id);
    if (!todo) return;
    document.getElementById('editTodoId').value = id;
    document.getElementById('editTodoContent').value = todo.content;
    var modal = M.Modal.init(document.getElementById('editTodoModal'), {
        dismissible: true,
        startingTop: '10%'
    });
    modal.open();
}

async function submitEditTodo() {
    const id = document.getElementById('editTodoId').value;
    const content = document.getElementById('editTodoContent').value.trim();
    if (!content) {
        M.toast({html: '待办内容不能为空', classes: 'rounded red'});
        return;
    }
    const res = await fetch(`/api/todos/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: content })
    });
    if (res.ok) {
        M.Modal.getInstance(document.getElementById('editTodoModal')).close();
        await loadTodos();
        M.toast({html: '已更新', classes: 'rounded'});
    } else {
        M.toast({html: '更新失败', classes: 'rounded red'});
    }
}

async function completeTask(id) {
    const res = await fetch(`/api/todos/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: 1 })
    });
    if (res.ok) {
        await loadTodos();
        M.toast({html: '任务已完成', classes: 'rounded'});
    } else {
        M.toast({html: '操作失败', classes: 'rounded red'});
    }
}

async function undoTask(id) {
    const res = await fetch(`/api/todos/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: 0 })
    });
    if (res.ok) {
        await loadTodos();
        M.toast({html: '已移回待办', classes: 'rounded'});
    } else {
        M.toast({html: '操作失败', classes: 'rounded red'});
    }
}

async function deleteTodo(id) {
    if (!confirm('确定要删除这条待办吗？')) return;
    const res = await fetch(`/api/todos/${id}`, {
        method: 'DELETE'
    });
    if (res.ok) {
        await loadTodos();
        M.toast({html: '已删除', classes: 'rounded'});
    } else {
        M.toast({html: '删除失败', classes: 'rounded red'});
    }
}

// ========== 指令模块 ==========
let prompts = [];
let promptData = [];

async function loadPrompts() {
    try {
        const res = await fetch('/api/prompts');
        promptData = await res.json();
        prompts = promptData.map(p => p.name);
        renderPrompts();
    } catch (err) {
        M.toast({html: '加载指令失败: ' + err.message, classes: 'rounded red'});
    }
}

function renderPrompts() {
    document.getElementById('promptGrid').innerHTML = promptData.map(p => `
        <div class="prompt-chip">
            <span onclick="copyPrompt(${p.id})">${p.name}</span>
            <div class="list-btns">
                <i class="material-icons blue-text" onclick="editPrompt(${p.id})">edit</i>
                <i class="material-icons red-text" onclick="deletePrompt(${p.id})">delete</i>
            </div>
        </div>
    `).join('');
}

function handlePromptAction() {
    const group = document.getElementById('promptInputGroup');
    const input = document.getElementById('promptInput');
    const icon = document.getElementById('promptIcon');

    if (!group.classList.contains('active')) {
        group.classList.add('active');
        icon.innerText = 'check';
        input.focus();
    } else {
        if (input.value.trim()) {
            openPromptModal(null, input.value.trim(), '');
        }
        group.classList.remove('active');
        icon.innerText = 'add';
        input.value = '';
    }
}

async function createPrompt(name, content) {
    const res = await fetch('/api/prompts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, content })
    });
    if (res.ok) {
        await loadPrompts();
        M.toast({html: '指令已添加', classes: 'rounded'});
    } else {
        M.toast({html: '添加失败', classes: 'rounded red'});
    }
}

let currentEditPromptId = null;

function openPromptModal(id = null, name = '', content = '') {
    currentEditPromptId = id;
    document.getElementById('promptModalName').value = name;
    document.getElementById('promptModalContent').value = content;
    var modal = M.Modal.init(document.getElementById('promptModal'), {
        dismissible: true,
        startingTop: '10%'
    });
    modal.open();
}

async function editPrompt(id) {
    const promptItem = promptData.find(item => item.id === id);
    if (!promptItem) return;
    openPromptModal(id, promptItem.name, promptItem.content);
}

async function savePromptEdit() {
    const name = document.getElementById('promptModalName').value.trim();
    const content = document.getElementById('promptModalContent').value.trim();
    if (!name || !content) {
        M.toast({html: '名称和内容不能为空', classes: 'rounded red'});
        return;
    }
    const res = currentEditPromptId
        ? await fetch(`/api/prompts/${currentEditPromptId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, content })
          })
        : await fetch('/api/prompts', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, content })
          });
    if (res.ok) {
        await loadPrompts();
        M.Modal.getInstance(document.getElementById('promptModal')).close();
        M.toast({html: currentEditPromptId ? '已更新' : '指令已添加', classes: 'rounded'});
    } else {
        M.toast({html: '操作失败', classes: 'rounded red'});
    }
}

async function deletePrompt(id) {
    if (!confirm('确定要删除这条指令吗？')) return;
    const res = await fetch(`/api/prompts/${id}`, {
        method: 'DELETE'
    });
    if (res.ok) {
        await loadPrompts();
        M.toast({html: '已删除', classes: 'rounded'});
    } else {
        M.toast({html: '删除失败', classes: 'rounded red'});
    }
}

window.copyPrompt = (id) => {
    const promptItem = promptData.find(item => item.id === id);
    if (promptItem) {
        navigator.clipboard.writeText(promptItem.content);
        M.toast({html: `已复制指令: ${promptItem.name}`, classes:'rounded'});
    }
};

// ========== 导出Word模块 ==========
let allTopics = [];

async function openExportModal() {
    // 加载所有要点
    const res = await fetch('/api/topics');
    allTopics = await res.json();
    const topicList = document.getElementById('exportTopicList');
    if (allTopics.length === 0) {
        topicList.innerHTML = '<p style="color: var(--text-light);">暂无报送要点，请先从情报库中添加新闻到要点</p>';
    } else {
        topicList.innerHTML = allTopics.map(t => `
            <p style="margin: 8px 0;">
                <label for="topic_${t.id}" style="display: flex; align-items: center; cursor: pointer;">
                    <input type="checkbox" id="topic_${t.id}" value="${t.id}" class="filled-in" style="margin-right: 10px;">
                    <span style="font-size: 0.85rem;">${t.title}</span>
                </label>
            </p>
        `).join('');
    }
    document.getElementById('exportIssue').value = '';
    document.getElementById('exportDeadline').value = '';
    var modal = M.Modal.init(document.getElementById('exportModal'), {
        dismissible: true,
        startingTop: '10%'
    });
    modal.open();
}

async function exportWord() {
    const issue = document.getElementById('exportIssue').value.trim();
    const deadline = document.getElementById('exportDeadline').value.trim();
    const selectedTopics = Array.from(document.querySelectorAll('#exportTopicList input[type="checkbox"]:checked')).map(cb => parseInt(cb.value));

    if (!issue) {
        M.toast({html: '请输入期号', classes: 'rounded red'});
        return;
    }
    if (selectedTopics.length === 0) {
        M.toast({html: '请选择至少一个要点', classes: 'rounded red'});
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
            M.Modal.getInstance(document.getElementById('exportModal')).close();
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
            M.toast({html: '导出成功', classes: 'rounded'});
        } else {
            M.toast({html: '导出失败', classes: 'rounded red'});
        }
    } catch (err) {
        M.toast({html: '导出失败: ' + err, classes: 'rounded red'});
    }
}

// ========== 刷新情报模块 ==========
let isFetching = false;
let fetchInterval = null;

async function startFetch() {
    if (isFetching) return;
    isFetching = true;
    const btn = document.getElementById('fetchBtn');
    btn.style.animation = 'spin 1s linear infinite';

    try {
        const res = await fetch('/fetch', { method: 'POST' });
        const data = await res.json();
        if (data.status === 'started') {
            M.toast({html: '⏳ 正在抓取各省情报...', classes: 'rounded'});
            pollFetchStatus();
        } else if (data.status === 'running') {
            M.toast({html: '⚠️ ' + data.message, classes: 'rounded orange'});
        }
    } catch (err) {
        M.toast({html: '启动失败: ' + err, classes: 'rounded red'});
    }
}

async function pollFetchStatus() {
    if (fetchInterval) clearInterval(fetchInterval);
    fetchInterval = setInterval(async () => {
        const res = await fetch('/fetch_status');
        const status = await res.json();
        if (!status.running) {
            clearInterval(fetchInterval);
            isFetching = false;
            const btn = document.getElementById('fetchBtn');
            btn.style.animation = '';
            if (status.total_inserted > 0) {
                M.toast({html: `✅ 抓取完成，新增 ${status.total_inserted} 条情报`, classes: 'rounded green'});
                // 刷新当前显示的省份新闻
                const activeTab = document.querySelector('.p-tab.active');
                if (activeTab) {
                    const province = activeTab.textContent;
                    showNews(activeTab, province);
                }
            } else {
                M.toast({html: '📭 暂无新增情报', classes: 'rounded'});
            }
        }
    }, 2000);
}

// ========== 初始化 ==========
document.addEventListener('DOMContentLoaded', () => {
    // 先渲染省份标签（同步）
    if (provinces.length) {
        const firstTab = document.querySelector('.p-tab');
        if (firstTab) firstTab.click();
    }
    // 再异步加载数据
    setTimeout(() => {
        loadTopics();
        loadPrompts();
        loadTodos();
        loadTaskTags();
        loadKeyTasks();
    }, 100);

    // 初始化新增的Modal
    M.Modal.init(document.getElementById('addWechatReminderModal'), {
        dismissible: true,
        startingTop: '10%'
    });
    M.Modal.init(document.getElementById('templateModal'), {
        dismissible: true,
        startingTop: '10%'
    });
    M.Modal.init(document.getElementById('supervisionAssignModal'), {
        dismissible: true,
        startingTop: '10%'
    });
    M.Modal.init(document.getElementById('supervisionDeptModal'), {
        dismissible: true,
        startingTop: '10%'
    });

    // 点击页面其他区域自动收起输入框
    document.addEventListener('click', (e) => {
        const todoGroup = document.getElementById('todoInputGroup');
        const promptGroup = document.getElementById('promptInputGroup');
        const todoInput = document.getElementById('todoInput');
        const promptInput = document.getElementById('promptInput');

        // 待办工作
        if (todoGroup.classList.contains('active') && !todoGroup.contains(e.target)) {
            todoGroup.classList.remove('active');
            document.getElementById('todoIcon').innerText = 'add';
            todoInput.value = '';
        }

        // 指令集锦
        if (promptGroup.classList.contains('active') && !promptGroup.contains(e.target)) {
            promptGroup.classList.remove('active');
            document.getElementById('promptIcon').innerText = 'add';
            promptInput.value = '';
        }
    });
});

// ========== 重点工作模块 ==========
let keyTasksData = [];
let taskTagsData = [];
let currentEditTaskId = null;

async function loadKeyTasks() {
    try {
        const res = await fetch('/api/key_tasks');
        keyTasksData = await res.json();
        renderKeyTasks();
    } catch (err) {
        M.toast({html: '加载重点工作失败', classes: 'rounded red'});
    }
}

async function loadTaskTags() {
    try {
        const res = await fetch('/api/task_tags');
        taskTagsData = await res.json();
    } catch (err) {
        console.error('加载标签失败', err);
    }
}

function renderKeyTasks() {
    const container = document.getElementById('keyTaskList');
    if (!container) return;

    if (keyTasksData.length === 0) {
        container.innerHTML = '<p style="color: var(--text-light); text-align: center;">暂无重点工作</p>';
        return;
    }

    // 获取当前月份
    const now = new Date();
    const currentMonth = now.getMonth() + 1;
    const currentYear = now.getFullYear();

    container.innerHTML = keyTasksData.map((task, index) => {
        // 标签HTML
        const tagsHtml = task.tags && task.tags.length > 0
            ? task.tags.map(tag =>
                '<span class="key-task-tag" style="background: ' + tag.color + ';">' + tag.name + '</span>'
            ).join('')
            : '';

        // 解析节点，找到当前月节点和最新节点（按月份排序）
        const sortedNodes = task.nodes ? [...task.nodes].sort((a, b) => {
            const ma = a.node_date.match(/(\d+)月/);
            const mb = b.node_date.match(/(\d+)月/);
            return (ma ? parseInt(ma[1]) : 0) - (mb ? parseInt(mb[1]) : 0);
        }) : [];

        let currentMonthNode = null;
        let latestNode = sortedNodes.length > 0 ? sortedNodes[sortedNodes.length - 1] : null;

        // 找当前月节点
        sortedNodes.forEach(node => {
            const monthMatch = node.node_date.match(/(\d+)月/);
            if (monthMatch) {
                const nodeMonth = parseInt(monthMatch[1]);
                if (nodeMonth === currentMonth) {
                    currentMonthNode = node;
                }
            }
        });

        // 收起状态显示内容
        const displayNode = currentMonthNode || latestNode;
        const collapsedNodes = displayNode ? displayNode.description : '无';
        const collapsedProgress = displayNode && displayNode.progress ? displayNode.progress : '暂无进展';

        // 展开状态：节点时间轴（带竖线）
        const nodesTimelineHtml = sortedNodes.length > 0
            ? '<div class="key-task-timeline-v2">' + sortedNodes.map((node, idx) =>
                '<div class="key-task-timeline-item-v2">' +
                    '<div class="key-task-timeline-line-v2"></div>' +
                    '<div class="key-task-timeline-dot-v2"></div>' +
                    '<div class="key-task-timeline-content-v2">' +
                        '<span class="key-task-node-date-v2">' + node.node_date + '</span> ' +
                        '<span class="key-task-node-desc-v2">' + node.description + '</span>' +
                    '</div>' +
                '</div>'
            ).join('') + '</div>'
            : '';

        // 展开状态：进展时间轴（带竖线）
        const progressTimelineHtml = sortedNodes.length > 0
            ? '<div class="key-task-timeline-v2">' + sortedNodes.map((node, idx) =>
                node.progress ? '<div class="key-task-timeline-item-v2">' +
                    '<div class="key-task-timeline-line-v2"></div>' +
                    '<div class="key-task-timeline-dot-v2" style="background: var(--primary);"></div>' +
                    '<div class="key-task-timeline-content-v2">' +
                        '<span class="key-task-node-date-v2">' + node.node_date + '</span> ' +
                        '<span class="key-task-node-progress-v2">' + node.progress + '</span>' +
                    '</div>' +
                '</div>' : ''
            ).join('') + '</div>'
            : '';

        // 判断是否需要显示展开按钮
        const hasNodes = task.nodes && task.nodes.length > 0;

        return '<div class="key-task-item">' +
            '<div class="key-task-row">' +
                '<div class="key-task-col key-task-index">' + (index + 1) + '</div>' +
                '<div class="key-task-col key-task-name">' + task.name + '</div>' +
                '<div class="key-task-col key-task-nodes-col">' +
                    '<div class="key-task-nodes-content">' + collapsedNodes + '</div>' +
                    (hasNodes ? '<div class="key-task-nodes-timeline" style="display: none;">' + nodesTimelineHtml + '</div>' : '') +
                '</div>' +
                '<div class="key-task-col key-task-progress-col">' +
                    '<div class="key-task-nodes-content">' + collapsedProgress + '</div>' +
                    (hasNodes ? '<div class="key-task-nodes-timeline" style="display: none;">' + progressTimelineHtml + '</div>' : '') +
                '</div>' +
                '<div class="key-task-col key-task-tags-col">' + tagsHtml + '</div>' +
                '<div class="key-task-col key-task-action-col">' +
                    (hasNodes
                        ? '<i class="material-icons key-task-toggle-icon" onclick="toggleKeyTaskNodes(this)">expand_more</i>'
                        : '') +
                    '<i class="material-icons blue-text" onclick="editKeyTask(' + task.id + ')">edit</i>' +
                    '<i class="material-icons red-text" onclick="deleteKeyTask(' + task.id + ')">delete</i>' +
                '</div>' +
            '</div>' +
        '</div>';
    }).join('');
}

function toggleKeyTaskNodes(iconEl) {
    const itemEl = iconEl.closest('.key-task-item');
    const nodesCol = itemEl.querySelector('.key-task-nodes-col');
    const progressCol = itemEl.querySelector('.key-task-progress-col');
    if (nodesCol) {
        nodesCol.classList.toggle('expanded');
    }
    if (progressCol) {
        progressCol.classList.toggle('expanded');
    }
    iconEl.classList.toggle('rotated');
}

function openTaskModal(taskId = null) {
    currentEditTaskId = taskId;
    document.getElementById('keyTaskModalTitle').textContent = taskId ? '编辑重点工作' : '添加重点工作';
    document.getElementById('taskName').value = '';
    document.getElementById('taskSortOrder').value = '0';
    document.getElementById('taskId').value = taskId || '';
    document.getElementById('taskNodesContainer').innerHTML = '';

    // 渲染标签选项
    renderTaskTagOptions();

    // 使用已存在的modal实例或创建新的
    var modalElem = document.getElementById('keyTaskModal');
    var modalInstance = M.Modal.getInstance(modalElem);
    if (!modalInstance) {
        modalInstance = M.Modal.init(modalElem, {
            dismissible: true,
            startingTop: '5%'
        });
    }
    modalInstance.open();
}

function renderTaskTagOptions() {
    const container = document.getElementById('taskTagsContainer');
    container.innerHTML = taskTagsData.map(tag =>
        '<label style="display: inline-flex; align-items: center; cursor: pointer; margin-right: 12px; margin-bottom: 6px;">' +
            '<input type="checkbox" value="' + tag.id + '" class="task-tag-checkbox" style="margin-right: 6px; width: 16px; height: 16px;">' +
            '<span class="key-task-tag" style="background: ' + tag.color + '; margin-left: 2px;">' + tag.name + '</span>' +
        '</label>'
    ).join('');
}

function addTaskNode() {
    const container = document.getElementById('taskNodesContainer');
    const nodeId = Date.now();
    const nodeHtml = '<div class="row" style="margin-bottom: 8px;" id="node_row_' + nodeId + '">' +
        '<div class="col s3">' +
            '<input type="text" class="node-date" placeholder="日期" style="height: 2rem; font-size: 0.8rem;">' +
        '</div>' +
        '<div class="col s4">' +
            '<input type="text" class="node-desc" placeholder="事项描述" style="height: 2rem; font-size: 0.8rem;">' +
        '</div>' +
        '<div class="col s4">' +
            '<input type="text" class="node-progress" placeholder="进展情况" style="height: 2rem; font-size: 0.8rem;">' +
        '</div>' +
        '<div class="col s1">' +
            '<i class="material-icons red-text" style="cursor: pointer; line-height: 2rem;" onclick="removeTaskNode(' + nodeId + ')">close</i>' +
        '</div>' +
    '</div>';
    container.insertAdjacentHTML('beforeend', nodeHtml);
}

function removeTaskNode(nodeId) {
    document.getElementById('node_row_' + nodeId).remove();
}

function openTagModal() {
    renderTagList();
    var modal = M.Modal.init(document.getElementById('tagModal'), {
        dismissible: true,
        startingTop: '10%'
    });
    modal.open();
}

function renderTagList() {
    const container = document.getElementById('tagListContainer');
    container.innerHTML = taskTagsData.map(tag =>
        '<div style="display: flex; align-items: center; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid var(--border-light);">' +
            '<span class="key-task-tag" style="background: ' + tag.color + ';">' + tag.name + '</span>' +
            '<i class="material-icons red-text" style="cursor: pointer; font-size: 18px;" onclick="deleteTaskTag(' + tag.id + ')">close</i>' +
        '</div>'
    ).join('');
}

async function addTaskTag() {
    const name = document.getElementById('newTagName').value.trim();
    const color = document.getElementById('newTagColor').value;
    if (!name) {
        M.toast({html: '请输入标签名称', classes: 'rounded red'});
        return;
    }

    try {
        const res = await fetch('/api/task_tags', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, color })
        });
        if (res.ok) {
            await loadTaskTags();
            renderTaskTagOptions();
            renderTagList();
            document.getElementById('newTagName').value = '';
            M.toast({html: '标签已添加', classes: 'rounded'});
        }
    } catch (err) {
        M.toast({html: '添加标签失败', classes: 'rounded red'});
    }
}

async function deleteTaskTag(tagId) {
    if (!confirm('确定要删除此标签吗？')) return;
    try {
        const res = await fetch('/api/task_tags/' + tagId, { method: 'DELETE' });
        if (res.ok) {
            await loadTaskTags();
            renderTaskTagOptions();
            renderTagList();
            M.toast({html: '标签已删除', classes: 'rounded'});
        }
    } catch (err) {
        M.toast({html: '删除标签失败', classes: 'rounded red'});
    }
}

async function saveKeyTask() {
    const name = document.getElementById('taskName').value.trim();
    const sortOrder = parseInt(document.getElementById('taskSortOrder').value) || 0;

    if (!name) {
        M.toast({html: '请输入工作名称', classes: 'rounded red'});
        return;
    }

    // 收集任务节点
    const nodes = [];
    document.querySelectorAll('#taskNodesContainer .row').forEach(row => {
        const date = row.querySelector('.node-date').value.trim();
        const desc = row.querySelector('.node-desc').value.trim();
        const nodeProgress = row.querySelector('.node-progress').value.trim();
        if (date && desc) {
            nodes.push({ date, description: desc, progress: nodeProgress });
        }
    });

    // 收集标签
    const tagIds = [];
    document.querySelectorAll('.task-tag-checkbox:checked').forEach(cb => {
        tagIds.push(parseInt(cb.value));
    });

    const url = currentEditTaskId ? '/api/key_tasks/' + currentEditTaskId : '/api/key_tasks';
    const method = currentEditTaskId ? 'PUT' : 'POST';

    try {
        const res = await fetch(url, {
            method: method,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, sort_order: sortOrder, nodes, tag_ids: tagIds })
        });
        if (res.ok) {
            var modalElem = document.getElementById('keyTaskModal');
            var modalInstance = M.Modal.getInstance(modalElem);
            if (modalInstance) {
                modalInstance.close();
            }
            await loadKeyTasks();
            M.toast({html: currentEditTaskId ? '已更新' : '已添加', classes: 'rounded'});
        } else {
            M.toast({html: '保存失败: ' + res.status, classes: 'rounded red'});
        }
    } catch (err) {
        M.toast({html: '保存失败: ' + err, classes: 'rounded red'});
    }
}

function editKeyTask(taskId) {
    const task = keyTasksData.find(t => t.id === taskId);
    if (!task) {
        M.toast({html: '任务不存在', classes: 'rounded red'});
        return;
    }

    currentEditTaskId = taskId;
    document.getElementById('keyTaskModalTitle').textContent = '编辑重点工作';
    document.getElementById('taskName').value = task.name || '';
    document.getElementById('taskSortOrder').value = task.sort_order || 0;
    document.getElementById('taskId').value = taskId;

    // 渲染已有节点（按月份排序）
    const nodesContainer = document.getElementById('taskNodesContainer');
    nodesContainer.innerHTML = '';
    if (task.nodes && task.nodes.length > 0) {
        // 按月份排序
        const sortedNodes = [...task.nodes].sort((a, b) => {
            const ma = a.node_date.match(/(\d+)月/);
            const mb = b.node_date.match(/(\d+)月/);
            return (ma ? parseInt(ma[1]) : 0) - (mb ? parseInt(mb[1]) : 0);
        });
        sortedNodes.forEach(node => {
            const nodeId = Date.now() + Math.random();
            const nodeHtml = '<div class="row" style="margin-bottom: 8px;" id="node_row_' + nodeId + '">' +
                '<div class="col s3">' +
                    '<input type="text" class="node-date" placeholder="日期" value="' + (node.node_date || '') + '" style="height: 2rem; font-size: 0.8rem;">' +
                '</div>' +
                '<div class="col s4">' +
                    '<input type="text" class="node-desc" placeholder="事项描述" value="' + (node.description || '') + '" style="height: 2rem; font-size: 0.8rem;">' +
                '</div>' +
                '<div class="col s4">' +
                    '<input type="text" class="node-progress" placeholder="进展情况" value="' + (node.progress || '') + '" style="height: 2rem; font-size: 0.8rem;">' +
                '</div>' +
                '<div class="col s1">' +
                    '<i class="material-icons red-text" style="cursor: pointer; line-height: 2rem;" onclick="removeTaskNode(' + nodeId + ')">close</i>' +
                '</div>' +
            '</div>';
            nodesContainer.insertAdjacentHTML('beforeend', nodeHtml);
        });
    }

    // 渲染标签选项
    renderTaskTagOptions();

    // 勾选已有标签
    setTimeout(() => {
        if (task.tags) {
            task.tags.forEach(tag => {
                const cb = document.querySelector('.task-tag-checkbox[value="' + tag.id + '"]');
                if (cb) cb.checked = true;
            });
        }
    }, 100);

    // 打开modal
    var modalElem = document.getElementById('keyTaskModal');
    var modalInstance = M.Modal.getInstance(modalElem);
    if (!modalInstance) {
        modalInstance = M.Modal.init(modalElem, {
            dismissible: true,
            startingTop: '5%'
        });
    }
    modalInstance.open();
}

async function deleteKeyTask(taskId) {
    if (!confirm('确定要删除此重点工作吗？')) return;
    try {
        const res = await fetch('/api/key_tasks/' + taskId, { method: 'DELETE' });
        if (res.ok) {
            await loadKeyTasks();
            M.toast({html: '已删除', classes: 'rounded'});
        }
    } catch (err) {
        M.toast({html: '删除失败', classes: 'rounded red'});
    }
}

// ========== 微信提醒模块 ==========
let wechatRemindersData = [];
let wechatTemplatesData = [];
let isWechatReminderView = false;

function toggleWechatReminder() {
    const keyTaskSection = document.getElementById('keyTaskSection');
    const wechatSection = document.getElementById('wechatReminderSection');
    const taskInputGroup = document.getElementById('taskInputGroup');
    const wechatToggleIcon = document.getElementById('wechatToggleIcon');
    const taskTitleText = document.getElementById('taskTitleText');
    const leftIcon = document.querySelector('#taskCardHeader .left-icon');
    const wechatAddBtn = document.getElementById('wechatAddBtn');
    const wechatTemplateBtn = document.getElementById('wechatTemplateBtn');

    isWechatReminderView = !isWechatReminderView;

    if (isWechatReminderView) {
        keyTaskSection.style.display = 'none';
        wechatSection.style.display = 'block';
        taskInputGroup.style.display = 'none';
        wechatToggleIcon.innerText = 'chevron_left';
        taskTitleText.innerText = '微信提醒';
        leftIcon.innerText = 'chat';
        wechatAddBtn.style.display = 'inline-block';
        wechatTemplateBtn.style.display = 'inline-block';
        loadWechatReminders();
    } else {
        keyTaskSection.style.display = 'block';
        wechatSection.style.display = 'none';
        taskInputGroup.style.display = 'flex';
        wechatToggleIcon.innerText = 'chevron_right';
        taskTitleText.innerText = '重点工作';
        leftIcon.innerText = 'assignment';
        wechatAddBtn.style.display = 'none';
        wechatTemplateBtn.style.display = 'none';
    }
}

async function loadWechatReminders() {
    try {
        const res = await fetch('/api/wechat-reminders');
        wechatRemindersData = await res.json();
        renderWechatReminders();
    } catch (err) {
        console.error('加载微信提醒失败', err);
    }
}

function renderWechatReminders() {
    const container = document.getElementById('wechatReminderList');
    if (!container) return;

    if (wechatRemindersData.length === 0) {
        container.innerHTML = '<p style="color: var(--text-light); text-align: center; padding: 20px;">暂无微信提醒</p>';
        return;
    }

    container.innerHTML = wechatRemindersData.map((r, index) => {
        const targets = r.targets ? r.targets.map(t => t.target_name).join(', ') : '';
        const statusText = r.status === 1 ? '<span style="color: green;">已发送</span>' :
                           (r.status === 0 && r.send_time ? '<span style="color: orange;">定时待发</span>' : '<span style="color: #999;">待发送</span>');

        return `
            <div class="key-task-row" style="border-bottom: 1px solid var(--border-light);">
                <div class="key-task-col wechat-col-index">${index + 1}</div>
                <div class="key-task-col wechat-col-name">${r.content || ''}</div>
                <div class="key-task-col wechat-col-time">${r.required_time || ''}</div>
                <div class="key-task-col wechat-col-time">${r.send_time || ''}</div>
                <div class="key-task-col wechat-col-target">${targets}</div>
                <div class="key-task-col wechat-col-action">
                    ${r.status !== 1 ? '<i class="material-icons green-text" title="立即发送" onclick="sendNowWechatReminder(' + r.id + ')">send</i>' : ''}
                    <i class="material-icons red-text" title="删除" onclick="deleteWechatReminder(${r.id})">delete</i>
                </div>
            </div>
        `;
    }).join('');
}

function openAddWechatReminder() {
    document.getElementById('reminderContent').value = '';
    document.getElementById('reminderRequiredTime').value = '';
    document.getElementById('reminderSendTime').value = '';
    document.getElementById('reminderTargets').value = '';
    var modal = M.Modal.getInstance(document.getElementById('addWechatReminderModal'));
    modal.open();
}

async function submitWechatReminder() {
    const content = document.getElementById('reminderContent').value.trim();
    const requiredTime = document.getElementById('reminderRequiredTime').value.trim();
    const sendTimeInput = document.getElementById('reminderSendTime').value;
    const targetsStr = document.getElementById('reminderTargets').value.trim();

    if (!content) {
        M.toast({html: '提醒内容不能为空', classes: 'rounded red'});
        return;
    }

    // 解析发送时间
    let sendTime = '';
    if (sendTimeInput) {
        sendTime = sendTimeInput.replace('T', ' ');
    }

    // 解析目标人员
    const targets = targetsStr ? targetsStr.split(',').map(t => t.trim()).filter(t => t) : [];

    try {
        const res = await fetch('/api/wechat-reminders', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                content: content,
                required_time: requiredTime,
                send_time: sendTime,
                targets: targets
            })
        });

        if (res.ok) {
            M.toast({html: '添加成功', classes: 'rounded'});
            var modal = M.Modal.getInstance(document.getElementById('addWechatReminderModal'));
            modal.close();
            loadWechatReminders();
        } else {
            const err = await res.json();
            M.toast({html: err.error || '添加失败', classes: 'rounded red'});
        }
    } catch (err) {
        M.toast({html: '添加失败', classes: 'rounded red'});
    }
}

async function sendNowWechatReminder(reminderId) {
    try {
        const res = await fetch('/api/wechat-reminders/' + reminderId + '/send-now', {
            method: 'POST'
        });

        if (res.ok) {
            M.toast({html: '发送成功', classes: 'rounded'});
            loadWechatReminders();
        } else {
            const err = await res.json();
            M.toast({html: err.error || '发送失败', classes: 'rounded red'});
        }
    } catch (err) {
        M.toast({html: '发送失败', classes: 'rounded red'});
    }
}

async function deleteWechatReminder(reminderId) {
    if (!confirm('确定要删除此提醒吗？')) return;

    try {
        console.log('删除提醒 ID:', reminderId);
        const res = await fetch('/api/wechat-reminders/' + reminderId + '?t=' + Date.now(), {
            method: 'DELETE'
        });

        console.log('响应状态:', res.status);
        const text = await res.text();
        console.log('响应文本:', text);

        let data;
        try {
            data = JSON.parse(text);
        } catch {
            data = { error: text };
        }

        if (res.ok && data.status === 'ok') {
            M.toast({html: '已删除', classes: 'rounded'});
            // 从本地数据中移除
            const idToDelete = parseInt(reminderId);
            wechatRemindersData = wechatRemindersData.filter(r => r.id !== idToDelete && r.id !== reminderId);
            renderWechatReminders();
        } else {
            M.toast({html: '删除失败: ' + (data.error || JSON.stringify(data)), classes: 'rounded red'});
        }
    } catch (err) {
        console.error('删除失败:', err);
        M.toast({html: '删除失败: ' + err.message, classes: 'rounded red'});
    }
}

// 模板管理
async function loadWechatTemplates() {
    try {
        const res = await fetch('/api/wechat-reminder-templates');
        wechatTemplatesData = await res.json();
        renderWechatTemplates();
    } catch (err) {
        console.error('加载模板失败', err);
    }
}

function renderWechatTemplates() {
    const container = document.getElementById('templateListContainer');
    if (!container) return;

    if (wechatTemplatesData.length === 0) {
        container.innerHTML = '<p style="color: var(--text-light); text-align: center;">暂无模板</p>';
        return;
    }

    container.innerHTML = wechatTemplatesData.map(t => `
        <div style="display: flex; align-items: center; justify-content: space-between; padding: 8px; border-bottom: 1px solid var(--border-light);">
            <span>${t.name}</span>
            <i class="material-icons red-text" style="cursor: pointer;" onclick="deleteTemplate(${t.id})">delete</i>
        </div>
    `).join('');
}

function openTemplateModal() {
    loadWechatTemplates();
    document.getElementById('newTemplateName').value = '';
    document.getElementById('newTemplateContent').value = '';
    var modal = M.Modal.getInstance(document.getElementById('templateModal'));
    modal.open();
}

async function addTemplate() {
    const name = document.getElementById('newTemplateName').value.trim();
    const content = document.getElementById('newTemplateContent').value.trim();

    if (!name || !content) {
        M.toast({html: '模板名称和内容不能为空', classes: 'rounded red'});
        return;
    }

    try {
        const res = await fetch('/api/wechat-reminder-templates', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({name: name, content_template: content})
        });

        if (res.ok) {
            M.toast({html: '添加成功', classes: 'rounded'});
            loadWechatTemplates();
            document.getElementById('newTemplateName').value = '';
            document.getElementById('newTemplateContent').value = '';
        }
    } catch (err) {
        M.toast({html: '添加失败', classes: 'rounded red'});
    }
}

async function deleteTemplate(templateId) {
    if (!confirm('确定要删除此模板吗？')) return;

    try {
        const res = await fetch('/api/wechat-reminder-templates/' + templateId, {
            method: 'DELETE'
        });

        if (res.ok) {
            loadWechatTemplates();
        }
    } catch (err) {
        M.toast({html: '删除失败', classes: 'rounded red'});
    }
}

// ========== 督办提醒模块 ==========
let supervisionAssigns = [];
let supervisionDepts = [];
let supervisionLogs = [];
let editingSupervisionAssignId = null;
let editingSupervisionDeptId = null;

// 初始化
document.addEventListener('DOMContentLoaded', function() {
    loadSupervisionData();
});

// 加载所有数据
async function loadSupervisionData() {
    await Promise.all([
        loadSupervisionAssigns(),
        loadSupervisionDepts(),
        loadSupervisionLogs()
    ]);
}

// 标签页切换
function showSupervisionTab(tabName) {
    document.getElementById('supervision-items').style.display = 'none';
    document.getElementById('supervision-depts').style.display = 'none';
    document.getElementById('supervision-logs').style.display = 'none';
    document.getElementById('tab-btn-items').classList.remove('active');
    document.getElementById('tab-btn-depts').classList.remove('active');
    document.getElementById('tab-btn-logs').classList.remove('active');

    document.getElementById('supervision-' + tabName).style.display = 'block';
    document.getElementById('tab-btn-' + tabName).classList.add('active');
}

// ========== 督办清单 ==========
async function loadSupervisionAssigns() {
    try {
        const res = await fetch('/api/supervision/assignments');
        supervisionAssigns = await res.json();
        renderSupervisionAssigns();
    } catch (err) {
        console.error('加载督办清单失败:', err);
    }
}

function renderSupervisionAssigns() {
    const tbody = document.getElementById('supervisionList');
    if (supervisionAssigns.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align: center; color: var(--text-light);">暂无数据</td></tr>';
        return;
    }
    const statusMap = {'pending': '待办', 'reminded': '已提醒', 'completed': '已完成'};
    const statusClass = {'pending': 'status-pending', 'reminded': 'status-reminded', 'completed': 'status-completed'};

    tbody.innerHTML = supervisionAssigns.map(a => `
        <tr>
            <td>${a.task_code}</td>
            <td>${a.task_name}</td>
            <td>${a.dept_name}</td>
            <td>${a.due_date}</td>
            <td class="${statusClass[a.status] || ''}">${statusMap[a.status] || a.status}</td>
            <td>
                <i class="material-icons orange-text" style="cursor:pointer; font-size:20px;" title="发送提醒" onclick="sendSupervisionReminder(${a.id})">send</i>
                <i class="material-icons blue-text" style="cursor:pointer; font-size:20px; margin-left:8px;" title="编辑" onclick="editSupervisionAssign(${a.id})">edit</i>
                <i class="material-icons red-text" style="cursor:pointer; font-size:20px; margin-left:8px;" title="删除" onclick="deleteSupervisionAssign(${a.id})">delete</i>
            </td>
        </tr>
    `).join('');
}

function openSupervisionModal() {
    editingSupervisionAssignId = null;
    document.getElementById('supervisionAssignTitle').innerText = '添加督办事项';
    document.getElementById('supervisionTaskName').value = '';
    document.getElementById('supervisionDeptName').value = '';
    document.getElementById('supervisionDueDate').valueAsDate = new Date();
    document.getElementById('supervisionRemark').value = '';
    M.Modal.getInstance(document.getElementById('supervisionAssignModal')).open();
}

function editSupervisionAssign(id) {
    const a = supervisionAssigns.find(x => x.id === id);
    if (!a) return;
    editingSupervisionAssignId = id;
    document.getElementById('supervisionAssignTitle').innerText = '编辑督办事项';
    document.getElementById('supervisionTaskName').value = a.task_name;
    document.getElementById('supervisionDeptName').value = a.dept_name;
    document.getElementById('supervisionDueDate').value = a.due_date;
    document.getElementById('supervisionRemark').value = a.remark || '';
    M.Modal.getInstance(document.getElementById('supervisionAssignModal')).open();
}

async function saveSupervisionAssign() {
    const task_name = document.getElementById('supervisionTaskName').value.trim();
    const dept_name = document.getElementById('supervisionDeptName').value.trim();
    const due_date = document.getElementById('supervisionDueDate').value;
    const remark = document.getElementById('supervisionRemark').value.trim();

    if (!task_name || !dept_name || !due_date) {
        M.toast({html: '请填写事项名称、科室和截止日期', classes: 'rounded red'});
        return;
    }

    if (editingSupervisionAssignId) {
        await fetch('/api/supervision/assignments/' + editingSupervisionAssignId, {
            method: 'PUT',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({due_date, remark})
        });
    } else {
        // 自动生成编号：DB+日期+序号
        const today = new Date().toISOString().slice(0, 10).replace(/-/g, '');
        const count = supervisionAssigns.filter(a => a.task_code && a.task_code.startsWith('DB' + today)).length + 1;
        const task_code = 'DB' + today + String(count).padStart(2, '0');

        await fetch('/api/supervision/assignments', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({task_code, task_name, dept_name, due_date, remark})
        });
    }

    M.Modal.getInstance(document.getElementById('supervisionAssignModal')).close();
    loadSupervisionAssigns();
}

async function deleteSupervisionAssign(id) {
    if (!confirm('确定要删除此事项吗？')) return;
    await fetch('/api/supervision/assignments/' + id, {method: 'DELETE'});
    loadSupervisionAssigns();
}

async function triggerSupervisionSend() {
    if (!confirm('确定要立即发送今日提醒吗？')) return;
    const res = await fetch('/api/supervision/send-now', {method: 'POST'});
    const data = await res.json();
    M.toast({html: data.message || '发送已启动', classes: 'rounded'});
    setTimeout(loadSupervisionAssigns, 3000);
}

async function sendSupervisionReminder(id) {
    if (!confirm('确定要向该科室发送微信提醒吗？')) return;
    const res = await fetch('/api/supervision/send-one/' + id, {method: 'POST'});
    const data = await res.json();
    M.toast({html: data.message || data.error || '发送完成', classes: res.ok ? 'rounded' : 'rounded red'});
    if (res.ok) setTimeout(loadSupervisionAssigns, 2000);
}

// ========== 科室映射 ==========
async function loadSupervisionDepts() {
    try {
        const res = await fetch('/api/supervision/departments');
        supervisionDepts = await res.json();
        renderSupervisionDepts();
    } catch (err) {
        console.error('加载科室映射失败:', err);
    }
}

function renderSupervisionDepts() {
    const tbody = document.getElementById('supervisionDeptList');
    if (supervisionDepts.length === 0) {
        tbody.innerHTML = '<tr><td colspan="3" style="text-align: center; color: var(--text-light);">暂无数据</td></tr>';
        return;
    }
    tbody.innerHTML = supervisionDepts.map(d => `
        <tr>
            <td>${d.dept_name}</td>
            <td>${d.wechat_name}</td>
            <td>
                <i class="material-icons blue-text" style="cursor:pointer; font-size:20px;" title="编辑" onclick="editSupervisionDept(${d.id})">edit</i>
                <i class="material-icons red-text" style="cursor:pointer; font-size:20px; margin-left:8px;" title="删除" onclick="deleteSupervisionDept(${d.id})">delete</i>
            </td>
        </tr>
    `).join('');
}

function openSupervisionDeptModal() {
    editingSupervisionDeptId = null;
    document.getElementById('supervisionDeptTitle').innerText = '添加科室';
    document.getElementById('supervisionDeptNameInput').value = '';
    document.getElementById('supervisionDeptWechat').value = '';
    M.Modal.getInstance(document.getElementById('supervisionDeptModal')).open();
}

function editSupervisionDept(id) {
    const d = supervisionDepts.find(x => x.id === id);
    if (!d) return;
    editingSupervisionDeptId = id;
    document.getElementById('supervisionDeptTitle').innerText = '编辑科室';
    document.getElementById('supervisionDeptNameInput').value = d.dept_name;
    document.getElementById('supervisionDeptWechat').value = d.wechat_name;
    M.Modal.getInstance(document.getElementById('supervisionDeptModal')).open();
}

async function saveSupervisionDept() {
    const dept_name = document.getElementById('supervisionDeptNameInput').value.trim();
    const wechat_name = document.getElementById('supervisionDeptWechat').value.trim();

    if (!dept_name || !wechat_name) {
        M.toast({html: '请填写科室名称和微信名称', classes: 'rounded red'});
        return;
    }

    if (editingSupervisionDeptId) {
        await fetch('/api/supervision/departments/' + editingSupervisionDeptId, {
            method: 'PUT',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({dept_name, wechat_name})
        });
    } else {
        await fetch('/api/supervision/departments', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({dept_name, wechat_name})
        });
    }

    M.Modal.getInstance(document.getElementById('supervisionDeptModal')).close();
    loadSupervisionDepts();
}

async function deleteSupervisionDept(id) {
    if (!confirm('确定要删除此科室吗？')) return;
    await fetch('/api/supervision/departments/' + id, {method: 'DELETE'});
    loadSupervisionDepts();
}

// ========== 发送日志 ==========
async function loadSupervisionLogs() {
    try {
        const res = await fetch('/api/supervision/logs');
        supervisionLogs = await res.json();
        renderSupervisionLogs();
    } catch (err) {
        console.error('加载发送日志失败:', err);
    }
}

function renderSupervisionLogs() {
    const tbody = document.getElementById('supervisionLogList');
    if (supervisionLogs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; color: var(--text-light);">暂无数据</td></tr>';
        return;
    }
    tbody.innerHTML = supervisionLogs.map(l => `
        <tr>
            <td>${l.send_time}</td>
            <td>${l.task_code}</td>
            <td>${l.task_name}</td>
            <td>${l.dept_name}</td>
            <td>${l.due_date}</td>
        </tr>
    `).join('');
}