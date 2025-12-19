# penjualan/admin.py
from django.contrib import admin
from .models import Penjualan, PenjualanItem

class PenjualanItemInline(admin.TabularInline):
    model = PenjualanItem
    extra = 0
    readonly_fields = ['subtotal']
    can_delete = False

@admin.register(Penjualan)
class PenjualanAdmin(admin.ModelAdmin):
    list_display = ['nomor_transaksi', 'tanggal', 'total', 'bayar', 'kembalian', 'created_by']
    list_filter = ['tanggal', 'created_by']
    search_fields = ['nomor_transaksi', 'created_by__username']
    readonly_fields = ['nomor_transaksi', 'kembalian']
    inlines = [PenjualanItemInline]
    date_hierarchy = 'tanggal'

@admin.register(PenjualanItem)
class PenjualanItemAdmin(admin.ModelAdmin):
    list_display = ['penjualan', 'produk', 'quantity', 'harga', 'subtotal']
    list_filter = ['penjualan__tanggal']
    search_fields = ['produk__nama', 'penjualan__nomor_transaksi']