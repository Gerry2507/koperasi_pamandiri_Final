# penjualan/urls.py
from django.urls import path
from . import views

app_name = 'penjualan'

urlpatterns = [
    path('pos/', views.pos_view, name='pos'),
    path('process-sale/', views.process_sale, name='process_sale'),
    path('transaksi/', views.transaksi_list, name='transaksi_list'),
    path('transaksi/<int:pk>/', views.transaksi_detail, name='transaksi_detail'),
    path('product-info/<int:product_id>/', views.get_product_info, name='get_product_info'),
    path('export-excel/', views.export_excel, name='export_excel'),
]