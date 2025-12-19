#pembelian/urls.py
from django.urls import path
from . import views

app_name = 'pembelian'

urlpatterns = [
    path('', views.index, name='index'),
    path('supplier/', views.supplier_list, name='supplier_list'),
    path('supplier/create/', views.supplier_create, name='supplier_create'),
    path('po/create/', views.purchase_order_create, name='purchase_order_create'),
    path('po/<int:pk>/', views.purchase_order_detail, name='purchase_order_detail'),
    path('po/<int:pk>/update-status/', views.update_po_status, name='update_po_status'),
    path('get-produk-info/<int:produk_id>/', views.get_produk_info, name='get_produk_info'),
    path('get-harga-beli/<int:produk_id>/', views.get_harga_beli, name='get_harga_beli'),
]