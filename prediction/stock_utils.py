import pandas as pd
import numpy as np
from django.utils import timezone
from datetime import datetime, timedelta

def sync_predictions_with_inventory():
    """
    Sync prediksi stok dari modul prediction ke inventori
    """
    print("🔄 Syncing predictions with inventory...")
    
    try:
        # Import di dalam function untuk hindari circular dependency
        from inventori.models import Produk, StockAlert
        from prediction.models import MonthlyStockPrediction
        
        # Ambil prediksi terbaru dari MonthlyStockPrediction
        latest_predictions = MonthlyStockPrediction.objects.filter(
            is_training_data=False
        ).order_by('-bulan_prediksi', 'nama_barang')
        
        sync_count = 0
        alert_count = 0
        
        print(f"📊 Found {latest_predictions.count()} predictions to sync")
        
        for pred in latest_predictions:
            try:
                # Cari produk berdasarkan nama 
                produk = find_product_by_name(pred.nama_barang)
                
                if produk:
                    # Update stok prediksi
                    old_prediction = produk.stok_prediksi
                    produk.stok_prediksi = int(pred.predicted_stock)
                    
                    # Hitung confidence (simplified)
                    if pred.predicted_stock > 0:
                        confidence_range = pred.confidence_high - pred.confidence_low
                        produk.prediction_confidence = max(0.1, min(0.9, 1 - (confidence_range / pred.predicted_stock)))
                    else:
                        produk.prediction_confidence = 0.5
                    
                    produk.last_prediction_update = timezone.now()
                    produk.save()
                    
                    sync_count += 1
                    print(f"✅ Synced {produk.nama_barang}: {old_prediction} -> {produk.stok_prediksi}")
                    
                    # Buat alert jika prediksi berubah signifikan
                    if (old_prediction > 0 and 
                        abs(produk.stok_prediksi - old_prediction) / old_prediction > 0.3):
                        create_prediction_update_alert(produk, old_prediction)
                        alert_count += 1
                    
                    # Buat alert jika stok rendah berdasarkan prediksi
                    if should_create_stock_alert(produk):
                        create_stock_alert_based_on_prediction(produk)
                        alert_count += 1
                        
                else:
                    print(f"⚠️ Product not found: {pred.nama_barang}")
                    
            except Exception as e:
                print(f"❌ Error syncing {pred.nama_barang}: {e}")
                continue
        
        print(f"✅ Sync completed: {sync_count} products updated, {alert_count} alerts created")
        return sync_count, alert_count
        
    except Exception as e:
        print(f"❌ Error in sync_predictions_with_inventory: {e}")
        return 0, 0

def find_product_by_name(product_name):
    """Cari produk berdasarkan nama dengan fuzzy matching"""
    from inventori.models import Produk
    
    # Coba exact match dulu
    produk = Produk.objects.filter(nama_barang__iexact=product_name).first()
    if produk:
        return produk
    
    # Coba partial match
    produk = Produk.objects.filter(nama_barang__icontains=product_name).first()
    if produk:
        return produk
    
    # Coba dengan kata kunci
    search_terms = product_name.split()
    for term in search_terms:
        if len(term) > 3:  # Hanya term yang cukup panjang
            produk = Produk.objects.filter(nama_barang__icontains=term).first()
            if produk:
                return produk
    
    return None

def create_prediction_update_alert(produk, old_prediction):
    """Buat alert ketika prediksi diperbarui secara signifikan"""
    from inventori.models import StockAlert
    
    change_percent = ((produk.stok_prediksi - old_prediction) / old_prediction) * 100
    direction = "naik" if change_percent > 0 else "turun"
    
    message = f"📊 Prediksi stok {produk.nama_barang} {direction} {abs(change_percent):.1f}% dari {old_prediction} menjadi {produk.stok_prediksi} unit."
    
    StockAlert.objects.create(
        produk=produk,
        alert_type='PREDICTION_ALERT',
        message=message,
        severity='MEDIUM'
    )

def should_create_stock_alert(produk):
    """Tentukan apakah perlu membuat alert stok berdasarkan prediksi"""
    if produk.stok_prediksi == 0:
        return False
    
    stock_ratio = produk.stok / produk.stok_prediksi
    return stock_ratio <= 0.5  # Alert jika stok < 50% dari prediksi

def create_stock_alert_based_on_prediction(produk):
    """Buat alert berdasarkan perbandingan stok aktual vs prediksi"""
    from inventori.models import StockAlert
    
    stock_ratio = produk.stok / produk.stok_prediksi
    
    if stock_ratio <= 0.2:
        severity = 'CRITICAL'
        message = f"🚨 KRITIS! Stok {produk.nama_barang} hanya {produk.stok} unit, butuh {produk.stok_prediksi} unit berdasarkan prediksi."
    elif stock_ratio <= 0.5:
        severity = 'HIGH'
        message = f"⚠️ PERINGATAN! Stok {produk.nama_barang} ({produk.stok} unit) di bawah 50% dari prediksi ({produk.stok_prediksi} unit)."
    else:
        return  # Tidak buat alert untuk rasio aman
    
    # Cek apakah sudah ada alert aktif untuk produk ini
    existing_alert = StockAlert.objects.filter(
        produk=produk,
        is_resolved=False,
        alert_type='PREDICTION_ALERT'
    ).first()
    
    if not existing_alert:
        StockAlert.objects.create(
            produk=produk,
            alert_type='PREDICTION_ALERT',
            message=message,
            severity=severity
        )
        return True
    
    return False

def get_stock_alerts_count():
    """Hitung jumlah alert yang aktif"""
    try:
        from inventori.models import StockAlert
        return StockAlert.objects.filter(is_resolved=False).count()
    except:
        return 0

def get_critical_alerts():
    """Ambil alert kritis"""
    try:
        from inventori.models import StockAlert
        return StockAlert.objects.filter(
            is_resolved=False,
            severity__in=['CRITICAL', 'HIGH']
        ).order_by('-created_at')[:10]
    except:
        return []

def get_prediction_summary():
    """Ambil summary data prediksi"""
    try:
        from inventori.models import Produk
        
        total_products = Produk.objects.count()
        products_with_prediction = Produk.objects.filter(stok_prediksi__gt=0).count()
        
        # Produk dengan alert
        critical_products = Produk.objects.filter(alert_status='CRITICAL').count()
        low_products = Produk.objects.filter(alert_status='LOW').count()
        out_of_stock = Produk.objects.filter(alert_status='OUT_OF_STOCK').count()
        safe_products = Produk.objects.filter(alert_status='SAFE').count()
        
        # Last sync time
        last_update = Produk.objects.filter(last_prediction_update__isnull=False).order_by('-last_prediction_update').first()
        
        return {
            'total_products': total_products,
            'products_with_prediction': products_with_prediction,
            'prediction_coverage': round((products_with_prediction / total_products * 100) if total_products > 0 else 0, 1),
            'critical_products': critical_products,
            'low_products': low_products,
            'out_of_stock': out_of_stock,
            'safe_products': safe_products,
            'last_sync': last_update.last_prediction_update if last_update else None
        }
        
    except Exception as e:
        print(f"❌ Error in get_prediction_summary: {e}")
        return {
            'total_products': 0,
            'products_with_prediction': 0,
            'prediction_coverage': 0,
            'critical_products': 0,
            'low_products': 0,
            'out_of_stock': 0,
            'safe_products': 0,
            'last_sync': None
        }