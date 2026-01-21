document.addEventListener('DOMContentLoaded', () => {
    const chatContainer = document.getElementById('chat-container');
    const welcomeScreen = document.getElementById('welcome-screen');
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const sidebarToggle = document.getElementById('sidebar-toggle');
    const sidebar = document.getElementById('sidebar');

    // SaaS State
    const urlParams = new URLSearchParams(window.location.search);
    const SITE_ID = urlParams.get('site') || 'yogateria';
    let SITE_CONFIG = null;

    // Load Site Configuration
    async function loadConfig() {
        try {
            const res = await fetch(`/api/config?site=${SITE_ID}`);
            SITE_CONFIG = await res.json();
            applyBranding(SITE_CONFIG);
        } catch (e) {
            console.error('Failed to load SaaS config:', e);
        }
    }

    function applyBranding(config) {
        if (!config) return;

        // Update titles and text
        document.title = `${config.brand_name} AI Chatbot`;

        // Update Sidebar
        const brandNames = document.querySelectorAll('.user-profile span, .sidebar .history-item span');
        brandNames.forEach(el => {
            if (el.textContent.includes('Yogateria')) {
                el.textContent = el.textContent.replace('Yogateria', config.brand_name);
            }
        });

        const avatars = document.querySelectorAll('.avatar');
        avatars.forEach(el => el.textContent = config.logo_text);

        const modelSelector = document.querySelector('.model-selector span');
        if (modelSelector) modelSelector.textContent = `${config.brand_name} AI Assistant`;

        // Update Welcome Screen
        const welcomeH1 = document.querySelector('.welcome-screen h1');
        if (welcomeH1) welcomeH1.textContent = config.welcome_title;

        // Update Quick Actions
        const quickActionsContainer = document.querySelector('.quick-actions');
        if (quickActionsContainer && config.quick_actions) {
            quickActionsContainer.innerHTML = config.quick_actions.map(action => `
                <button class="action-card">
                    <i data-lucide="${action.icon}"></i>
                    <span>${action.text}</span>
                </button>
            `).join('');

            // Re-bind click events
            quickActionsContainer.querySelectorAll('.action-card').forEach(card => {
                card.addEventListener('click', () => {
                    const query = card.querySelector('span').textContent;
                    userInput.value = query;
                    handleSendMessage();
                });
            });

            if (window.lucide) window.lucide.createIcons();
        }

        // Update Placeholder
        if (userInput) userInput.placeholder = config.placeholder;

        // Update Styles (Colors)
        document.documentElement.style.setProperty('--primary-color', config.primary_color);
    }

    // Call config load
    loadConfig();

    // Auto-resize textarea
    userInput.addEventListener('input', () => {
        userInput.style.height = 'auto';
        userInput.style.height = userInput.scrollHeight + 'px';
        sendBtn.disabled = userInput.value.trim() === '';
    });

    // Sidebar toggle
    sidebarToggle.addEventListener('click', () => {
        sidebar.classList.toggle('collapsed');
    });

    // Send message on Enter (but not Shift+Enter)
    userInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSendMessage();
        }
    });

    sendBtn.addEventListener('click', handleSendMessage);

    async function handleSendMessage() {
        const query = userInput.value.trim();
        if (!query) return;

        // Hide welcome screen on first message
        if (welcomeScreen) {
            welcomeScreen.style.display = 'none';
        }

        // Add user message
        appendMessage('user', query);
        userInput.value = '';
        userInput.style.height = 'auto';
        sendBtn.disabled = true;

        // Add loading indicator
        const loadingId = appendLoading();

        try {
            const response = await fetch('/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query, site: SITE_ID })
            });

            const data = await response.json();
            console.log('Response data:', data);
            removeLoading(loadingId);

            appendMessage('bot', data.answer, data.products, data.view_type);
        } catch (error) {
            console.error('Error:', error);
            removeLoading(loadingId);
            appendMessage('bot', `Sorry, I encountered an error: ${error.message || error}. Please try again.`);
        }
    }

    function appendMessage(role, content, products = [], viewType = 'list') {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${role}`;

        let avatarHtml = '';
        if (role === 'bot') {
            const logoText = (SITE_CONFIG && SITE_CONFIG.logo_text) ? SITE_CONFIG.logo_text : 'AI';
            avatarHtml = `<div class="avatar">${logoText}</div>`;
        }

        // Render product view (carousel or detail)
        let productHtml = '';
        if (role === 'bot' && products && products.length > 0) {
            if (viewType === 'detail') {
                productHtml = renderProductDetail(products[0]);
            } else {
                productHtml = renderCarousel(products);
            }
        }

        // Format markdown and replace placeholders
        let contentHtml = formatMarkdown(content);
        if (role === 'bot' && products && products.length > 0) {
            contentHtml = replaceCardPlaceholders(contentHtml, products);
        }

        const feedbackHtml = role === 'bot' ? `
            <div class="message-feedback">
                <button class="feedback-btn upvote" onclick="handleFeedback(this, 'up')">
                    <i data-lucide="thumbs-up"></i>
                </button>
                <button class="feedback-btn downvote" onclick="handleFeedback(this, 'down')">
                    <i data-lucide="thumbs-down"></i>
                </button>
            </div>
        ` : '';

        messageDiv.innerHTML = `
            ${avatarHtml}
            <div class="message-content">
                ${productHtml}
                <div class="text-content">${contentHtml}</div>
                ${feedbackHtml}
            </div>
        `;

        chatContainer.appendChild(messageDiv);
        scrollToBottom();

        // Re-initialize icons if any were added
        if (window.lucide) {
            window.lucide.createIcons();
        }
    }

    function renderCarousel(products) {
        const cards = products.map((p, index) => renderSingleCard(p, index)).join('');
        return `<div class="product-carousel">${cards}</div>`;
    }

    function renderProductDetail(p) {
        const url = p.url || '#';
        // Escape single quotes for the onclick handler
        const escapedUrl = url.replace(/'/g, "\\'");

        // Format description (convert newlines to <br>)
        const desc = p.description ? p.description.replace(/\n/g, '<br>') : '';

        // Create a reliable fallback image for detail view
        const detailFallbackImage = "data:image/svg+xml;base64," + btoa('<svg width="400" height="300" xmlns="http://www.w3.org/2000/svg"><rect width="400" height="300" fill="#f3f4f6"/><text x="200" y="150" text-anchor="middle" font-family="Arial, sans-serif" font-size="16" fill="#6b7280">Product Image</text></svg>');

        const brochureBtn = p.brochure ? `
            <button class="detail-brochure-btn" onclick="window.open('${p.brochure}', '_blank')" style="background: rgba(255, 255, 255, 0.1); margin-top: 8px;">
                Download Brochure
            </button>` : '';

        return `
            <div class="product-detail-card" data-url="${escapedUrl}">
                <div class="detail-image-container">
                    <img src="${p.image || detailFallbackImage}"
                         alt="${p.title}"
                         class="detail-image"
                         onerror="this.src='${detailFallbackImage}'">
                </div>
                <div class="detail-info">
                    <h3 class="detail-title">${p.title}</h3>
                    <div class="detail-price-tag">${p.price || 'Contact for Price'}</div>
                    <div class="detail-desc">${desc}</div>
                    <div class="detail-actions">
                        <a href="${escapedUrl}" target="_blank" class="detail-view-btn">
                            View Full Specifications
                        </a>
                        ${brochureBtn}
                    </div>
                </div>
            </div>
        `;
    }

    function renderSingleCard(p, index) {
        console.log(`Rendering card ${index}:`, p.title, 'Image URL:', p.image);
        const url = p.url || '#';
        const escapedUrl = url.replace(/'/g, "\\'");

        // Create a reliable fallback image using data URL
        const fallbackImage = "data:image/svg+xml;base64," + btoa('<svg width="240" height="160" xmlns="http://www.w3.org/2000/svg"><rect width="240" height="160" fill="#f3f4f6"/><text x="120" y="80" text-anchor="middle" font-family="Arial, sans-serif" font-size="14" fill="#6b7280">Product Image</text></svg>');
        const brand = (SITE_CONFIG && SITE_CONFIG.brand_name) ? SITE_CONFIG.brand_name : 'Our';

        return `
            <a href="${escapedUrl}" target="_blank" class="product-card-link">
                <div class="product-card">
                    <img src="${p.image || fallbackImage}"
                         alt="${p.title}"
                         class="product-image"
                         onerror="this.src='${fallbackImage}'">
                    <div class="product-info">
                        <span class="product-source">${brand} Store</span>
                        <h3 class="product-title">${p.title}</h3>
                        <div class="product-footer">
                            <p class="product-price">${p.price || 'View Details'}</p>
                            <span class="view-btn">View Product</span>
                        </div>
                    </div>
                </div>
            </a>
        `;
    }

    function replaceCardPlaceholders(html, products) {
        return html.replace(/\[\[PRODUCT_CARD_(\d+)\]\]/g, (match, index) => {
            const idx = parseInt(index);
            if (products[idx]) {
                return `<div class="inline-card-wrapper">${renderSingleCard(products[idx], idx)}</div>`;
            }
            return match;
        });
    }

    function appendLoading() {
        const id = 'loading-' + Date.now();
        const loadingDiv = document.createElement('div');
        loadingDiv.id = id;
        loadingDiv.className = 'message bot loading';
        const logoText = (SITE_CONFIG && SITE_CONFIG.logo_text) ? SITE_CONFIG.logo_text : 'AI';
        loadingDiv.innerHTML = `
            <div class="avatar">${logoText}</div>
            <div class="message-content">
                <div class="typing-indicator">
                    <span></span><span></span><span></span>
                </div>
            </div>
        `;
        chatContainer.appendChild(loadingDiv);
        scrollToBottom();
        return id;
    }

    function removeLoading(id) {
        const el = document.getElementById(id);
        if (el) el.remove();
    }

    function scrollToBottom() {
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    function formatMarkdown(text) {
        if (!text) return '';
        // 1. Handle Tables first (block level)
        // Look for blocks that look like tables: | ... |\n| --- |
        const tableRegex = /\|(.+)\|\n\|([\s\-:|]+)\|((?:\n\|.*\|)+)/g;

        let html = text.replace(tableRegex, (match, header, separator, body) => {
            const headers = header.split('|').filter(h => h.trim() !== '').map(h => h.trim());
            const rows = body.trim().split('\n').map(row => {
                return row.split('|').filter(c => c.trim() !== '').map(c => c.trim());
            });

            let tableHtml = '<div class="table-container"><table><thead><tr>';
            headers.forEach(h => {
                tableHtml += `<th>${h}</th>`;
            });
            tableHtml += '</tr></thead><tbody>';

            rows.forEach(row => {
                tableHtml += '<tr>';
                row.forEach((cell, i) => {
                    // Handle empty cells if row is shorter than header
                    tableHtml += `<td>${cell}</td>`;
                });
                tableHtml += '</tr>';
            });

            tableHtml += '</tbody></table></div>';
            return tableHtml;
        });

        // 2. Standard Markdown Formatter
        html = html
            .replace(/^### (.*$)/gim, '<h3>$1</h3>')
            .replace(/^## (.*$)/gim, '<h2>$1</h2>')
            .replace(/^# (.*$)/gim, '<h1>$1</h1>')
            .replace(/\*\*(.*)\*\*/gim, '<strong>$1</strong>')
            .replace(/\*(.*)\*/gim, '<em>$1</em>')
            .replace(/\[([^\]]+)\]\(([^)]+)\)/gim, '<a href="$2" target="_blank">$1</a>') // Link support
            .replace(/^\- (.*$)/gim, '<li>$1</li>')
            .replace(/^\d+\. (.*$)/gim, '<li>$1</li>'); // Handle numbered lists too

        // Group consecutive <li> tags into <ul>
        html = html.replace(/(<li>.*<\/li>(\s*<li>.*<\/li>)*)/gim, '<ul>$1</ul>');

        // Handle line breaks (but not inside <ul>, tables or after headers)
        // We need to be careful not to break the HTML we just generated for tables
        // Temporarily protect HTML tags?
        // Simple approach: only replace newlines that are NOT inside tags. 
        // But simpler: just avoid breaking common block tags.

        // This simple regex replacement for <br> might break the table HTML if we are not careful.
        // Let's rely on the fact that tables are already converted to one long string without \n inside the HTML structure in my implementation above? 
        // Wait, my table implementation returned a string. The outer `replace` puts it back. 
        // But the original `text` had newlines. My table replacement consumed them. 
        // So `html` now has <table>...</table> blocks.
        // The next generic newline replacer `html.replace(/\n/gim, '<br>')` will run.
        // It might insert <br> between </table> and the next text, which is fine.
        // But if I left newlines inside the table HTML string, it would be bad.
        // My table generation code didn't add newlines *between* tags, so it should be safe-ish.

        html = html.replace(/\n/gim, '<br>');

        // Clean up multiple line breaks
        html = html.replace(/(<br>){3,}/g, '<br><br>');

        return html;
    }

    // Feedback Handler
    window.handleFeedback = (btn, type) => {
        const parent = btn.parentElement;
        const alreadyActive = btn.classList.contains('active');

        parent.querySelectorAll('.feedback-btn').forEach(b => b.classList.remove('active'));

        if (!alreadyActive) {
            btn.classList.add('active');

            let toast = parent.querySelector('.feedback-toast');
            if (!toast) {
                toast = document.createElement('span');
                toast.className = 'feedback-toast';
                parent.appendChild(toast);
            }
            toast.textContent = type === 'up' ? 'Glad to help!' : 'Thanks for the feedback.';
            toast.style.opacity = '1';
            setTimeout(() => { toast.style.opacity = '0'; }, 2000);
        }

        console.log(`User feedback: ${type}`);
    };
});
