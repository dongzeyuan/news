/**
 * 待办模块
 */

const TodosModule = {
    // 状态
    todos: [],
    done: [],
    expanded: false,

    /**
     * 加载待办数据
     */
    load: async function() {
        try {
            const allTodos = await TodosApi.list();
            this.todos = allTodos.filter(t => t.status === 0);
            this.done = allTodos.filter(t => t.status === 1);
            this.render();
        } catch (err) {
            Toast.error('加载待办失败: ' + err.message);
        }
    },

    /**
     * 渲染待办列表
     */
    render: function() {
        // 待办
        const todoContainer = document.getElementById('todoContainer');
        if (todoContainer) {
            todoContainer.innerHTML = this.todos.map(t => `
                <div class="list-item" style="line-height: 1.8;">
                    <span class="text" style="font-size: 0.85rem; color: var(--color-link);">${t.content}</span>
                    <div class="list-btns">
                        <i class="material-icons blue-text" onclick="TodosModule.edit(${t.id})">edit</i>
                        <i class="material-icons green-text" onclick="TodosModule.complete(${t.id})">check_circle</i>
                        <i class="material-icons red-text" onclick="TodosModule.delete(${t.id})">delete</i>
                    </div>
                </div>
            `).join('');
        }

        // 已办
        const doneContainer = document.getElementById('doneContainer');
        if (doneContainer) {
            doneContainer.innerHTML = this.done.map(t => `
                <div class="list-item" style="line-height: 1.8; opacity: 0.7;">
                    <span class="text" style="font-size: 0.85rem; color: var(--text-light); text-decoration: line-through;">${t.content}</span>
                    <div class="list-btns">
                        <i class="material-icons green-text" onclick="TodosModule.undo(${t.id})">undo</i>
                        <i class="material-icons red-text" onclick="TodosModule.delete(${t.id})">delete</i>
                    </div>
                </div>
            `).join('') || '<p style="color: var(--text-light); text-align: center; padding: 20px;">暂无已办工作</p>';
        }
    },

    /**
     * 切换待办/已办显示
     */
    toggleExpand: function() {
        this.expanded = !this.expanded;
        const todoCard = document.getElementById('todoCard');
        const doneCard = document.getElementById('doneCard');

        if (this.expanded) {
            todoCard.style.display = 'none';
            doneCard.style.display = 'block';
        } else {
            todoCard.style.display = 'block';
            doneCard.style.display = 'none';
        }
    },

    /**
     * 处理待办输入操作
     */
    handleAction: async function() {
        const group = document.getElementById('todoInputGroup');
        const input = document.getElementById('todoInput');
        const icon = document.getElementById('todoIcon');

        if (!group.classList.contains('active')) {
            group.classList.add('active');
            icon.innerText = 'check';
            input.focus();
        } else {
            if (input.value.trim()) {
                try {
                    await TodosApi.create(input.value.trim());
                    input.value = '';
                    await this.load();
                    Toast.success('待办已添加');
                } catch (err) {
                    Toast.error('添加失败');
                }
            }
            group.classList.remove('active');
            icon.innerText = 'add';
        }
    },

    /**
     * 打开编辑弹窗
     * @param {number} id - 待办 ID
     */
    edit: function(id) {
        const todo = this.todos.find(t => t.id === id);
        if (!todo) return;
        document.getElementById('editTodoId').value = id;
        document.getElementById('editTodoContent').value = todo.content;
        const modalElem = document.getElementById('editTodoModal');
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
     * 提交编辑
     */
    submitEdit: async function() {
        const id = document.getElementById('editTodoId').value;
        const content = document.getElementById('editTodoContent').value.trim();
        if (!content) {
            Toast.error('待办内容不能为空');
            return;
        }
        try {
            await TodosApi.update(id, { content: content });
            M.Modal.getInstance(document.getElementById('editTodoModal'))?.close();
            await this.load();
            Toast.success('已更新');
        } catch (err) {
            Toast.error('更新失败');
        }
    },

    /**
     * 完成待办
     * @param {number} id - 待办 ID
     */
    complete: async function(id) {
        try {
            await TodosApi.update(id, { status: 1 });
            await this.load();
            Toast.success('任务已完成');
        } catch (err) {
            Toast.error('操作失败');
        }
    },

    /**
     * 撤销完成
     * @param {number} id - 待办 ID
     */
    undo: async function(id) {
        try {
            await TodosApi.update(id, { status: 0 });
            await this.load();
            Toast.success('已移回待办');
        } catch (err) {
            Toast.error('操作失败');
        }
    },

    /**
     * 删除待办
     * @param {number} id - 待办 ID
     */
    delete: async function(id) {
        if (!confirm('确定要删除这条待办吗？')) return;
        try {
            await TodosApi.delete(id);
            await this.load();
            Toast.success('已删除');
        } catch (err) {
            Toast.error('删除失败');
        }
    }
};

// 挂载到全局
window.TodosModule = TodosModule;

// 兼容旧代码
window.loadTodos = TodosModule.load.bind(TodosModule);
window.toggleTodoExpand = TodosModule.toggleExpand.bind(TodosModule);
window.handleTodoAction = TodosModule.handleAction.bind(TodosModule);
window.editTodo = TodosModule.edit.bind(TodosModule);
window.submitEditTodo = TodosModule.submitEdit.bind(TodosModule);
window.completeTask = TodosModule.complete.bind(TodosModule);
window.undoTask = TodosModule.undo.bind(TodosModule);
window.deleteTodo = TodosModule.delete.bind(TodosModule);