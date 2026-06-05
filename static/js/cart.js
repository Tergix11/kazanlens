/* =====================================================
   KazanLens · cart.js  — страница корзины
   ===================================================== */

document.addEventListener('DOMContentLoaded', () => {
    renderCart();

    // Кнопка «Оформить заказ»
    const checkoutBtn = document.getElementById('checkoutBtn');
    if (checkoutBtn) {
        checkoutBtn.onclick = () => {
            if (!IS_LOGGED_IN) {
                showNotification('Войдите в аккаунт для оформления заказа', 'error');
                setTimeout(() => location.href = LOGIN_URL, 1500);
                return;
            }
            if (cart.length === 0) {
                showNotification('Корзина пуста', 'error');
                return;
            }
            document.getElementById('checkoutModal').style.display = 'flex';
            // Установить минимальную дату = сегодня
            const today = new Date().toISOString().split('T')[0];
            const startInput = document.getElementById('startDate');
            const endInput   = document.getElementById('endDate');
            startInput.min = today;
            startInput.value = today;
            endInput.min   = today;
            endInput.value = today;
        };
    }

    // Закрытие модального окна
    const closeBtn = document.getElementById('closeModal');
    const modal    = document.getElementById('checkoutModal');
    if (closeBtn) closeBtn.onclick = () => modal.style.display = 'none';
    if (modal)    modal.onclick = e => { if (e.target === modal) modal.style.display = 'none'; };

    // Синхронизация минимальной даты окончания с датой начала
    const startDate = document.getElementById('startDate');
    const endDate   = document.getElementById('endDate');
    if (startDate && endDate) {
        startDate.addEventListener('change', () => {
            if (endDate.value < startDate.value) {
                endDate.value = startDate.value;
            }
            endDate.min = startDate.value;
        });
    }

    // Форма оформления заказа
    const orderForm = document.getElementById('orderForm');
    if (orderForm) {
        orderForm.onsubmit = async (e) => {
            e.preventDefault();
            const btn = orderForm.querySelector('button[type=submit]');

            // ИСПРАВЛЕНО: валидация дат на клиенте
            const sd = startDate.value;
            const ed = endDate.value;
            if (!sd || !ed) {
                showNotification('Укажите даты аренды', 'error');
                return;
            }
            if (ed < sd) {
                showNotification('Дата окончания не может быть раньше начала', 'error');
                return;
            }

            btn.disabled = true;
            btn.textContent = 'Отправка...';

            const payload = {
                items:     cart,
                startDate: sd,
                endDate:   ed,
                comment:   document.getElementById('comment').value,
            };

            try {
                const resp = await fetch(ORDER_URL, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload),
                });
                const data = await resp.json();
                if (data.success) {
                    // Очистить корзину
                    cart = [];
                    saveCart();
                    modal.style.display = 'none';
                    showNotification(`✅ Заказ ${data.orderNumber} оформлен!`, 'success');
                    setTimeout(() => location.href = PROFILE_URL, 1800);
                } else {
                    showNotification(data.error || 'Ошибка оформления', 'error');
                    btn.disabled = false;
                    btn.textContent = 'Отправить заявку';
                }
            } catch (err) {
                showNotification('Ошибка соединения с сервером', 'error');
                btn.disabled = false;
                btn.textContent = 'Отправить заявку';
            }
        };
    }
});

// ─── Рендер корзины ──────────────────────────────────
function renderCart() {
    const container = document.getElementById('cartItems');
    if (!container) return;

    if (cart.length === 0) {
        container.innerHTML = `
            <div class="empty-cart">
                <i class="fas fa-shopping-cart" style="font-size:2rem;color:var(--gray);display:block;margin-bottom:10px;"></i>
                Корзина пуста. Перейдите в <a href="/catalog">каталог</a>
            </div>`;
        updateTotals(0, 0);
        return;
    }

    let subtotal = 0, totalDeposit = 0;
    container.innerHTML = cart.map(item => {
        const itemTotal = item.price * item.quantity;
        subtotal     += itemTotal;
        totalDeposit += item.deposit;
        return `
        <div class="cart-item">
            <div class="cart-item-info">
                <h4>${item.emoji} ${item.name}</h4>
                <p style="color:var(--gray);font-size:.85rem;">${item.price.toLocaleString('ru-RU')} ₽/день</p>
                <div class="quantity-controls">
                    <button onclick="updateQuantity(${item.id}, ${item.quantity - 1})">−</button>
                    <span>${item.quantity} дн.</span>
                    <button onclick="updateQuantity(${item.id}, ${item.quantity + 1})">+</button>
                </div>
            </div>
            <div class="cart-item-price">${itemTotal.toLocaleString('ru-RU')} ₽</div>
            <button class="remove-item" onclick="removeFromCart(${item.id})" title="Удалить">🗑️</button>
        </div>`;
    }).join('');
    updateTotals(subtotal, totalDeposit);
}

function updateTotals(subtotal, deposit) {
    const fmt = v => v.toLocaleString('ru-RU') + ' ₽';
    const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    set('subtotal', fmt(subtotal));
    set('deposit',  fmt(deposit));
    set('total',    fmt(subtotal + deposit));
}
