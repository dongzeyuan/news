/**
 * 督办提醒模块
 */

const SupervisionModule = {
    // 状态
    assigns: [],
    depts: [],
    logs: [],
    newItemId: null,  // 新增项的ID用于闪烁动画
    editingId: null,  // 当前编辑的项ID

    /**
     * 加载所有数据
     */
    loadData: async function() {
        await Promise.all([
            this.loadAssigns(),
            this.loadDepts(),
            this.loadLogs()
        ]);
    },

    /**
     * 加载督办清单
     */
    loadAssigns: async function() {
        try {
            const res = await SupervisionApi.listAssignments();
            this.assigns = res;
            this.renderAssigns();
        } catch (err) {
            console.error('加载督办清单失败:', err);
        }
    },

    /**
     * 从顶部输入框新增
     */
    addFromInput: async function() {
        const taskNameInput = document.getElementById('supervisionTaskNameInput');
        const deptNameInput = document.getElementById('supervisionDeptNameInput');
        const dueDateInput = document.getElementById('supervisionDueDateInput');

        const task_name = taskNameInput.value.trim();
        const dept_name = deptNameInput.value.trim();
        const due_date = dueDateInput.value;

        if (!task_name || !due_date) {
            Toast.error('请填写事项名称和截止日期');
            return;
        }

        try {
            // 生成编号
            const today = new Date().toISOString().slice(0, 10).replace(/-/g, '');
            const count = this.assigns.filter(a => a.task_code && a.task_code.startsWith('DB' + today)).length + 1;
            const task_code = 'DB' + today + String(count).padStart(2, '0');

            const newItem = await SupervisionApi.createAssignment({
                task_code,
                task_name,
                dept_name: dept_name || '未指定',
                due_date,
                remark: ''
            });

            // 清空输入框
            taskNameInput.value = '';
            deptNameInput.value = '';
            dueDateInput.value = '';

            // 记录新项ID用于动画
            this.newItemId = newItem.id;

            // 重新加载并触发动画
            await this.loadAssigns();

            Toast.success('新增成功');
        } catch (err) {
            Toast.error('新增失败: ' + err.message);
        }
    },

    /**
     * 渲染督办清单 - 新布局
     */
    renderAssigns: function() {
        const container = document.getElementById('supervisionList');
        if (!container) return;

        // 过滤已提醒的事项，只显示未提醒的
        const visibleAssigns = this.assigns.filter(a => a.status !== 'reminded');

        // 按截止日期排序
        const sortedAssigns = [...visibleAssigns].sort((a, b) => {
            return new Date(a.due_date) - new Date(b.due_date);
        });

        if (sortedAssigns.length === 0) {
            container.innerHTML = '<div style="text-align: center; color: var(--text-light); padding: 30px 0;">暂无待提醒事项</div>';
            return;
        }

        container.innerHTML = sortedAssigns.map(a => {
            const isNew = a.id === this.newItemId;
            const isEditingItem = this.editingId === a.id;

            // 状态显示
            let statusTag = '';
            if (a.schedule_time && a.schedule_status === 'pending') {
                statusTag = '<span class="status-tag status-scheduled">已定时</span>';
            } else {
                statusTag = '<span class="status-tag status-pending">待提醒</span>';
            }

            // 编辑模式
            if (isEditingItem) {
                return `
                    <div class="supervision-item editing" id="supervision-item-${a.id}">
                        <input type="text" class="edit-input" id="edit-name-${a.id}" value="${a.task_name}">
                        <input type="text" class="edit-input" id="edit-dept-${a.id}" value="${a.dept_name || ''}">
                        <input type="date" class="edit-input" id="edit-date-${a.id}" value="${a.due_date}">
                        <div class="edit-actions">
                            <button class="action-btn save" onclick="SupervisionModule.saveEdit(${a.id})" title="保存">
                                <i class="material-icons">done</i>
                            </button>
                            <button class="action-btn cancel" onclick="SupervisionModule.cancelEdit()" title="取消">
                                <i class="material-icons">close</i>
                            </button>
                        </div>
                    </div>
                `;
            }

            // 正常模式
            return `
                <div class="supervision-item${isNew ? ' flash' : ''}" id="supervision-item-${a.id}">
                    <div class="name-text" title="${a.task_name}">${a.task_name}</div>
                    <div class="dept-text">${a.dept_name || '-'}</div>
                    <div class="date-text">${a.due_date}</div>
                    <div class="actions">
                        <button class="action-btn ${a.schedule_time && a.schedule_status === 'pending' ? 'timer-active' : ''}"
                                onclick="SupervisionModule.toggleTimer(${a.id})"
                                title="${a.schedule_time && a.schedule_status === 'pending' ? '取消定时' : '设置定时'}">
                            <i class="material-icons">${a.schedule_time && a.schedule_status === 'pending' ? 'notifications_active' : 'notifications_none'}</i>
                        </button>
                        <button class="action-btn" onclick="SupervisionModule.sendOne(${a.id})" title="发送提醒">
                            <i class="material-icons">send</i>
                        </button>
                        <button class="action-btn" onclick="SupervisionModule.startEdit(${a.id})" title="编辑">
                            <i class="material-icons">edit</i>
                        </button>
                        <button class="action-btn" onclick="SupervisionModule.deleteAssign(${a.id})" title="删除">
                            <i class="material-icons">delete_outline</i>
                        </button>
                    </div>
                </div>
            `;
        }).join('');

        // 清除新项标记
        this.newItemId = null;
    },

    /**
     * 切换标签页
     */
    showTab: function(tabName) {
        document.getElementById('supervision-items').style.display = 'none';
        document.getElementById('supervision-depts').style.display = 'none';
        document.getElementById('supervision-logs').style.display = 'none';
        document.getElementById('tab-btn-items').classList.remove('active');
        document.getElementById('tab-btn-depts').classList.remove('active');
        document.getElementById('tab-btn-logs').classList.remove('active');

        document.getElementById('supervision-' + tabName).style.display = 'block';
        document.getElementById('tab-btn-' + tabName).classList.add('active');
    },

    /**
     * 开始编辑（行内编辑）
     */
    startEdit: function(id) {
        this.editingId = id;
        this.renderAssigns();
        // 聚焦到第一个输入框
        setTimeout(() => {
            const input = document.getElementById('edit-name-' + id);
            if (input) input.focus();
        }, 50);
    },

    /**
     * 保存编辑
     */
    saveEdit: async function(id) {
        const nameInput = document.getElementById('edit-name-' + id);
        const deptInput = document.getElementById('edit-dept-' + id);
        const dateInput = document.getElementById('edit-date-' + id);

        if (!nameInput || !dateInput) return;

        const task_name = nameInput.value.trim();
        const dept_name = deptInput.value.trim();
        const due_date = dateInput.value;

        if (!task_name) {
            Toast.error('事项名称不能为空');
            return;
        }

        try {
            await SupervisionApi.updateAssignment(id, {
                task_name,
                dept_name,
                due_date
            });
            Toast.success('保存成功');
        } catch (err) {
            Toast.error('保存失败: ' + err.message);
        }
        // 无论成功或失败，都清除编辑状态并重新加载
        this.editingId = null;
        await this.loadAssigns();
    },

    /**
     * 取消编辑
     */
    cancelEdit: function() {
        this.editingId = null;
        this.renderAssigns();
    },

    /**
     * 删除督办事项
     */
    deleteAssign: async function(id) {
        if (!confirm('确定要删除此事项吗？')) return;
        try {
            await SupervisionApi.deleteAssignment(id);
            await this.loadAssigns();
            Toast.success('已删除');
        } catch (err) {
            Toast.error('删除失败');
        }
    },

    /**
     * 切换定时状态
     */
    toggleTimer: async function(id) {
        const a = this.assigns.find(x => x.id === id);
        if (!a) return;

        if (a.schedule_time && a.schedule_status === 'pending') {
            // 取消定时
            if (!confirm('确定要取消定时发送吗？')) return;
            try {
                const res = await SupervisionApi.cancelSchedule(id);
                if (res.ok) {
                    Toast.success('已取消定时');
                    await this.loadAssigns();
                }
            } catch (err) {
                Toast.error('取消失败');
            }
        } else {
            // 设置定时
            if (!confirm('确定要设置定时发送吗？\n发送时间：截止日期前一天的中午12:30')) return;
            try {
                const res = await SupervisionApi.setSchedule(id);
                if (res.ok) {
                    Toast.success('已设置定时');
                    await this.loadAssigns();
                }
            } catch (err) {
                Toast.error('设置失败');
            }
        }
    },

    /**
     * 发送单个提醒
     */
    sendOne: async function(id) {
        if (!confirm('确定要向该科室发送微信提醒吗？')) return;
        try {
            const res = await SupervisionApi.sendOne(id);
            if (res.ok) {
                Toast.success('发送完成');
                await this.loadAssigns();
            } else {
                const data = await res.json();
                Toast.error(data.error || '发送失败');
            }
        } catch (err) {
            Toast.error('发送失败');
        }
    },

    // 科室映射
    /**
     * 加载科室映射
     */
    loadDepts: async function() {
        try {
            const res = await SupervisionApi.listDepartments();
            this.depts = res;
            this.renderDepts();
        } catch (err) {
            console.error('加载科室映射失败:', err);
        }
    },

    /**
     * 渲染科室映射
     */
    renderDepts: function() {
        const tbody = document.getElementById('supervisionDeptList');
        if (!tbody) return;

        if (this.depts.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" style="text-align: center; color: var(--text-light);">暂无数据</td></tr>';
            return;
        }

        tbody.innerHTML = this.depts.map(d => `
            <tr>
                <td>${d.dept_name}</td>
                <td>${d.wechat_name}</td>
                <td>
                    <button class="action-btn" onclick="SupervisionModule.editDept(${d.id})" title="编辑">
                        <i class="material-icons">edit</i>
                    </button>
                    <button class="action-btn" onclick="SupervisionModule.deleteDept(${d.id})" title="删除">
                        <i class="material-icons">delete_outline</i>
                    </button>
                </td>
            </tr>
        `).join('');
    },

    /**
     * 打开科室弹窗
     */
    openDeptModal: function() {
        this.editingDeptId = null;
        document.getElementById('supervisionDeptTitle').innerText = '添加科室';
        document.getElementById('supervisionDeptNameInput').value = '';
        document.getElementById('supervisionDeptWechat').value = '';
        this._openModal('supervisionDeptModal');
    },

    /**
     * 打开编辑弹窗
     */
    editDept: function(id) {
        const d = this.depts.find(x => x.id === id);
        if (!d) return;
        this.editingDeptId = id;
        document.getElementById('supervisionDeptTitle').innerText = '编辑科室';
        document.getElementById('supervisionDeptNameInput').value = d.dept_name;
        document.getElementById('supervisionDeptWechat').value = d.wechat_name;
        this._openModal('supervisionDeptModal');
    },

    /**
     * 保存科室
     */
    saveDept: async function() {
        const dept_name = document.getElementById('supervisionDeptNameInput').value.trim();
        const wechat_name = document.getElementById('supervisionDeptWechat').value.trim();

        if (!dept_name || !wechat_name) {
            Toast.error('请填写科室名称和微信名称');
            return;
        }

        try {
            if (this.editingDeptId) {
                await SupervisionApi.updateDepartment(this.editingDeptId, { dept_name, wechat_name });
            } else {
                await SupervisionApi.createDepartment({ dept_name, wechat_name });
            }
            this._closeModal('supervisionDeptModal');
            await this.loadDepts();
            Toast.success(this.editingDeptId ? '保存成功' : '添加成功');
        } catch (err) {
            Toast.error('保存失败');
        }
    },

    /**
     * 删除科室
     */
    deleteDept: async function(id) {
        if (!confirm('确定要删除此科室吗？')) return;
        await SupervisionApi.deleteDepartment(id);
        await this.loadDepts();
        Toast.success('已删除');
    },

    /**
     * 通用弹窗打开方法
     */
    _openModal: function(modalId) {
        const modalElem = document.getElementById(modalId);
        let modalInstance = M.Modal.getInstance(modalElem);
        if (!modalInstance) {
            modalInstance = M.Modal.init(modalElem, { dismissible: true, startingTop: '10%' });
        }
        modalInstance.open();
    },

    /**
     * 通用弹窗关闭方法
     */
    _closeModal: function(modalId) {
        const modalElem = document.getElementById(modalId);
        const modalInstance = M.Modal.getInstance(modalElem);
        if (modalInstance) modalInstance.close();
    },

    // 日志
    /**
     * 加载发送日志
     */
    loadLogs: async function() {
        try {
            const res = await SupervisionApi.listLogs();
            this.logs = res;
            this.renderLogs();
        } catch (err) {
            console.error('加载发送日志失败:', err);
        }
    },

    /**
     * 渲染发送日志
     */
    renderLogs: function() {
        const tbody = document.getElementById('supervisionLogList');
        if (!tbody) return;

        if (this.logs.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" style="text-align: center; color: var(--text-light);">暂无数据</td></tr>';
            return;
        }

        tbody.innerHTML = this.logs.map(l => `
            <tr>
                <td>${l.send_time}</td>
                <td>${l.task_name}</td>
                <td>${l.dept_name}</td>
            </tr>
        `).join('');
    }
};

// 初始化
document.addEventListener('DOMContentLoaded', function() {
    SupervisionModule.loadData();
});

// 挂载到全局
window.SupervisionModule = SupervisionModule;

// 兼容旧代码
window.loadSupervisionData = SupervisionModule.loadData.bind(SupervisionModule);
window.showSupervisionTab = SupervisionModule.showTab.bind(SupervisionModule);
window.openSupervisionModal = function() {};  // 已移除顶部按钮
window.openSupervisionDeptModal = SupervisionModule.openDeptModal.bind(SupervisionModule);
window.editSupervisionDept = SupervisionModule.editDept.bind(SupervisionModule);
window.saveSupervisionDept = SupervisionModule.saveDept.bind(SupervisionModule);
window.deleteSupervisionDept = SupervisionModule.deleteDept.bind(SupervisionModule);
window.setSchedule = SupervisionModule.toggleTimer.bind(SupervisionModule);
window.cancelSchedule = SupervisionModule.toggleTimer.bind(SupervisionModule);
window.sendSupervisionReminder = SupervisionModule.sendOne.bind(SupervisionModule);
window.triggerSupervisionSend = async function() {
    if (!confirm('确定要发送所有待提醒吗？')) return;
    Toast.success('发送已启动');
};