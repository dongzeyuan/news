/**
 * DOM 操作工具
 * 封装常用 DOM 操作，包括元素选择、事件处理、样式操作等
 */

const Dom = {
    /**
     * 根据选择器获取元素
     * @param {string} selector - CSS 选择器
     * @param {Element} parent - 父元素（可选，默认 document）
     * @returns {Element|null}
     */
    query: function(selector, parent = document) {
        return parent.querySelector(selector);
    },

    /**
     * 根据选择器获取所有匹配元素
     * @param {string} selector - CSS 选择器
     * @param {Element} parent - 父元素（可选，默认 document）
     * @returns {NodeList}
     */
    queryAll: function(selector, parent = document) {
        return parent.querySelectorAll(selector);
    },

    /**
     * 获取元素
     * @param {string} id - 元素 ID
     * @returns {Element|null}
     */
    get: function(id) {
        return document.getElementById(id);
    },

    /**
     * 创建元素
     * @param {string} tag - 标签名
     * @param {Object} attrs - 属性对象
     * @param {string|Element} content - 内容（文本或元素）
     * @returns {Element}
     */
    create: function(tag, attrs = {}, content = '') {
        const el = document.createElement(tag);
        
        // 设置属性
        for (const [key, value] of Object.entries(attrs)) {
            if (key === 'className') {
                el.className = value;
            } else if (key === 'style' && typeof value === 'object') {
                Object.assign(el.style, value);
            } else if (key.startsWith('on') && typeof value === 'function') {
                const event = key.substring(2).toLowerCase();
                el.addEventListener(event, value);
            } else {
                el.setAttribute(key, value);
            }
        }
        
        // 设置内容
        if (content) {
            if (typeof content === 'string') {
                el.textContent = content;
            } else if (content instanceof Element) {
                el.appendChild(content);
            }
        }
        
        return el;
    },

    /**
     * 添加事件监听
     * @param {Element} el - 元素
     * @param {string} event - 事件类型
     * @param {Function} handler - 处理函数
     * @param {Object} options - 选项
     */
    on: function(el, event, handler, options = {}) {
        if (el) {
            el.addEventListener(event, handler, options);
        }
    },

    /**
     * 移除事件监听
     * @param {Element} el - 元素
     * @param {string} event - 事件类型
     * @param {Function} handler - 处理函数
     * @param {Object} options - 选项
     */
    off: function(el, event, handler, options = {}) {
        if (el) {
            el.removeEventListener(event, handler, options);
        }
    },

    /**
     * 显示元素
     * @param {Element|string} el - 元素或选择器
     * @param {string} display - display 属性值（默认 block）
     */
    show: function(el, display = 'block') {
        const element = typeof el === 'string' ? this.query(el) : el;
        if (element) {
            element.style.display = display;
        }
    },

    /**
     * 隐藏元素
     * @param {Element|string} el - 元素或选择器
     */
    hide: function(el) {
        const element = typeof el === 'string' ? this.query(el) : el;
        if (element) {
            element.style.display = 'none';
        }
    },

    /**
     * 切换元素显示/隐藏
     * @param {Element|string} el - 元素或选择器
     * @param {boolean} force - 强制显示或隐藏
     */
    toggle: function(el, force) {
        const element = typeof el === 'string' ? this.query(el) : el;
        if (element) {
            if (force !== undefined) {
                element.style.display = force ? 'block' : 'none';
            } else {
                element.style.display = element.style.display === 'none' ? 'block' : 'none';
            }
        }
    },

    /**
     * 添加 class
     * @param {Element|string} el - 元素或选择器
     * @param {string} className - 类名
     */
    addClass: function(el, className) {
        const element = typeof el === 'string' ? this.query(el) : el;
        if (element) {
            element.classList.add(className);
        }
    },

    /**
     * 移除 class
     * @param {Element|string} el - 元素或选择器
     * @param {string} className - 类名
     */
    removeClass: function(el, className) {
        const element = typeof el === 'string' ? this.query(el) : el;
        if (element) {
            element.classList.remove(className);
        }
    },

    /**
     * 切换 class
     * @param {Element|string} el - 元素或选择器
     * @param {string} className - 类名
     */
    toggleClass: function(el, className) {
        const element = typeof el === 'string' ? this.query(el) : el;
        if (element) {
            element.classList.toggle(className);
        }
    },

    /**
     * 设置/获取 data 属性
     * @param {Element|string} el - 元素或选择器
     * @param {string} name - 属性名
     * @param {any} value - 值（不提供则为获取）
     * @returns {any}
     */
    data: function(el, name, value) {
        const element = typeof el === 'string' ? this.query(el) : el;
        if (!element) return;
        
        const key = `data-${name}`;
        if (value === undefined) {
            return element.getAttribute(key);
        } else {
            element.setAttribute(key, value);
        }
    },

    /**
     * 清空元素内容
     * @param {Element|string} el - 元素或选择器
     */
    empty: function(el) {
        const element = typeof el === 'string' ? this.query(el) : el;
        if (element) {
            element.innerHTML = '';
        }
    },

    /**
     * 设置 HTML 内容
     * @param {Element|string} el - 元素或选择器
     * @param {string} html - HTML 字符串
     */
    html: function(el, html) {
        const element = typeof el === 'string' ? this.query(el) : el;
        if (element) {
            element.innerHTML = html;
        }
    },

    /**
     * 获取/设置文本内容
     * @param {Element|string} el - 元素或选择器
     * @param {string} text - 文本（不提供则为获取）
     * @returns {string}
     */
    text: function(el, text) {
        const element = typeof el === 'string' ? this.query(el) : el;
        if (!element) return '';
        
        if (text === undefined) {
            return element.textContent;
        } else {
            element.textContent = text;
        }
    },

    /**
     * 查找父元素
     * @param {Element} el - 子元素
     * @param {string} selector - 父元素选择器
     * @returns {Element|null}
     */
    closest: function(el, selector) {
        return el.closest(selector);
    },

    /**
     * 移除元素
     * @param {Element|string} el - 元素或选择器
     */
    remove: function(el) {
        const element = typeof el === 'string' ? this.query(el) : el;
        if (element && element.parentNode) {
            element.parentNode.removeChild(element);
        }
    },

    /**
     * 插入 HTML
     * @param {Element|string} el - 元素或选择器
     * @param {string} position - 位置（beforebegin, afterbegin, beforeend, afterend）
     * @param {string} html - HTML 字符串
     */
    insert: function(el, position, html) {
        const element = typeof el === 'string' ? this.query(el) : el;
        if (element) {
            element.insertAdjacentHTML(position, html);
        }
    },

    /**
     * 防抖处理
     * @param {Function} fn - 处理函数
     * @param {number} delay - 延迟毫秒
     * @returns {Function}
     */
    debounce: function(fn, delay = 300) {
        let timer = null;
        return function(...args) {
            if (timer) clearTimeout(timer);
            timer = setTimeout(() => fn.apply(this, args), delay);
        };
    },

    /**
     * 节流处理
     * @param {Function} fn - 处理函数
     * @param {number} threshold - 阈值毫秒
     * @returns {Function}
     */
    throttle: function(fn, threshold = 300) {
        let lastTime = 0;
        return function(...args) {
            const now = Date.now();
            if (now - lastTime >= threshold) {
                lastTime = now;
                fn.apply(this, args);
            }
        };
    }
};

// 导出供全局使用
window.Dom = Dom;