from django.urls import path
from . import views

app_name = 'inventori'

urlpatterns = [
    path('', views.index, name='index'),
    path('upload/', views.upload_produk, name='upload_produk'),
    path('produk/<int:pk>/', views.produk_detail, name='produk_detail'),
    path('reset/', views.reset_produk, name='reset_produk'),
    path('clear-stok/', views.clear_stok, name='clear_stok'),
    
    # 🔥 URL BARU UNTUK ALERT SYSTEM
    path('alerts/', views.stock_alerts, name='stock_alerts'),
    path('alerts/<int:alert_id>/resolve/', views.resolve_alert, name='resolve_alert'),
    path('sync-predictions/', views.sync_predictions, name='sync_predictions'),
    path('api/prediction-status/', views.prediction_status_api, name='prediction_status_api'),
    path('test-prediction/', views.test_prediction_connection, name='test_prediction_connection'),  # ✅ TAMBAH INI
]