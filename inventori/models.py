from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta

class Kategori(models.Model):
    nama = models.CharField(max_length=100, unique=True)
    deskripsi = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Kategori"
    
    def __str__(self):
        return self.nama

class Satuan(models.Model):
    nama = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Satuan"
    
    def __str__(self):
        return self.nama

class Produk(models.Model):
    kode = models.CharField(max_length=50, unique=True, blank=True)
    nama_barang = models.CharField(max_length=255)
    satuan = models.ForeignKey(Satuan, on_delete=models.CASCADE)
    golongan = models.ForeignKey(Kategori, on_delete=models.CASCADE)
    harga_beli = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    harga_jual = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    stok = models.IntegerField(default=0)
    stok_minimum = models.IntegerField(default=5)
    
    # 🔥 FIELD BARU UNTUK INTEGRASI PREDIKSI
    stok_prediksi = models.IntegerField(default=0, verbose_name="Stok Prediksi")
    prediction_confidence = models.FloatField(default=0.0, verbose_name="Confidence Prediksi")
    last_prediction_update = models.DateTimeField(null=True, blank=True)
    alert_status = models.CharField(
        max_length=20, 
        choices=[
            ('SAFE', 'Aman'),
            ('LOW', 'Rendah'), 
            ('CRITICAL', 'Kritis'),
            ('OUT_OF_STOCK', 'Habis')
        ],
        default='SAFE'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Produk"
        ordering = ['nama_barang']
    
    def __str__(self):
        return f"{self.nama_barang} ({self.kode})"
    
    def save(self, *args, **kwargs):
        if not self.kode:
            # Generate kode otomatis jika tidak ada
            last_product = Produk.objects.order_by('-id').first()
            if last_product:
                last_id = last_product.id
            else:
                last_id = 0
            self.kode = f"PRD{last_id + 1:04d}"
        
        # 🔥 AUTO-UPDATE ALERT STATUS BERDASARKAN PREDIKSI
        self.update_alert_status()
        super().save(*args, **kwargs)
    
    def update_alert_status(self):
        """Update alert status berdasarkan perbandingan stok aktual vs prediksi"""
        if self.stok == 0:
            self.alert_status = 'OUT_OF_STOCK'
        elif self.stok_prediksi > 0:
            # Hitung rasio stok aktual vs prediksi
            stock_ratio = self.stok / self.stok_prediksi if self.stok_prediksi > 0 else 1
            
            if stock_ratio <= 0.2:  # Stok < 20% dari prediksi
                self.alert_status = 'CRITICAL'
            elif stock_ratio <= 0.5:  # Stok < 50% dari prediksi
                self.alert_status = 'LOW'
            else:
                self.alert_status = 'SAFE'
        else:
            # Fallback ke stok minimum jika tidak ada prediksi
            if self.stok <= self.stok_minimum:
                self.alert_status = 'LOW'
            else:
                self.alert_status = 'SAFE'
    
    @property
    def margin(self):
        """Hitung margin keuntungan"""
        if self.harga_beli > 0:
            return ((self.harga_jual - self.harga_beli) / self.harga_beli) * 100
        return 0
    
    @property
    def status_stok(self):
        """Status stok: Aman, Rendah, Habis"""
        if self.stok == 0:
            return "habis"
        elif self.stok <= self.stok_minimum:
            return "rendah"
        else:
            return "aman"
    
    # 🔥 PROPERTIES BARU UNTUK ALERT SYSTEM
    @property
    def prediction_status(self):
        """Status prediksi stok"""
        if self.stok_prediksi == 0:
            return "Tidak ada prediksi"
        
        difference = self.stok_prediksi - self.stok
        if difference > 0:
            return f"Perlu restock {abs(difference)} unit"
        else:
            return "Stok mencukupi"
    
    @property
    def alert_color(self):
        """Warna untuk alert badge"""
        colors = {
            'SAFE': 'success',
            'LOW': 'warning', 
            'CRITICAL': 'danger',
            'OUT_OF_STOCK': 'dark'
        }
        return colors.get(self.alert_status, 'secondary')
    
    @property
    def alert_icon(self):
        """Icon untuk alert badge"""
        icons = {
            'SAFE': '✓',
            'LOW': '⚠️', 
            'CRITICAL': '🚨',
            'OUT_OF_STOCK': '⛔'
        }
        return icons.get(self.alert_status, 'ℹ️')
    
    @property
    def needs_restock(self):
        """Cek apakah perlu restock berdasarkan prediksi"""
        if self.stok_prediksi > 0:
            return self.stok < self.stok_prediksi
        return False
    
    @property
    def restock_amount(self):
        """Jumlah yang perlu di-restock"""
        if self.stok_prediksi > 0 and self.stok < self.stok_prediksi:
            return self.stok_prediksi - self.stok
        return 0

# 🔥 MODEL BARU UNTUK STOCK ALERT HISTORY
class StockAlert(models.Model):
    produk = models.ForeignKey(Produk, on_delete=models.CASCADE)
    alert_type = models.CharField(
        max_length=20,
        choices=[
            ('LOW_STOCK', 'Stok Rendah'),
            ('CRITICAL_STOCK', 'Stok Kritis'), 
            ('OUT_OF_STOCK', 'Stok Habis'),
            ('PREDICTION_ALERT', 'Alert Prediksi')
        ]
    )
    message = models.TextField()
    severity = models.CharField(
        max_length=10,
        choices=[
            ('LOW', 'Rendah'),
            ('MEDIUM', 'Sedang'),
            ('HIGH', 'Tinggi'),
            ('CRITICAL', 'Kritis')
        ]
    )
    is_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = "Stock Alerts"
    
    def __str__(self):
        return f"{self.produk.nama_barang} - {self.alert_type} - {self.created_at.strftime('%d/%m/%Y')}"
    
    def resolve(self):
        """Mark alert as resolved"""
        self.is_resolved = True
        self.resolved_at = timezone.now()
        self.save()