# prediction/models.py
from django.db import models
from django.utils import timezone

class ProfitPrediction(models.Model):
    tanggal = models.DateField()
    predicted_profit_juta = models.FloatField()
    predicted_profit_rupiah = models.BigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'profit_predictions'
        ordering = ['-tanggal']

class MonthlyStockPrediction(models.Model):
    nama_barang = models.CharField(max_length=200)
    bulan_prediksi = models.DateField()
    predicted_stock = models.IntegerField()
    confidence_low = models.IntegerField()
    confidence_high = models.IntegerField()
    is_training_data = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['nama_barang', 'bulan_prediksi']

class ModelConfig(models.Model):
    lookback_days = models.IntegerField(default=30)
    forecast_horizon = models.IntegerField(default=30)
    model_path = models.CharField(max_length=255, default='prediction/models/best_nbeats_model_final.pth')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'model_configs'