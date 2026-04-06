/**
 * 指令模块
 */

const PromptsModule = {
    // 状态
    prompts: [],
    data: [],
    currentEditId: null,

    /**
     * 加载指令数据
     */
    load: async function() {
        try {
            this.data = await PromptsApi.list();
            this.prompts = this.data.map(p => p.name);
            this.render();
        } catch (err) {
            Toast.error('加载指令失败: ' + err.message);
        }
    },

    /**
     * 渲染指令列表
     */
    render: function() {
        document.getElementById('promptGrid').innerHTML = this.data.map(p => `
            <div class="prompt-chip">
                <span onclick="PromptsModule.copy(${p.id})">${p.name}</span>
                <div class="list-btns">
                    <i class="material-icons" style="font-size: 14px;" onclick="PromptsModule.edit(${p.id})">edit</i>
                    <i class="material-icons" style="font-size: 14px; color: #dc2626;" onclick="PromptsModule.delete(${p.id})">delete</i>
                </div>
            </div>
        `).join('');
    },

    /**
     * 处理指令输入操作
     */
    handleAction: function() {
        const group = document.getElementById('promptInputGroup');
        const input = document.getElementById('promptInput');
        const icon = document.getElementById('promptIcon');

        if (!group.classList.contains('active')) {
            group.classList.add('active');
            icon.innerText = 'check';
            input.focus();
        } else {
            if (input.value.trim()) {
                this.openModal(null, input.value.trim(), '');
            }
            group.classList.remove('active');
            icon.innerText = 'add';
            input.value = '';
        }
    },

    /**
     * 打开编辑弹窗
     * @param {number} id - 指令 ID
     * @param {string} name - 指令名称
     * @param {string} content - 指令内容
     */
    openModal: function(id = null, name = '', content = '') {
        this.currentEditId = id;
        document.getElementById('promptModalName').value = name;
        document.getElementById('promptModalContent').value = content;
        const modalElem = document.getElementById('promptModal');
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
     * 打开编辑弹窗（从列表点击）
     * @param {number} id - 指令 ID
     */
    edit: function(id) {
        const promptItem = this.data.find(item => item.id === id);
        if (!promptItem) return;
        this.openModal(id, promptItem.name, promptItem.content);
    },

    /**
     * 提交保存
     */
    save: async function() {
        const name = document.getElementById('promptModalName').value.trim();
        const content = document.getElementById('promptModalContent').value.trim();
        if (!name || !content) {
            Toast.error('名称和内容不能为空');
            return;
        }

        try {
            if (this.currentEditId) {
                await PromptsApi.update(this.currentEditId, { name, content });
            } else {
                await PromptsApi.create(name, content);
            }
            await this.load();
            M.Modal.getInstance(document.getElementById('promptModal'))?.close();
            Toast.success(this.currentEditId ? '已更新' : '指令已添加');
        } catch (err) {
            Toast.error('操作失败');
        }
    },

    /**
     * 复制指令内容
     * @param {number} id - 指令 ID
     */
    copy: function(id) {
        const promptItem = this.data.find(item => item.id === id);
        if (promptItem) {
            navigator.clipboard.writeText(promptItem.content);
            Toast.success(`已复制指令: ${promptItem.name}`);
        }
    },

    /**
     * 删除指令
     * @param {number} id - 指令 ID
     */
    delete: async function(id) {
        if (!confirm('确定要删除这条指令吗？')) return;
        try {
            await PromptsApi.delete(id);
            await this.load();
            Toast.success('已删除');
        } catch (err) {
            Toast.error('删除失败');
        }
    }
};

// 挂载到全局
window.PromptsModule = PromptsModule;

// 兼容旧代码
window.loadPrompts = PromptsModule.load.bind(PromptsModule);
window.handlePromptAction = PromptsModule.handleAction.bind(PromptsModule);
window.openPromptModal = PromptsModule.openModal.bind(PromptsModule);
window.editPrompt = PromptsModule.edit.bind(PromptsModule);
window.savePromptEdit = PromptsModule.save.bind(PromptsModule);
window.copyPrompt = PromptsModule.copy.bind(PromptsModule);
window.deletePrompt = PromptsModule.delete.bind(PromptsModule);

// 兼容 createPrompt 函数调用（从输入框添加）
window.createPrompt = async function(name, content) {
    try {
        await PromptsApi.create(name, content);
        await PromptsModule.load();
        Toast.success('指令已添加');
    } catch (err) {
        Toast.error('添加失败');
    }
};