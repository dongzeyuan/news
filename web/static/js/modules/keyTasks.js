/**
 * 重点工作模块
 */

const KeyTasksModule = {
    // 状态
    data: [],
    tags: [],
    currentEditId: null,

    /**
     * 加载重点工作数据
     */
    load: async function() {
        try {
            this.data = await KeyTasksApi.list();
            this.tags = await KeyTasksApi.listTags();
            this.render();
        } catch (err) {
            Toast.error('加载重点工作失败');
        }
    },

    /**
     * 加载标签数据
     */
    loadTags: async function() {
        try {
            this.tags = await KeyTasksApi.listTags();
        } catch (err) {
            console.error('加载标签失败', err);
        }
    },

    /**
     * 渲染重点工作列表 - 展开/收起交互
     */
    render: function() {
        const container = document.getElementById('keyTaskList');
        if (!container) return;

        if (this.data.length === 0) {
            container.innerHTML = '<p style="color: var(--text-light); text-align: center;">暂无重点工作</p>';
            return;
        }

        // 获取当前月份
        const now = new Date();
        const currentMonth = now.getMonth() + 1;

        container.innerHTML = this.data.map((task, index) => {
            // 标签HTML
            const tagsHtml = task.tags && task.tags.length > 0
                ? task.tags.map(tag =>
                    '<span class="key-task-tag" style="background: ' + tag.color + ';">' + tag.name + '</span>'
                ).join('')
                : '';

            // 解析节点并排序
            const sortedNodes = task.nodes ? [...task.nodes].sort((a, b) => {
                const ma = a.node_date.match(/(\d+)月/);
                const mb = b.node_date.match(/(\d+)月/);
                return (ma ? parseInt(ma[1]) : 0) - (mb ? parseInt(mb[1]) : 0);
            }) : [];

            // 找到当前月或最新的节点作为收起时显示的内容
            let displayNode = null;
            sortedNodes.forEach(node => {
                const monthMatch = node.node_date.match(/(\d+)月/);
                if (monthMatch && parseInt(monthMatch[1]) === currentMonth) {
                    displayNode = node;
                }
            });
            if (!displayNode && sortedNodes.length > 0) {
                displayNode = sortedNodes[sortedNodes.length - 1];
            }

            const collapsedNodes = displayNode ? displayNode.description : '暂无节点';
            const collapsedProgress = displayNode && displayNode.progress ? displayNode.progress : '暂无进展';

            // 生成双轴时间轴 - 计划节点
            const planNodesHtml = sortedNodes.length > 0
                ? '<div class="key-task-timeline-section">' +
                    '<div class="key-task-timeline-title"><i class="material-icons" style="font-size:16px;">event</i> 计划节点</div>' +
                    sortedNodes.map(node => {
                        const monthMatch = node.node_date.match(/(\d+)月/);
                        const isActive = monthMatch && parseInt(monthMatch[1]) === currentMonth;
                        return '<div class="key-task-node' + (isActive ? ' active' : '') + '">' +
                            '<div class="key-task-node-label">' + (monthMatch ? monthMatch[1] + '月' : '') + '</div>' +
                            '<div class="key-task-node-card">' + node.description + '</div>' +
                        '</div>';
                    }).join('') +
                  '</div>'
                : '';

            // 生成双轴时间轴 - 实际进展
            const progressNodesHtml = sortedNodes.length > 0
                ? '<div class="key-task-timeline-section">' +
                    '<div class="key-task-timeline-title"><i class="material-icons" style="font-size:16px;">check_circle</i> 实际进展</div>' +
                    sortedNodes.map(node => {
                        const monthMatch = node.node_date.match(/(\d+)月/);
                        const hasProgress = node.progress && node.progress.trim();
                        const isDone = hasProgress && node.progress.includes('完成');
                        if (!hasProgress) return '';
                        return '<div class="key-task-node' + (isDone ? ' active' : '') + '">' +
                            '<div class="key-task-node-label">' + (monthMatch ? monthMatch[1] + '月' : '') + '</div>' +
                            '<div class="key-task-node-card progress-card' + (isDone ? ' done' : '') + '">' +
                                '<b>进展：</b>' + node.progress +
                            '</div>' +
                        '</div>';
                    }).join('') +
                  '</div>'
                : '';

            const hasNodes = task.nodes && task.nodes.length > 0;

            // 展开内容HTML
            const detailHtml = hasNodes
                ? '<div class="key-task-dual-timeline">' + planNodesHtml + progressNodesHtml + '</div>'
                : '<p style="color: var(--text-light); text-align: center; padding: 20px;">暂无节点信息</p>';

            return '<div class="key-task-item" id="keytask-' + task.id + '">' +
                // 收起时的横向布局
                '<div class="key-task-header" onclick="toggleKeyTask(this)">' +
                    '<div class="key-task-index">' + (index + 1) + '</div>' +
                    '<div class="key-task-name">' + task.name + '</div>' +
                    '<div class="key-task-nodes-col">' + collapsedNodes + '</div>' +
                    '<div class="key-task-tags-col">' + tagsHtml + '</div>' +
                    '<div class="key-task-toggle-col">' +
                        '<i class="material-icons key-task-toggle-icon">expand_more</i>' +
                    '</div>' +
                '</div>' +
                // 展开内容区域
                '<div class="key-task-content-wrapper">' +
                    '<div class="key-task-content-inner">' +
                        '<div class="key-task-detail">' + detailHtml + '</div>' +
                    '</div>' +
                '</div>' +
            '</div>';
        }).join('');
    },

    /**
     * 打开弹窗
     * @param {number} taskId - 任务 ID（null 表示新增）
     */
    openModal: function(taskId = null) {
        this.currentEditId = taskId;
        document.getElementById('keyTaskModalTitle').textContent = taskId ? '编辑重点工作' : '添加重点工作';
        document.getElementById('taskName').value = '';
        document.getElementById('taskSortOrder').value = '0';
        document.getElementById('taskId').value = taskId || '';
        document.getElementById('taskNodesContainer').innerHTML = '';

        this.renderTagOptions();

        var modalElem = document.getElementById('keyTaskModal');
        var modalInstance = M.Modal.getInstance(modalElem);
        if (!modalInstance) {
            modalInstance = M.Modal.init(modalElem, {
                dismissible: true,
                startingTop: '5%'
            });
        }
        modalInstance.open();
    },

    /**
     * 渲染标签选项
     */
    renderTagOptions: function() {
        const container = document.getElementById('taskTagsContainer');
        container.innerHTML = this.tags.map(tag =>
            '<label style="display: inline-flex; align-items: center; cursor: pointer; margin-right: 12px; margin-bottom: 6px;">' +
                '<input type="checkbox" value="' + tag.id + '" class="task-tag-checkbox" style="margin-right: 6px; width: 16px; height: 16px;">' +
                '<span class="key-task-tag" style="background: ' + tag.color + '; margin-left: 2px;">' + tag.name + '</span>' +
            '</label>'
        ).join('');
    },

    /**
     * 添加节点
     */
    addNode: function() {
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
                '<i class="material-icons red-text" style="cursor: pointer; line-height: 2rem;" onclick="KeyTasksModule.removeNode(' + nodeId + ')">close</i>' +
            '</div>' +
        '</div>';
        container.insertAdjacentHTML('beforeend', nodeHtml);
    },

    /**
     * 移除节点
     * @param {number} nodeId - 节点 ID
     */
    removeNode: function(nodeId) {
        document.getElementById('node_row_' + nodeId).remove();
    },

    /**
     * 打开编辑弹窗
     * @param {number} taskId - 任务 ID
     */
    edit: function(taskId) {
        const task = this.data.find(t => t.id === taskId);
        if (!task) {
            Toast.error('任务不存在');
            return;
        }

        this.currentEditId = taskId;
        document.getElementById('keyTaskModalTitle').textContent = '编辑重点工作';
        document.getElementById('taskName').value = task.name || '';
        document.getElementById('taskSortOrder').value = task.sort_order || 0;
        document.getElementById('taskId').value = taskId;

        // 渲染已有节点
        const nodesContainer = document.getElementById('taskNodesContainer');
        nodesContainer.innerHTML = '';
        if (task.nodes && task.nodes.length > 0) {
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
                        '<i class="material-icons red-text" style="cursor: pointer; line-height: 2rem;" onclick="KeyTasksModule.removeNode(' + nodeId + ')">close</i>' +
                    '</div>' +
                '</div>';
                nodesContainer.insertAdjacentHTML('beforeend', nodeHtml);
            });
        }

        this.renderTagOptions();

        // 勾选已有标签
        setTimeout(() => {
            if (task.tags) {
                task.tags.forEach(tag => {
                    const cb = document.querySelector('.task-tag-checkbox[value="' + tag.id + '"]');
                    if (cb) cb.checked = true;
                });
            }
        }, 100);

        var modalElem = document.getElementById('keyTaskModal');
        var modalInstance = M.Modal.getInstance(modalElem);
        if (!modalInstance) {
            modalInstance = M.Modal.init(modalElem, {
                dismissible: true,
                startingTop: '5%'
            });
        }
        modalInstance.open();
    },

    /**
     * 保存重点工作
     */
    save: async function() {
        const name = document.getElementById('taskName').value.trim();
        const sortOrder = parseInt(document.getElementById('taskSortOrder').value) || 0;

        if (!name) {
            Toast.error('请输入工作名称');
            return;
        }

        // 收集节点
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

        const url = this.currentEditId ? '/api/key_tasks/' + this.currentEditId : '/api/key_tasks';
        const method = this.currentEditId ? 'PUT' : 'POST';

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
                await this.load();
                Toast.success(this.currentEditId ? '已更新' : '已添加');
            } else {
                Toast.error('保存失败: ' + res.status);
            }
        } catch (err) {
            Toast.error('保存失败: ' + err);
        }
    },

    /**
     * 删除重点工作
     * @param {number} taskId - 任务 ID
     */
    delete: async function(taskId) {
        if (!confirm('确定要删除此重点工作吗？')) return;
        try {
            await KeyTasksApi.delete(taskId);
            await this.load();
            Toast.success('已删除');
        } catch (err) {
            Toast.error('删除失败');
        }
    },

    // 标签管理
    /**
     * 打开标签弹窗
     */
    openTagModal: function() {
        this.renderTagList();
        var modal = M.Modal.init(document.getElementById('tagModal'), {
            dismissible: true,
            startingTop: '10%'
        });
        modal.open();
    },

    /**
     * 渲染标签列表
     */
    renderTagList: function() {
        const container = document.getElementById('tagListContainer');
        container.innerHTML = this.tags.map(tag =>
            '<div style="display: flex; align-items: center; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid var(--border-light);">' +
                '<span class="key-task-tag" style="background: ' + tag.color + ';">' + tag.name + '</span>' +
                '<i class="material-icons red-text" style="cursor: pointer; font-size: 18px;" onclick="KeyTasksModule.deleteTag(' + tag.id + ')">close</i>' +
            '</div>'
        ).join('');
    },

    /**
     * 添加标签
     */
    addTag: async function() {
        const name = document.getElementById('newTagName').value.trim();
        const color = document.getElementById('newTagColor').value;
        if (!name) {
            Toast.error('请输入标签名称');
            return;
        }

        try {
            await KeyTasksApi.createTag({ name, color });
            await this.loadTags();
            this.renderTagOptions();
            this.renderTagList();
            document.getElementById('newTagName').value = '';
            Toast.success('标签已添加');
        } catch (err) {
            Toast.error('添加标签失败');
        }
    },

    /**
     * 删除标签
     * @param {number} tagId - 标签 ID
     */
    deleteTag: async function(tagId) {
        if (!confirm('确定要删除此标签吗？')) return;
        try {
            await KeyTasksApi.deleteTag(tagId);
            await this.loadTags();
            this.renderTagOptions();
            this.renderTagList();
            Toast.success('标签已删除');
        } catch (err) {
            Toast.error('删除标签失败');
        }
    }
};

// 兼容旧代码
window.loadKeyTasks = KeyTasksModule.load.bind(KeyTasksModule);
window.loadTaskTags = KeyTasksModule.loadTags.bind(KeyTasksModule);
window.openTaskModal = KeyTasksModule.openModal.bind(KeyTasksModule);
window.addTaskNode = KeyTasksModule.addNode.bind(KeyTasksModule);
window.removeTaskNode = KeyTasksModule.removeNode.bind(KeyTasksModule);
window.openTagModal = KeyTasksModule.openTagModal.bind(KeyTasksModule);
window.addTaskTag = KeyTasksModule.addTag.bind(KeyTasksModule);
window.deleteTaskTag = KeyTasksModule.deleteTag.bind(KeyTasksModule);
window.saveKeyTask = KeyTasksModule.save.bind(KeyTasksModule);
window.editKeyTask = KeyTasksModule.edit.bind(KeyTasksModule);
window.deleteKeyTask = KeyTasksModule.delete.bind(KeyTasksModule);

// 展开/收起交互
window.toggleKeyTask = function(headerEl) {
    const itemEl = headerEl.closest('.key-task-item');
    if (itemEl) {
        itemEl.classList.toggle('active');
    }
};