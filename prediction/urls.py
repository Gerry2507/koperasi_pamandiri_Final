# prediction/urls.py
from django.urls import path
from . import views

app_name = 'prediction'

# prediction/urls.py - UPDATE

urlpatterns = [
    # Dashboard utama
    path('', views.prediction_dashboard, name='dashboard'),
    
    # API endpoints profit
    path('api/data/', views.prediction_data_api, name='api_data'),
    path('generate/', views.generate_prediction, name='generate'),
    
    # API endpoints 2024 predictions
    path('generate-2024/', views.generate_2024_prediction, name='generate_2024'),
    path('api/2024-data/', views.monthly_2024_data_api, name='api_2024_data'),
    
    # API endpoints stock prediction
    path('generate-stock/', views.generate_stock_prediction, name='generate_stock'),
    path('api/stock-data/', views.stock_data_api, name='api_stock_data'),
    
    # Settings
    path('settings/', views.prediction_settings, name='settings'),
]