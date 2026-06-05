/* =====================================================
   KazanLens · admin.js  — панель администратора
   ===================================================== */

document.addEventListener('DOMContentLoaded', () => {
    setupTabs();
    loadStats();

    // Обработчик выбора файла для загрузки фото
    const input = document.getElementById('photoInput');
    if (input) {
        input.addEventListener('change', async () => {
            if (!input.files.length || !_photoProductId) return;
            const file = input.files[0];
            const formData = new FormData();
            formData.append('photo', file);
            showNotification('⏳ Загружаю фото...', 'success');
            try {
                const r = await fetch(API.productPhoto(_photoProductId), {
                    method: 'POST',
                    body: formData,
                });
                const d = await r.json();
                if (d.success) {
                    showNotification(`✅ Фото для «${d.name}» загружено!`, 'success');
                    loadProducts();
                } else {
                    showNotification('❌ ' + (d.error || 'Ошибка загрузки'), 'error');
                }
            } catch {
                showNotification('❌ Ошибка сети', 'error');
            }
        });
    }
});

// ─── Переключение вкладок ────────────────────────────
function setupTabs() {
    const tabs = document.querySelectorAll('.tab-btn');
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            tab.classList.add('active');
            const id = tab.dataset.tab + 'Tab';
            document.getElementById(id).classList.add('active');
            if (tab.dataset.tab === 'stats')    loadStats();
            if (tab.dataset.tab === 'orders')   loadOrders();
            if (tab.dataset.tab === 'products') loadProducts();
            if (tab.dataset.tab === 'messages') loadMessages();
        });
    });
}

// ─── Статистика ──────────────────────────────────────
async function loadStats() {
    try {
        const r = await fetch(API.stats);
        const d = await r.json();
        setText('totalOrders',   d.total);
        setText('totalRevenue',  d.revenue.toLocaleString('ru-RU') + ' ₽');
        setText('activeOrders',  d.active);
        setText('productsCount', d.products);
        // Показываем бейдж непрочитанных сообщений
        const badge = document.getElementById('unreadBadge');
        if (badge && d.unread_messages > 0) {
            badge.textContent = d.unread_messages;
            badge.style.display = 'inline';
        } else if (badge) {
            badge.style.display = 'none';
        }
    } catch { setText('totalOrders', '—'); }
}

// ─── Заказы ──────────────────────────────────────────
async function loadOrders() {
    const tbody = document.getElementById('ordersTable');
    tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:var(--gray);">Загрузка...</td></tr>';
    try {
        const r = await fetch(API.orders);
        const orders = await r.json();
        if (!orders.length) {
            tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:var(--gray);">Заказов пока нет</td></tr>';
            return;
        }
        tbody.innerHTML = orders.map(o => {
            const total = (o.subtotal + o.deposit_sum).toLocaleString('ru-RU');
            const statusLabel = { new: 'Новый', processing: 'В обработке', completed: 'Завершён' }[o.status] || o.status;
            return `
            <tr>
                <td><strong style="color:var(--primary)">${o.order_number}</strong></td>
                <td>${o.user_name}</td>
                <td>${o.user_phone}</td>
                <td style="font-size:.8rem">${o.start_date} → ${o.end_date}</td>
                <td><strong>${total} ₽</strong></td>
                <td><span class="order-status status-${o.status}">${statusLabel}</span></td>
                <td>
                    <select class="status-select" onchange="updateOrderStatus(${o.id}, this.value)">
                        <option value="new"        ${o.status==='new'        ?'selected':''}>Новый</option>
                        <option value="processing" ${o.status==='processing' ?'selected':''}>В обработке</option>
                        <option value="completed"  ${o.status==='completed'  ?'selected':''}>Завершён</option>
                    </select>
                </td>
            </tr>`;
        }).join('');
    } catch (e) {
        tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:var(--danger);">Ошибка загрузки</td></tr>';
    }
}

async function updateOrderStatus(orderId, status) {
    try {
        const r = await fetch(API.orderStatus(orderId), {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status }),
        });
        const d = await r.json();
        if (d.success) {
            showNotification('✅ Статус заказа обновлён', 'success');
            loadOrders();
            loadStats();
        }
    } catch { showNotification('Ошибка обновления статуса', 'error'); }
}

// ─── Товары ──────────────────────────────────────────
async function loadProducts() {
    const tbody = document.getElementById('productsTable');
    tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:var(--gray);">Загрузка...</td></tr>';
    try {
        const r = await fetch(API.products);
        const products = await r.json();
        const catMap = {
            camera: '📷 Камеры', lens: '🔍 Объективы',
            stabilizer: '⚙️ Стабилизаторы', light: '💡 Освещение',
            audio: '🎤 Звук', drone: '🚁 Дроны'
        };
        tbody.innerHTML = products.map(p => {
            const photoCell = p.image_url
                ? `<div style="position:relative;display:inline-block;">
                     <img src="${p.image_url}?t=${Date.now()}" alt="${escHtml(p.name)}"
                          style="width:60px;height:60px;object-fit:cover;border-radius:8px;display:block;">
                     <button onclick="deletePhoto(${p.id})" title="Удалить фото"
                       style="position:absolute;top:-6px;right:-6px;background:#ef4444;color:#fff;border:none;
                              border-radius:50%;width:18px;height:18px;cursor:pointer;font-size:10px;line-height:1;
                              display:flex;align-items:center;justify-content:center;">✕</button>
                   </div>`
                : `<span style="font-size:2rem;cursor:pointer;" title="Загрузить фото"
                         onclick="uploadPhoto(${p.id})">${p.image_emoji || '📷'}</span>`;

            return `
            <tr id="product-row-${p.id}">
                <td>${p.id}</td>
                <td style="text-align:center;">${photoCell}</td>
                <td><strong>${escHtml(p.name)}</strong></td>
                <td>${catMap[p.category] || p.category}</td>
                <td>${p.price.toLocaleString('ru-RU')} ₽</td>
                <td>
                    <span class="status-badge ${p.in_stock ? 'status-active' : 'status-inactive'}">
                        ${p.in_stock ? 'В наличии' : 'Нет в наличии'}
                    </span>
                </td>
                <td style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
                    <button class="action-btn" onclick="uploadPhoto(${p.id})" title="Загрузить фото"
                      style="background:var(--primary);color:#fff;">
                        📷 Фото
                    </button>
                    <button class="action-btn" onclick="toggleStock(${p.id}, ${p.in_stock})">
                        ${p.in_stock ? 'Снять' : 'Вернуть'}
                    </button>
                </td>
            </tr>`;
        }).join('');
    } catch {
        tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:var(--danger);">Ошибка загрузки</td></tr>';
    }
}

// ─── Загрузка фото ───────────────────────────────────
let _photoProductId = null;

function uploadPhoto(productId) {
    _photoProductId = productId;
    const input = document.getElementById('photoInput');
    input.value = '';
    input.click();
}

async function deletePhoto(productId) {
    if (!confirm('Удалить фото этого товара?')) return;
    try {
        const r = await fetch(API.productPhoto(productId), { method: 'DELETE' });
        const d = await r.json();
        if (d.success) {
            showNotification('🗑 Фото удалено', 'success');
            loadProducts();
        } else {
            showNotification('❌ ' + (d.error || 'Ошибка'), 'error');
        }
    } catch {
        showNotification('❌ Ошибка сети', 'error');
    }
}

async function toggleStock(productId, currentStock) {
    try {
        const r = await fetch(API.productStock(productId), {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ inStock: !currentStock }),
        });
        const d = await r.json();
        if (d.success) {
            showNotification(`✅ ${d.name}: ${!currentStock ? 'в наличии' : 'снят с аренды'}`, 'success');
            loadProducts();
        }
    } catch { showNotification('Ошибка изменения наличия', 'error'); }
}

// ─── Сообщения (ИСПРАВЛЕНО: загрузка из БД) ─────────
async function loadMessages() {
    const tbody = document.getElementById('messagesTable');
    tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;color:var(--gray);">Загрузка...</td></tr>';
    // Скрываем бейдж как только открыли вкладку
    const badge = document.getElementById('unreadBadge');
    if (badge) badge.style.display = 'none';
    try {
        const r = await fetch(API.messages);
        const msgs = await r.json();
        if (!msgs.length) {
            tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;color:var(--gray);">Сообщений пока нет</td></tr>';
            return;
        }
        tbody.innerHTML = msgs.map(m => `
            <tr>
                <td><strong>${escHtml(m.name)}</strong></td>
                <td>${escHtml(m.phone)}</td>
                <td>${escHtml(m.message)}</td>
                <td style="font-size:.8rem;color:var(--gray);">${m.created_at}</td>
            </tr>`
        ).join('');
    } catch {
        tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;color:var(--danger);">Ошибка загрузки</td></tr>';
    }
}

// ─── Вспомогательные ─────────────────────────────────
function setText(id, val) {
    const el = document.getElementById(id);
    if (el) el.textContent = val;
}

function escHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

window.updateOrderStatus = updateOrderStatus;
window.toggleStock       = toggleStock;
window.uploadPhoto       = uploadPhoto;
window.deletePhoto       = deletePhoto;
