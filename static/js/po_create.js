// static/js/po_create.js - SIMPAN DI FOLDER INI
document.addEventListener('DOMContentLoaded', function() {
    console.log('PO Create JS loaded');
    
    const itemsContainer = document.getElementById('items-container');
    const addItemBtn = document.getElementById('add-item-btn');
    const totalHargaElement = document.getElementById('total-harga');
    
    // Template untuk item row
    const itemTemplate = `
        <div class="item-row card mb-2">
            <div class="card-body">
                <div class="row">
                    <div class="col-md-5">
                        <select class="form-control produk-select" name="produk[]" required>
                            <option value="">Pilih Produk</option>
                            {% for produk in produk_list %}
                                <option value="{{ produk.id }}" data-harga="{{ produk.harga_beli }}">
                                    {{ produk.nama_barang }} - Stok: {{ produk.stok }}
                                </option>
                            {% endfor %}
                        </select>
                    </div>
                    <div class="col-md-2">
                        <input type="number" class="form-control quantity-input" name="quantity[]" min="1" value="1" required>
                    </div>
                    <div class="col-md-3">
                        <input type="number" class="form-control harga-input" name="harga[]" step="0.01" min="0" required placeholder="Harga">
                    </div>
                    <div class="col-md-2">
                        <button type="button" class="btn btn-danger btn-sm remove-item-btn">
                            <i class="fas fa-trash"></i> Hapus
                        </button>
                    </div>
                </div>
                <div class="row mt-2">
                    <div class="col-md-12">
                        <small class="text-muted subtotal-text">Subtotal: Rp 0</small>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Tambah item baru
    function addItem() {
        const newItem = document.createElement('div');
        newItem.innerHTML = itemTemplate;
        itemsContainer.appendChild(newItem.firstElementChild);
        attachItemEvents(itemsContainer.lastElementChild);
        calculateTotal();
    }
    
    // Hapus item
    function removeItem(item) {
        if (document.querySelectorAll('.item-row').length > 1) {
            item.remove();
            calculateTotal();
        } else {
            alert('Minimal harus ada 1 item');
        }
    }
    
    // Hitung total
    function calculateTotal() {
        let total = 0;
        const items = document.querySelectorAll('.item-row');
        
        items.forEach(item => {
            const quantity = parseFloat(item.querySelector('.quantity-input').value) || 0;
            const harga = parseFloat(item.querySelector('.harga-input').value) || 0;
            const subtotal = quantity * harga;
            
            // Update subtotal text
            item.querySelector('.subtotal-text').textContent = 'Subtotal: Rp ' + subtotal.toLocaleString('id-ID');
            total += subtotal;
        });
        
        // Update total harga
        totalHargaElement.textContent = 'Rp ' + total.toLocaleString('id-ID');
    }
    
    // Attach events ke item
    function attachItemEvents(item) {
        // Event untuk input quantity/harga
        item.querySelector('.quantity-input').addEventListener('input', calculateTotal);
        item.querySelector('.harga-input').addEventListener('input', calculateTotal);
        
        // Event untuk remove button
        item.querySelector('.remove-item-btn').addEventListener('click', function() {
            removeItem(item);
        });
        
        // Event untuk select produk (auto harga)
        item.querySelector('.produk-select').addEventListener('change', function() {
            const selectedOption = this.options[this.selectedIndex];
            const hargaBeli = selectedOption.getAttribute('data-harga');
            
            if (hargaBeli && hargaBeli !== 'None') {
                item.querySelector('.harga-input').value = hargaBeli;
                calculateTotal();
            }
        });
    }
    
    // Event listeners
    addItemBtn.addEventListener('click', addItem);
    
    // Tambah item pertama
    addItem();
});