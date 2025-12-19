// static/js/pos.js - FINAL FIX VERSION
let cart = [];

document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 POS System Initialized - FINAL FIX');
    initializeEventListeners();
    updateCartDisplay();
});

function initializeEventListeners() {
    console.log('Initializing event listeners...');
    
    // Add to cart buttons
    document.getElementById('product-list').addEventListener('click', function(e) {
        if (e.target.closest('.add-to-cart-btn')) {
            e.preventDefault();
            e.stopPropagation();
            const card = e.target.closest('.product-card');
            addToCart(card);
        }
    });
    
    // Product card click
    document.getElementById('product-list').addEventListener('click', function(e) {
        const card = e.target.closest('.product-card');
        if (card && !e.target.closest('.add-to-cart-btn') && 
            !e.target.matches('input, button, select, textarea')) {
            const stock = parseInt(card.dataset.productStock);
            if (stock > 0) {
                addToCart(card);
            }
        }
    });
    
    // Bayar input event
    document.getElementById('bayar-input').addEventListener('input', updateKembalian);
    
    // Clear cart
    document.getElementById('clear-cart').addEventListener('click', clearCart);
    
    // 🎯 FIX: Process sale dengan cara SEDERHANA
    document.getElementById('process-sale').addEventListener('click', function() {
        console.log('=== PROCESS SALE CLICKED ===');
        
        const bayarInput = document.getElementById('bayar-input');
        const totalText = document.getElementById('total-amount').textContent;
        const catatan = document.getElementById('catatan-input').value;
        
        // 🎯 AMBIL TANGGAL LANGSUNG DARI ELEMENT
        const tanggalInput = document.getElementById('tanggal-penjualan');
        const tanggalPenjualan = tanggalInput ? tanggalInput.value : new Date().toISOString().split('T')[0];
        
        console.log('📅 Tanggal dari element:', tanggalPenjualan);
        console.log('💰 Total:', totalText);
        console.log('💵 Bayar:', bayarInput.value);
        console.log('🛒 Cart items:', cart.length);
        
        const total = parseRupiah(totalText);
        const bayar = parseFloat(bayarInput.value) || 0;
        
        if (bayar < total) {
            showToast('Jumlah bayar kurang dari total!', 'error');
            return;
        }
        
        if (cart.length === 0) {
            showToast('Keranjang belanja kosong!', 'error');
            return;
        }
        
        if (confirm(`Proses penjualan untuk tanggal ${tanggalPenjualan} dengan total Rp ${formatRupiah(total)}?`)) {
            processSale(cart, total, bayar, catatan, tanggalPenjualan);
        }
    });
    
    // Search functionality
    document.getElementById('search-product').addEventListener('input', function(e) {
        const searchTerm = e.target.value.toLowerCase();
        document.querySelectorAll('.product-card').forEach(card => {
            const productName = card.dataset.productName.toLowerCase();
            const productCode = card.dataset.productCode.toLowerCase();
            const isVisible = productName.includes(searchTerm) || productCode.includes(searchTerm);
            card.closest('.col-md-3').style.display = isVisible ? 'block' : 'none';
        });
    });
    
    console.log('Event listeners initialized');
}

// 🎯 FIX: Process sale function - SEDERHANA DAN LANGSUNG
function processSale(cartData, total, bayar, catatan, tanggalPenjualan) {
    console.log('=== SENDING TO BACKEND ===');
    console.log('📅 Tanggal:', tanggalPenjualan);
    console.log('💰 Total:', total);
    console.log('💵 Bayar:', bayar);
    console.log('📝 Catatan:', catatan);
    console.log('🛒 Cart:', cartData);
    
    const processBtn = document.getElementById('process-sale');
    const originalText = processBtn.innerHTML;
    processBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Memproses...';
    processBtn.disabled = true;
    
    // 🎯 PASTIKAN DATA TERKIRIM DENGAN BENAR
    const requestData = {
        cart: cartData,
        total: total,
        bayar: bayar,
        catatan: catatan,
        tanggal_penjualan: tanggalPenjualan
    };
    
    console.log('📦 Full request data:', requestData);
    
    fetch('/penjualan/process-sale/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify(requestData)
    })
    .then(response => response.json())
    .then(data => {
        console.log('=== BACKEND RESPONSE ===');
        console.log('✅ Success:', data.success);
        console.log('📄 Nomor Transaksi:', data.nomor_transaksi);
        console.log('📅 Tanggal disimpan:', data.tanggal_disimpan);
        
        if (data.success) {
            document.getElementById('success-transaction-number').textContent = data.nomor_transaksi;
            document.getElementById('success-total').textContent = formatRupiah(total);
            document.getElementById('success-bayar').textContent = formatRupiah(bayar);
            document.getElementById('success-kembalian').textContent = formatRupiah(data.kembalian);
            
            const successModal = new bootstrap.Modal(document.getElementById('successModal'));
            successModal.show();
            
            // Reset cart
            cart = [];
            updateCartDisplay();
            document.getElementById('bayar-input').value = '';
            document.getElementById('catatan-input').value = '';
            
        } else {
            showToast('Error: ' + data.error, 'error');
        }
    })
    .catch(error => {
        console.error('❌ Fetch error:', error);
        showToast('Terjadi kesalahan: ' + error, 'error');
    })
    .finally(() => {
        processBtn.innerHTML = originalText;
        processBtn.disabled = cart.length === 0;
    });
}

// ... (FUNGSI LAIN TETAP SAMA - addToCart, updateCartDisplay, dll) ...
function addToCart(card) {
    if (!card) {
        console.error('Card element not found');
        return;
    }
    
    const productId = card.dataset.productId;
    const productName = card.dataset.productName;
    const productPrice = parseProductPrice(card);
    const productStock = parseInt(card.dataset.productStock);
    const productCode = card.dataset.productCode;
    
    console.log('Adding to cart:', { 
        productId, productName, productPrice, productStock, productCode 
    });
    
    const existingItemIndex = cart.findIndex(item => item.product_id === productId);
    
    if (existingItemIndex !== -1) {
        const existingItem = cart[existingItemIndex];
        if (existingItem.quantity < productStock) {
            existingItem.quantity++;
            existingItem.subtotal = existingItem.quantity * productPrice;
            showToast(`${productName} (+1)`, 'success');
        } else {
            showToast(`Stok ${productName} tidak mencukupi! Stok tersisa: ${productStock}`, 'error');
            return;
        }
    } else {
        cart.push({
            product_id: productId,
            product_name: productName,
            product_code: productCode,
            price: productPrice,
            quantity: 1,
            subtotal: productPrice
        });
        showToast(`${productName} ditambahkan`, 'success');
    }
    
    updateCartDisplay();
}

function updateCartDisplay() {
    const cartItems = document.getElementById('cart-items');
    const totalAmount = document.getElementById('total-amount');
    const subtotalAmount = document.getElementById('subtotal-amount');
    const totalItems = document.getElementById('total-items');
    const processBtn = document.getElementById('process-sale');
    const emptyCartMessage = document.getElementById('empty-cart-message');
    
    cartItems.innerHTML = '';
    let total = 0;
    let itemCount = 0;
    
    if (cart.length === 0) {
        if (emptyCartMessage) {
            cartItems.appendChild(emptyCartMessage);
            emptyCartMessage.style.display = 'block';
        }
        processBtn.disabled = true;
    } else {
        if (emptyCartMessage) {
            emptyCartMessage.style.display = 'none';
        }
        
        cart.forEach((item, index) => {
            total += item.subtotal;
            itemCount += item.quantity;
            
            const itemElement = document.createElement('div');
            itemElement.className = 'cart-item d-flex justify-content-between align-items-center mb-2 p-2 border rounded';
            itemElement.innerHTML = `
                <div class="flex-grow-1">
                    <h6 class="mb-1" style="font-size: 0.9rem;">${item.product_name}</h6>
                    <small class="text-muted">${item.product_code} • Rp ${formatRupiah(item.price)}</small>
                    <div class="mt-1">
                        <button type="button" class="btn btn-sm btn-outline-secondary decrease-qty" data-index="${index}">
                            <i class="fas fa-minus"></i>
                        </button>
                        <span class="mx-2 fw-bold">${item.quantity}</span>
                        <button type="button" class="btn btn-sm btn-outline-secondary increase-qty" data-index="${index}">
                            <i class="fas fa-plus"></i>
                        </button>
                    </div>
                </div>
                <div class="text-end">
                    <div class="fw-bold text-success">Rp ${formatRupiah(item.subtotal)}</div>
                    <button type="button" class="btn btn-sm btn-danger remove-item mt-1" data-index="${index}">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            `;
            cartItems.appendChild(itemElement);
        });
        
        processBtn.disabled = false;
    }
    
    subtotalAmount.textContent = formatRupiah(total);
    totalAmount.textContent = formatRupiah(total);
    totalItems.textContent = itemCount;
    
    updateKembalian();
    attachCartItemEvents();
}

function attachCartItemEvents() {
    document.querySelectorAll('.remove-item').forEach(btn => {
        btn.addEventListener('click', function() {
            const index = parseInt(this.dataset.index);
            const productName = cart[index].product_name;
            cart.splice(index, 1);
            updateCartDisplay();
            showToast(`${productName} dihapus dari keranjang`, 'warning');
        });
    });
    
    document.querySelectorAll('.increase-qty').forEach(btn => {
        btn.addEventListener('click', function() {
            const index = parseInt(this.dataset.index);
            const product = cart[index];
            const card = document.querySelector(`[data-product-id="${product.product_id}"]`);
            
            if (card) {
                const stock = parseInt(card.dataset.productStock);
                if (product.quantity < stock) {
                    product.quantity++;
                    product.subtotal = product.quantity * product.price;
                    updateCartDisplay();
                    showToast(`${product.product_name} (+1)`, 'success');
                } else {
                    showToast(`Stok ${product.product_name} tidak mencukupi! Stok tersisa: ${stock}`, 'error');
                }
            }
        });
    });
    
    document.querySelectorAll('.decrease-qty').forEach(btn => {
        btn.addEventListener('click', function() {
            const index = parseInt(this.dataset.index);
            const product = cart[index];
            
            if (product.quantity > 1) {
                product.quantity--;
                product.subtotal = product.quantity * product.price;
                updateCartDisplay();
                showToast(`${product.product_name} (-1)`, 'info');
            } else {
                cart.splice(index, 1);
                updateCartDisplay();
                showToast(`${product.product_name} dihapus dari keranjang`, 'warning');
            }
        });
    });
}

function parseProductPrice(card) {
    const priceAttr = card.dataset.productPrice;
    
    if (!isNaN(priceAttr) && priceAttr !== '') {
        return parseFloat(priceAttr);
    }
    
    if (typeof priceAttr === 'string') {
        const cleaned = priceAttr.replace(/[^\d,.-]/g, '').replace(',', '.');
        const parsed = parseFloat(cleaned);
        return isNaN(parsed) ? 0 : parsed;
    }
    
    return 0;
}

function formatRupiah(angka) {
    if (isNaN(angka)) return '0';
    return angka.toLocaleString('id-ID');
}

function parseRupiah(rupiahString) {
    if (!rupiahString) return 0;
    const cleaned = rupiahString.toString().replace(/[^\d,]/g, '').replace(',', '.');
    return parseFloat(cleaned) || 0;
}

function updateKembalian() {
    const bayarInput = document.getElementById('bayar-input');
    const totalText = document.getElementById('total-amount').textContent;
    const kembalianDisplay = document.getElementById('kembalian-display');
    
    const total = parseRupiah(totalText);
    const bayar = parseFloat(bayarInput.value) || 0;
    const kembalian = bayar - total;
    
    if (kembalian >= 0) {
        kembalianDisplay.value = formatRupiah(kembalian);
        kembalianDisplay.className = 'form-control form-control-lg bg-success text-white';
    } else {
        kembalianDisplay.value = formatRupiah(Math.abs(kembalian));
        kembalianDisplay.className = 'form-control form-control-lg bg-danger text-white';
    }
}

function clearCart() {
    if (cart.length > 0 && confirm('Kosongkan keranjang belanja?')) {
        cart = [];
        updateCartDisplay();
        document.getElementById('bayar-input').value = '';
        document.getElementById('catatan-input').value = '';
        showToast('Keranjang dikosongkan', 'warning');
    }
}

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `alert alert-${type === 'error' ? 'danger' : type} alert-dismissible fade show`;
    toast.style.position = 'fixed';
    toast.style.top = '20px';
    toast.style.right = '20px';
    toast.style.zIndex = '9999';
    toast.style.minWidth = '300px';
    toast.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(toast);
    
    setTimeout(() => {
        if (toast.parentNode) {
            toast.parentNode.removeChild(toast);
        }
    }, 3000);
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}