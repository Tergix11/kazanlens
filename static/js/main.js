/* =====================================================
   KazanLens · main.js  — корзина и общий UI
   ===================================================== */

// ─── Корзина (localStorage) ──────────────────────────
let cart = JSON.parse(localStorage.getItem('kl_cart')) || [];

function saveCart() {
    localStorage.setItem('kl_cart', JSON.stringify(cart));
    updateCartCount();
}

function updateCartCount() {
    const count = cart.reduce((s, i) => s + i.quantity, 0);
    document.querySelectorAll('#cartCount').forEach(el => {
        el.textContent = count;
    });
}

function addToCart(id, name, price, deposit, emoji) {
    const existing = cart.find(i => i.id === id);
    if (existing) {
        existing.quantity++;
    } else {
        cart.push({ id, name, price: +price, deposit: +deposit, emoji, quantity: 1 });
    }
    saveCart();
    showNotification(`${emoji} ${name} добавлен в корзину`, 'success');
}

function removeFromCart(id) {
    cart = cart.filter(i => i.id !== id);
    saveCart();
    if (typeof renderCart === 'function') renderCart();
}

function updateQuantity(id, qty) {
    const item = cart.find(i => i.id === id);
    if (item) {
        item.quantity = Math.max(1, qty);
        saveCart();
        if (typeof renderCart === 'function') renderCart();
    }
}

// ─── Уведомление ─────────────────────────────────────
function showNotification(msg, type = 'success') {
    const el = document.getElementById('jsNotification');
    if (!el) return;
    el.textContent = msg;
    el.style.background = type === 'success' ? '#10b981' : '#ef4444';
    el.style.display = 'block';
    clearTimeout(el._timer);
    el._timer = setTimeout(() => { el.style.display = 'none'; }, 3000);
}

// ─── Мобильное меню ──────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    updateCartCount();

    const toggle = document.getElementById('menuToggle');
    const nav    = document.getElementById('navMenu');
    if (toggle && nav) {
        toggle.onclick = () => nav.classList.toggle('active');
    }
});

// ─── Глобальный экспорт ──────────────────────────────
window.addToCart      = addToCart;
window.removeFromCart = removeFromCart;
window.updateQuantity = updateQuantity;
window.showNotification = showNotification;
