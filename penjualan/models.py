# penjualan/models.py
from django.db import models
from django.contrib.auth.models import User
from inventori.models import Produk
from django.utils import timezone

class Penjualan(models.Model):
    STATUS_CHOICES = [
        ('selesai', 'Selesai'),
        ('batal', 'Dibatalkan'),
    ]
    
    nomor_transaksi = models.CharField(max_length=50, unique=True, blank=True)
    tanggal = models.DateTimeField(default=timezone.now)
    tanggal_penjualan = models.DateField(default=timezone.now)  # Tanggal yang dipilih user
    total = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    bayar = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    kembalian = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='selesai')
    created_by = models.ForeignKey(User, on_delete=models.PROTECT)
    catatan = models.TextField(blank=True, null=True)
    
    class Meta:
        verbose_name_plural = "Penjualan"
        ordering = ['-tanggal_penjualan', '-tanggal']
    
    def __str__(self):
        return f"{self.nomor_transaksi} - Rp {self.total}"
    
    def save(self, *args, **kwargs):
        if not self.nomor_transaksi:
            date_str = self.tanggal_penjualan.strftime('%Y%m%d')
            last_trans = Penjualan.objects.filter(
                nomor_transaksi__startswith=f"TRX/{date_str}/"
            ).count()
            self.nomor_transaksi = f"TRX/{date_str}/{last_trans + 1:04d}"
        
        if self.bayar and self.total:
            self.kembalian = self.bayar - self.total
        
        super().save(*args, **kwargs)

class PenjualanItem(models.Model):
    penjualan = models.ForeignKey(Penjualan, on_delete=models.CASCADE, related_name='items')
    produk = models.ForeignKey(Produk, on_delete=models.PROTECT)
    quantity = models.IntegerField(default=1)
    harga = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    
    class Meta:
        verbose_name_plural = "Penjualan Items"
    
    def __str__(self):
        return f"{self.produk.nama_barang} - {self.quantity} x {self.harga}"
    
    def save(self, *args, **kwargs):
        self.subtotal = self.quantity * self.harga
        super().save(*args, **kwargs)
        
        if self.penjualan.status == 'selesai':
            self.produk.stok -= self.quantity
            self.produk.save()