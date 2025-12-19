from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from .models import Produk, StockAlert

@receiver(post_save, sender=Produk)
def create_stock_alert(sender, instance, created, **kwargs):
    """
    Buat alert otomatis ketika stok berubah status
    """
    if not created:  # Hanya untuk update, bukan create baru
        try:
            # Dapatkan instance lama dari database
            old_instance = Produk.objects.get(pk=instance.pk)
            
            # Cek apakah status alert berubah
            if old_instance.alert_status != instance.alert_status:
                create_alert_for_product(instance)
                
            # Cek jika stok berubah signifikan
            stock_change_percent = abs(instance.stok - old_instance.stok) / old_instance.stok if old_instance.stok > 0 else 1
            if stock_change_percent > 0.3:  # Jika stok berubah > 30%
                create_stock_change_alert(instance, old_instance.stok)
                
        except Produk.DoesNotExist:
            # Jika produk baru dibuat, tidak ada old_instance
            pass

def create_alert_for_product(produk):
    """Buat alert berdasarkan status produk"""
    alert_messages = {
        'CRITICAL': f"🚨 STOK KRITIS! {produk.nama_barang} hanya tersisa {produk.stok} unit. Prediksi membutuhkan {produk.stok_prediksi} unit.",
        'LOW': f"⚠️ Stok {produk.nama_barang} rendah: {produk.stok} unit. Prediksi: {produk.stok_prediksi} unit.",
        'OUT_OF_STOCK': f"⛔ STOK HABIS! {produk.nama_barang} perlu segera di-restock.",
        'SAFE': f"✅ Stok {produk.nama_barang} aman: {produk.stok} unit. Prediksi terpenuhi."
    }
    
    severity_map = {
        'CRITICAL': 'CRITICAL',
        'LOW': 'MEDIUM', 
        'OUT_OF_STOCK': 'HIGH',
        'SAFE': 'LOW'
    }
    
    alert_type_map = {
        'CRITICAL': 'PREDICTION_ALERT',
        'LOW': 'LOW_STOCK',
        'OUT_OF_STOCK': 'OUT_OF_STOCK', 
        'SAFE': 'PREDICTION_ALERT'
    }
    
    message = alert_messages.get(produk.alert_status, f"Status stok {produk.nama_barang} berubah.")
    
    # Hanya buat alert untuk status yang perlu perhatian
    if produk.alert_status in ['CRITICAL', 'LOW', 'OUT_OF_STOCK']:
        # Cek apakah sudah ada alert aktif untuk produk ini
        existing_alert = StockAlert.objects.filter(
            produk=produk,
            is_resolved=False,
            alert_type=alert_type_map[produk.alert_status]
        ).first()
        
        if not existing_alert:
            StockAlert.objects.create(
                produk=produk,
                alert_type=alert_type_map.get(produk.alert_status, 'PREDICTION_ALERT'),
                message=message,
                severity=severity_map.get(produk.alert_status, 'LOW')
            )

def create_stock_change_alert(produk, old_stock):
    """Buat alert ketika stok berubah signifikan"""
    change = produk.stok - old_stock
    action = "ditambahkan" if change > 0 else "dikurangi"
    
    message = f"📦 Stok {produk.nama_barang} {action} {abs(change)} unit. Sekarang: {produk.stok} unit."
    
    StockAlert.objects.create(
        produk=produk,
        alert_type='STOCK_CHANGE',
        message=message,
        severity='LOW'
    )