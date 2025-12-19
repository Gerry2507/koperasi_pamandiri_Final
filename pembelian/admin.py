from django.contrib import admin
from .models import Supplier, PurchaseOrder, PurchaseOrderItem

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['kode', 'nama', 'telepon', 'email', 'created_at']
    search_fields = ['kode', 'nama']

@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ['nomor_po', 'supplier', 'tanggal', 'status', 'total_harga', 'created_at']
    list_filter = ['status', 'tanggal']
    search_fields = ['nomor_po', 'supplier__nama']

@admin.register(PurchaseOrderItem)
class PurchaseOrderItemAdmin(admin.ModelAdmin):
    list_display = ['po', 'produk', 'quantity', 'harga', 'subtotal']
    list_filter = ['po__supplier']