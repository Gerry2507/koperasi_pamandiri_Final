from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse
from .models import Supplier, PurchaseOrder, PurchaseOrderItem
from .forms import SupplierForm, PurchaseOrderForm, PurchaseOrderItemForm

@login_required
def index(request):
    purchase_orders = PurchaseOrder.objects.select_related('supplier').prefetch_related('items').all()
    
    # Filter berdasarkan status
    status_filter = request.GET.get('status')
    if status_filter:
        purchase_orders = purchase_orders.filter(status=status_filter)
    
    context = {
        'purchase_orders': purchase_orders,
        'total_po': purchase_orders.count(),
    }
    return render(request, 'pembelian/index.html', context)

@login_required
def supplier_list(request):
    suppliers = Supplier.objects.all()
    return render(request, 'pembelian/supplier_list.html', {'suppliers': suppliers})

@login_required
def supplier_create(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            supplier = form.save()
            messages.success(request, f'Supplier {supplier.nama} berhasil ditambahkan')
            return redirect('pembelian:supplier_list')
    else:
        form = SupplierForm()
    
    return render(request, 'pembelian/supplier_form.html', {'form': form, 'title': 'Tambah Supplier'})

@login_required
def purchase_order_create(request):
    if request.method == 'POST':
        form = PurchaseOrderForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                purchase_order = form.save(commit=False)
                purchase_order.created_by = request.user
                purchase_order.save()
                
                # Handle items 
                produk_ids = request.POST.getlist('produk[]')
                quantities = request.POST.getlist('quantity[]')
                prices = request.POST.getlist('harga[]')
                
                for i in range(len(produk_ids)):
                    if produk_ids[i] and quantities[i] and prices[i]:
                        from inventori.models import Produk
                        produk = Produk.objects.get(id=produk_ids[i])
                        PurchaseOrderItem.objects.create(
                            po=purchase_order,
                            produk=produk,
                            quantity=int(quantities[i]),
                            harga=float(prices[i])
                        )
                
            messages.success(request, f'Purchase Order {purchase_order.nomor_po} berhasil dibuat')
            return redirect('pembelian:index')
    else:
        form = PurchaseOrderForm()
    
    from inventori.models import Produk
    produk_list = Produk.objects.all()
    
    return render(request, 'pembelian/po_create.html', {
        'form': form,
        'produk_list': produk_list,
    })

@login_required
def purchase_order_detail(request, pk):
    purchase_order = get_object_or_404(PurchaseOrder, pk=pk)
    return render(request, 'pembelian/po_detail.html', {'po': purchase_order})

@login_required
def update_po_status(request, pk):
    purchase_order = get_object_or_404(PurchaseOrder, pk=pk)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(PurchaseOrder.STATUS_CHOICES):
            old_status = purchase_order.status
            purchase_order.status = new_status
            purchase_order.save()
            
            # Jika status berubah menjadi 'diterima', update stok
            if new_status == 'diterima' and old_status != 'diterima':
                for item in purchase_order.items.all():
                    item.produk.stok += item.quantity
                    item.produk.save()
            
            messages.success(request, f'Status PO {purchase_order.nomor_po} berhasil diubah menjadi {new_status}')
        else:
            messages.error(request, 'Status tidak valid')
    
    return redirect('pembelian:purchase_order_detail', pk=pk)

@login_required
def get_produk_info(request, produk_id):
    """API untuk mendapatkan info produk (harga beli dll)"""
    from inventori.models import Produk
    try:
        produk = Produk.objects.get(id=produk_id)
        return JsonResponse({
            'success': True,
            'nama_barang': produk.nama_barang,
            'harga_beli': float(produk.harga_beli),
            'satuan': produk.satuan.nama,
        })
    except Produk.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Produk tidak ditemukan'})

@login_required
def get_harga_beli(request, produk_id):
    """API untuk mendapatkan harga beli produk"""
    from inventori.models import Produk
    try:
        produk = Produk.objects.get(id=produk_id)
        return JsonResponse({
            'success': True,
            'harga_beli': float(produk.harga_beli),
            'nama_barang': produk.nama_barang,
            'satuan': produk.satuan.nama if produk.satuan else '',
        })
    except Produk.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Produk tidak ditemukan'})