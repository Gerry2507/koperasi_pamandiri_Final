from django.db import models
from django.contrib.auth.models import User
from inventori.models import Produk

class Supplier(models.Model):
    kode = models.CharField(max_length=50, unique=True)
    nama = models.CharField(max_length=200)
    alamat = models.TextField()
    telepon = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Supplier"
        ordering = ['nama']
    
    def __str__(self):
        return f"{self.nama} ({self.kode})"
    
    def save(self, *args, **kwargs):
        if not self.kode:
            last_supplier = Supplier.objects.order_by('-id').first()
            if last_supplier:
                new_id = last_supplier.id + 1
            else:
                new_id = 1
            self.kode = f"SUP{new_id:04d}"
        super().save(*args, **kwargs)

class PurchaseOrder(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('diproses', 'Diproses'),
        ('diterima', 'Diterima'),
        ('dibatalkan', 'Dibatalkan'),
    ]
    
    nomor_po = models.CharField(max_length=100, unique=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name='purchase_orders')
    tanggal = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    catatan = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Purchase Order"
        ordering = ['-tanggal', '-created_at']
    
    def __str__(self):
        return f"PO-{self.nomor_po} - {self.supplier.nama}"
    
    def save(self, *args, **kwargs):
        if not self.nomor_po:
            # Generate nomor PO otomatis: PO/2024/0001
            from django.utils import timezone
            year = timezone.now().strftime("%Y")
            last_po = PurchaseOrder.objects.filter(nomor_po__startswith=f"PO/{year}/").order_by('-id').first()
            if last_po:
                try:
                    last_number = int(last_po.nomor_po.split('/')[-1])
                    new_number = last_number + 1
                except:
                    new_number = 1
            else:
                new_number = 1
            self.nomor_po = f"PO/{year}/{new_number:04d}"
        super().save(*args, **kwargs)
    
    def total_harga(self):
        return sum(item.subtotal() for item in self.items.all())
    
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

class PurchaseOrderItem(models.Model):
    po = models.ForeignKey(PurchaseOrder, related_name='items', on_delete=models.CASCADE)
    produk = models.ForeignKey(Produk, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    harga = models.DecimalField(max_digits=15, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Purchase Order Items"
    
    def __str__(self):
        return f"{self.produk.nama_barang} - {self.quantity} {self.produk.satuan.nama}"
    
    def subtotal(self):
        return self.quantity * self.harga
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Auto update stok ketika PO diterima
        if self.po.status == 'diterima':
            self.produk.stok += self.quantity
            self.produk.save()