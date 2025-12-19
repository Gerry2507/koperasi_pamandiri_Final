import pandas as pd
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import F, Q
from django.http import JsonResponse
from django.utils import timezone
from .models import Produk, Kategori, Satuan, StockAlert
from .forms import UploadFileForm

@login_required
def index(request):
    produk_list = Produk.objects.select_related('golongan', 'satuan').all()
    
    # Filter berdasarkan status stok - HANYA 3 OPTION: semua, aman, rendah
    status_filter = request.GET.get('status')
    if status_filter:
        if status_filter == 'aman':
            # Hanya produk dengan prediksi AMAN (stok >= prediksi)
            produk_list = produk_list.filter(
                Q(stok_prediksi__gt=0) & Q(stok__gte=F('stok_prediksi'))
            )
        elif status_filter == 'rendah':
            # Produk dengan prediksi RENDAH (stok < prediksi)
            produk_list = produk_list.filter(
                Q(stok_prediksi__gt=0) & Q(stok__lt=F('stok_prediksi'))
            )
        # 'semua' tidak perlu filter tambahan
    
    # Hitung kebutuhan restock untuk setiap produk
    produk_list_with_restock = []
    for produk in produk_list:
        restock_amount = 0
        if produk.stok_prediksi > 0 and produk.stok < produk.stok_prediksi:
            restock_amount = produk.stok_prediksi - produk.stok
        
        produk_list_with_restock.append({
            'produk': produk,
            'restock_amount': restock_amount
        })
    
    # Ambil data alerts untuk ditampilkan
    active_alerts_count = StockAlert.objects.filter(is_resolved=False).count()
    critical_alerts = StockAlert.objects.filter(
        is_resolved=False, 
        severity__in=['CRITICAL', 'HIGH']
    )[:5]
    
    # Hitung statistik prediksi
    total_products = Produk.objects.count()
    products_with_prediction = Produk.objects.filter(stok_prediksi__gt=0).count()
    prediction_coverage = round((products_with_prediction / total_products * 100) if total_products > 0 else 0, 1)
    
    # Hitung produk berdasarkan prediksi
    safe_products_count = Produk.objects.filter(
        stok_prediksi__gt=0, 
        stok__gte=F('stok_prediksi')
    ).count()
    low_products_count = Produk.objects.filter(
        stok_prediksi__gt=0, 
        stok__lt=F('stok_prediksi')
    ).count()
    
    # Last sync time
    last_update = Produk.objects.filter(last_prediction_update__isnull=False).order_by('-last_prediction_update').first()
    last_sync = last_update.last_prediction_update.strftime('%d/%m/%Y %H:%M') if last_update else None
    
    context = {
        'produk_list_with_restock': produk_list_with_restock,  # Ganti ini
        'total_produk': total_products,
        'active_alerts_count': active_alerts_count,
        'critical_alerts': critical_alerts,
        'produk_with_prediction_count': products_with_prediction,
        'prediction_coverage': prediction_coverage,
        'safe_products_count': safe_products_count,
        'low_products_count': low_products_count,
        'last_sync': last_sync,
        'current_filter': status_filter or 'semua'
    }
    return render(request, 'inventori/index.html', context)

@login_required
def upload_produk(request):
    """Upload produk dari Excel - TETAP SAMA"""
    if request.method == 'POST':
        if 'file' not in request.FILES:
            messages.error(request, 'Harap pilih file untuk diupload')
            return redirect('inventori:upload_produk')
        
        file = request.FILES['file']
        
        try:
            if not file.name.endswith(('.xlsx', '.xls')):
                messages.error(request, 'File harus berformat Excel (.xlsx atau .xls)')
                return redirect('inventori:upload_produk')
            
            try:
                df = pd.read_excel(file)
            except Exception as e:
                messages.error(request, f'Gagal membaca file Excel: {str(e)}')
                return redirect('inventori:upload_produk')
            
            if df.empty:
                messages.error(request, 'File Excel kosong atau tidak memiliki data')
                return redirect('inventori:upload_produk')
            
            required_columns = ['nama_barang', 'satuan', 'golongan', 'harga_beli', 'stok', 'harga_jual']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                messages.error(request, f'Kolom yang hilang: {", ".join(missing_columns)}')
                messages.info(request, f'Kolom yang harus ada: {", ".join(required_columns)}')
                return redirect('inventori:upload_produk')
            
            success_count = 0
            error_count = 0
            error_details = []
            
            with transaction.atomic():
                for index, row in df.iterrows():
                    row_num = index + 2
                    
                    try:
                        if pd.isna(row['nama_barang']) or str(row['nama_barang']).strip() == '':
                            continue
                        
                        nama_barang = str(row['nama_barang']).strip()
                        satuan_nama = str(row['satuan']).strip()
                        golongan_nama = str(row['golongan']).strip()
                        
                        try:
                            harga_beli = float(row['harga_beli']) if not pd.isna(row['harga_beli']) else 0
                        except (ValueError, TypeError):
                            harga_beli = 0
                        
                        try:
                            harga_jual = float(row['harga_jual']) if not pd.isna(row['harga_jual']) else 0
                        except (ValueError, TypeError):
                            harga_jual = 0
                        
                        try:
                            stok = int(row['stok']) if not pd.isna(row['stok']) else 0
                        except (ValueError, TypeError):
                            stok = 0
                        
                        if not nama_barang:
                            error_count += 1
                            error_details.append(f"Baris {row_num}: Nama barang tidak boleh kosong")
                            continue
                        
                        if not satuan_nama:
                            error_count += 1
                            error_details.append(f"Baris {row_num}: Satuan tidak boleh kosong")
                            continue
                            
                        if not golongan_nama:
                            error_count += 1
                            error_details.append(f"Baris {row_num}: Golongan tidak boleh kosong")
                            continue
                        
                        kategori, created = Kategori.objects.get_or_create(nama=golongan_nama)
                        satuan, created = Satuan.objects.get_or_create(nama=satuan_nama)
                        
                        existing_product = Produk.objects.filter(nama_barang__iexact=nama_barang).first()
                        if existing_product:
                            existing_product.satuan = satuan
                            existing_product.golongan = kategori
                            existing_product.harga_beli = harga_beli
                            existing_product.stok += stok
                            existing_product.harga_jual = harga_jual
                            existing_product.save()
                            success_count += 1
                        else:
                            last_product = Produk.objects.order_by('-id').first()
                            if last_product:
                                new_id = last_product.id + 1
                            else:
                                new_id = 1
                            kode = f"PRD{new_id:04d}"
                            
                            produk = Produk(
                                kode=kode,
                                nama_barang=nama_barang,
                                satuan=satuan,
                                golongan=kategori,
                                harga_beli=harga_beli,
                                stok=stok,
                                harga_jual=harga_jual
                            )
                            produk.save()
                            success_count += 1
                        
                    except Exception as e:
                        error_count += 1
                        error_details.append(f"Baris {row_num}: {str(e)}")
                        print(f"Error pada baris {row_num}: {e}")
            
            if success_count > 0:
                messages.success(request, f'✅ Berhasil memproses {success_count} produk')
            
            if error_count > 0:
                error_msg = f'❌ {error_count} baris gagal diproses'
                if len(error_details) <= 5:
                    for detail in error_details[:5]:
                        messages.warning(request, detail)
                else:
                    messages.warning(request, f'{error_msg}. Lihat 5 error pertama di atas.')
            else:
                messages.info(request, 'Semua data berhasil diproses!')
                
            return redirect('inventori:index')
            
        except Exception as e:
            messages.error(request, f'❌ Error sistem: {str(e)}')
            return redirect('inventori:upload_produk')
    
    else:
        return render(request, 'inventori/upload.html', {'form': UploadFileForm()})

@login_required
def produk_detail(request, pk):
    produk = get_object_or_404(Produk, pk=pk)
    return render(request, 'inventori/produk_detail.html', {'produk': produk})

@login_required
def reset_produk(request):
    """Reset semua data produk"""
    if request.method == 'POST':
        if 'confirm' in request.POST:
            try:
                count = Produk.objects.count()
                with transaction.atomic():
                    Produk.objects.all().delete()
                messages.success(request, f'✅ Berhasil menghapus {count} produk! Database produk sekarang kosong.')
                return redirect('inventori:index')
            except Exception as e:
                messages.error(request, f'❌ Error saat reset produk: {str(e)}')
                return redirect('inventori:index')
        elif 'cancel' in request.POST:
            messages.info(request, 'Reset produk dibatalkan.')
            return redirect('inventori:index')
    
    total_produk = Produk.objects.count()
    return render(request, 'inventori/reset_confirm.html', {
        'total_produk': total_produk
    })

@login_required
def clear_stok(request):
    """Reset stok semua produk ke 0"""
    if request.method == 'POST':
        if 'confirm' in request.POST:
            try:
                with transaction.atomic():
                    updated_count = Produk.objects.update(stok=0)
                messages.success(request, f'✅ Berhasil reset stok {updated_count} produk ke 0!')
                return redirect('inventori:index')
            except Exception as e:
                messages.error(request, f'❌ Error saat reset stok: {str(e)}')
                return redirect('inventori:index')
        elif 'cancel' in request.POST:
            messages.info(request, 'Reset stok dibatalkan.')
            return redirect('inventori:index')
    
    total_produk = Produk.objects.count()
    return render(request, 'inventori/clear_stok_confirm.html', {
        'total_produk': total_produk
    })

# 🔥 FUNGSI BARU UNTUK ALERT SYSTEM

@login_required
def stock_alerts(request):
    """Halaman untuk melihat semua stock alerts"""
    alerts = StockAlert.objects.all().order_by('-created_at')
    
    # Filter berdasarkan status
    status_filter = request.GET.get('status')
    if status_filter == 'active':
        alerts = alerts.filter(is_resolved=False)
    elif status_filter == 'resolved':
        alerts = alerts.filter(is_resolved=True)
    
    # Filter berdasarkan severity
    severity_filter = request.GET.get('severity')
    if severity_filter:
        alerts = alerts.filter(severity=severity_filter)
    
    context = {
        'alerts': alerts,
        'active_alerts_count': StockAlert.objects.filter(is_resolved=False).count(),
        'critical_alerts_count': StockAlert.objects.filter(
            is_resolved=False, 
            severity__in=['CRITICAL', 'HIGH']
        ).count(),
    }
    return render(request, 'inventori/stock_alerts.html', context)

@login_required
def resolve_alert(request, alert_id):
    """Mark alert as resolved"""
    alert = get_object_or_404(StockAlert, id=alert_id)
    
    if request.method == 'POST':
        alert.is_resolved = True
        alert.resolved_at = timezone.now()
        alert.save()
        messages.success(request, f'Alert untuk {alert.produk.nama_barang} telah diselesaikan.')
    
    return redirect('inventori:stock_alerts')

@login_required
def sync_predictions(request):
    """Manual sync predictions dengan inventory"""
    if request.method == 'POST':
        try:
            from prediction.stock_utils import sync_predictions_with_inventory
            sync_count, alert_count = sync_predictions_with_inventory()
            
            messages.success(
                request, 
                f'✅ Berhasil sync {sync_count} produk. {alert_count} alert dibuat.'
            )
            
            # Auto-update alert status setelah sync
            updated_count = 0
            for product in Produk.objects.all():
                old_status = product.alert_status
                product.update_alert_status()
                if product.alert_status != old_status:
                    product.save(update_fields=['alert_status'])
                    updated_count += 1
            
            if updated_count > 0:
                messages.info(request, f'🔄 {updated_count} status alert diperbarui')
            
        except Exception as e:
            messages.error(request, f'❌ Error sync predictions: {str(e)}')
            # Debug info
            import traceback
            print(f"❌ Sync error: {traceback.format_exc()}")
        
        return redirect('inventori:index')
    
    return redirect('inventori:index')

@login_required
def prediction_status_api(request):
    """API untuk status prediksi"""
    try:
        from prediction.stock_utils import get_prediction_summary
        summary = get_prediction_summary()
        
        return JsonResponse(summary)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
@login_required
def test_prediction_connection(request):
    """Test koneksi ke modul prediction"""
    try:
        from prediction.stock_utils import sync_predictions_with_inventory
        from prediction.models import MonthlyStockPrediction
        
        # Cek apakah ada data prediksi
        prediction_count = MonthlyStockPrediction.objects.count()
        product_count = Produk.objects.count()
        
        messages.info(request, f"📊 Data prediksi tersedia: {prediction_count} records")
        messages.info(request, f"📦 Total produk: {product_count}")
        
        # Test sync
        sync_count, alert_count = sync_predictions_with_inventory()
        
        messages.success(request, f"✅ Sync berhasil: {sync_count} produk diupdate")
        
    except Exception as e:
        messages.error(request, f"❌ Error: {str(e)}")
        import traceback
        print(f"❌ Test connection error: {traceback.format_exc()}")
    
    return redirect('inventori:index')