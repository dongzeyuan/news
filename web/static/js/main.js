/**
 * 主入口文件
 * 负责初始化所有模块和工具类
 */

// 工具类已在各自文件中挂载到 window
// API 类已在 fetch.js 中挂载
// 模块类已在各模块文件中挂载

// 页面初始化
document.addEventListener('DOMContentLoaded', function() {
    // 1. 先渲染省份标签（同步）- 点击第一个省份显示新闻
    if (window.provinces && window.provinces.length) {
        const firstTab = document.querySelector('.p-tab');
        if (firstTab) firstTab.click();
    }

    // 2. 初始化 Modal 实例（避免弹窗报错）
    if (typeof M !== 'undefined') {
        M.Modal.init(document.getElementById('supervisionAssignModal'), {
            dismissible: true,
            startingTop: '10%'
        });
        M.Modal.init(document.getElementById('supervisionDeptModal'), {
            dismissible: true,
            startingTop: '10%'
        });
        M.Modal.init(document.getElementById('addTopicModal'), {
            dismissible: true,
            startingTop: '10%'
        });
        M.Modal.init(document.getElementById('editTodoModal'), {
            dismissible: true,
            startingTop: '10%'
        });
        M.Modal.init(document.getElementById('promptModal'), {
            dismissible: true,
            startingTop: '10%'
        });
        M.Modal.init(document.getElementById('keyTaskModal'), {
            dismissible: true,
            startingTop: '5%'
        });
        M.Modal.init(document.getElementById('tagModal'), {
            dismissible: true,
            startingTop: '10%'
        });
        M.Modal.init(document.getElementById('exportModal'), {
            dismissible: true,
            startingTop: '10%'
        });
    }

    // 3. 加载各模块数据
    if (typeof loadTopics === 'function') loadTopics();
    if (typeof loadTodos === 'function') loadTodos();
    if (typeof loadPrompts === 'function') loadPrompts();
    if (typeof loadKeyTasks === 'function') loadKeyTasks();
    if (typeof loadTaskTags === 'function') loadTaskTags();
});

// ========== 刷新情报相关（保留全局函数）==========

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
            Toast.info('正在抓取各省情报...');
            pollFetchStatus();
        } else if (data.status === 'running') {
            Toast.info('情报抓取进行中...');
            pollFetchStatus();
        } else {
            Toast.error(data.message || '抓取失败');
            isFetching = false;
            btn.style.animation = '';
        }
    } catch (err) {
        Toast.error('请求失败');
        isFetching = false;
        btn.style.animation = '';
    }
}

function pollFetchStatus() {
    if (fetchInterval) clearInterval(fetchInterval);
    fetchInterval = setInterval(async function() {
        try {
            const res = await fetch('/fetch/status');
            const data = await res.json();
            if (data.status === 'completed') {
                clearInterval(fetchInterval);
                isFetching = false;
                const btn = document.getElementById('fetchBtn');
                btn.style.animation = '';
                Toast.success('情报抓取完成');

                // 刷新省份情报数据
                if (typeof refreshProvinceNews === 'function') {
                    refreshProvinceNews();
                }

                // 触发省份 Tab 点击以刷新显示
                const activeTab = document.querySelector('.p-tab.active');
                if (activeTab) {
                    const province = activeTab.textContent;
                    if (typeof showNews === 'function') {
                        showNews(activeTab, province);
                    }
                }
            } else if (data.status === 'error') {
                clearInterval(fetchInterval);
                isFetching = false;
                const btn = document.getElementById('fetchBtn');
                btn.style.animation = '';
                Toast.error('抓取出错: ' + (data.error || ''));
            }
        } catch (err) {
            console.error('轮询状态失败', err);
        }
    }, 2000);
}

// ========== 省份情报刷新（保留全局函数）==========

function refreshProvinceNews() {
    // 刷新当前显示的省份新闻（调用已存在的刷新逻辑）
    const activeTab = document.querySelector('.p-tab.active');
    if (activeTab) {
        const province = activeTab.textContent;
        if (typeof showNews === 'function') {
            showNews(activeTab, province);
        }
    }
}

// 页面加载时初始化省份情报
// (已在上面的 DOMContentLoaded 中处理)

// 导出startFetch供全局使用
window.startFetch = startFetch;