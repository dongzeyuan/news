/**
 * 弹窗工具
 * 自定义轻量级弹窗，不依赖 Materialize
 */

const Modal = {
    instances: new Map(),

    /**
     * 初始化弹窗
     * @param {HTMLElement} element - 弹窗元素
     * @param {Object} options - 配置项
     * @returns {Object} 弹窗实例
     */
    init: function(element, options = {}) {
        const id = element.id;
        const instance = {
            element: element,
            isOpen: false,
            options: options,
            open: function() {
                element.classList.add('modal-open');
                this.isOpen = true;
                this._showOverlay();
            },
            close: function() {
                element.classList.remove('modal-open');
                this.isOpen = false;
                this._hideOverlay();
            },
            _overlay: null,
            _showOverlay: function() {
                if (this._overlay) return;
                this._overlay = document.createElement('div');
                this._overlay.className = 'modal-overlay';
                this._overlay.style.cssText = `
                    position: fixed;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    background: rgba(0,0,0,0.4);
                    z-index: 9998;
                    opacity: 0;
                    transition: opacity 0.3s ease;
                `;
                document.body.appendChild(this._overlay);
                requestAnimationFrame(() => {
                    this._overlay.style.opacity = '1';
                });
                // 点击遮罩关闭
                this._overlay.addEventListener('click', () => this.close());
            },
            _hideOverlay: function() {
                if (this._overlay) {
                    this._overlay.style.opacity = '0';
                    setTimeout(() => {
                        this._overlay.remove();
                        this._overlay = null;
                    }, 300);
                }
            }
        };

        this.instances.set(id, instance);
        return instance;
    },

    /**
     * 获取弹窗实例
     * @param {HTMLElement|string} element - 弹窗元素或ID
     * @returns {Object|null} 弹窗实例
     */
    getInstance: function(element) {
        const id = typeof element === 'string' ? element : element.id;
        return this.instances.get(id) || null;
    }
};

// 导出
window.Modal = Modal;

// 兼容性：创建 M 对象模拟 Materialize
window.M = {
    Modal: Modal
};