# penjualan/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.db import transaction
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count
import json
import pandas as pd
from datetime import datetime

from .models import Penjualan, PenjualanItem
from inventori.models import Produk
from .forms import PenjualanForm, PenjualanItemForm

@login_required
def pos_view(request):
    """POS Interface"""
    products = Produk.objects.filter(stok__gt=0).order_by('nama_barang')
    penjualan_form = PenjualanForm()
    
    return render(request, 'penjualan/pos.html', {
        'products': products,
        'penjualan_form': penjualan_form,
        'title': 'POS System'
    })

@login_required
def process_sale(request):
    """Process POS transaction - FIXED TANGGAL"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            print("=== DEBUG PROCESS SALE ===")
            print("Data received:", data)
            
            cart_items = data.get('cart', [])
            total = float(data.get('total', 0))
            bayar = float(data.get('bayar', 0))
            catatan = data.get('catatan', '')
            tanggal_penjualan_str = data.get('tanggal_penjualan')
            
            print(f"Tanggal dari frontend: {tanggal_penjualan_str}")
            
            # PROSES TANGGAL
            if tanggal_penjualan_str:
                try:
                    tanggal_penjualan = datetime.strptime(tanggal_penjualan_str, '%Y-%m-%d').date()
                    print(f"Tanggal parsed: {tanggal_penjualan}")
                except ValueError:
                    return JsonResponse({
                        'success': False, 
                        'error': 'Format tanggal tidak valid'
                    })
            else:
                tanggal_penjualan = timezone.now().date()
                print(f"Tanggal default: {tanggal_penjualan}")
            
            # VALIDASI
            if tanggal_penjualan > timezone.now().date():
                return JsonResponse({
                    'success': False, 
                    'error': 'Tanggal penjualan tidak boleh lebih dari hari ini!'
                })
            
            if bayar < total:
                return JsonResponse({
                    'success': False, 
                    'error': 'Jumlah bayar kurang dari total!'
                })
            
            if not cart_items:
                return JsonResponse({
                    'success': False, 
                    'error': 'Keranjang belanja kosong!'
                })
            
            # CHECK STOK
            for item in cart_items:
                product = Produk.objects.get(id=item['product_id'])
                if product.stok < item['quantity']:
                    return JsonResponse({
                        'success': False,
                        'error': f'Stok {product.nama_barang} tidak mencukupi! Stok tersedia: {product.stok}'
                    })
            
            # CREATE TRANSACTION
            with transaction.atomic():
                penjualan = Penjualan.objects.create(
                    tanggal_penjualan=tanggal_penjualan,
                    total=total,
                    bayar=bayar,
                    kembalian=bayar - total,
                    created_by=request.user,
                    catatan=catatan
                )
                
                print(f"Transaksi dibuat: {penjualan.nomor_transaksi}")
                print(f"Tanggal disimpan: {penjualan.tanggal_penjualan}")
                
                # CREATE ITEMS
                for item in cart_items:
                    product = Produk.objects.get(id=item['product_id'])
                    PenjualanItem.objects.create(
                        penjualan=penjualan,
                        produk=product,
                        quantity=item['quantity'],
                        harga=item['price'],
                        subtotal=item['subtotal']
                    )
                    
                    # UPDATE STOK
                    product.stok -= item['quantity']
                    product.save()
                
                return JsonResponse({
                    'success': True,
                    'nomor_transaksi': penjualan.nomor_transaksi,
                    'kembalian': float(penjualan.kembalian),
                    'transaksi_id': penjualan.id,
                    'tanggal_disimpan': penjualan.tanggal_penjualan.isoformat()
                })
                
        except Exception as e:
            print(f"ERROR: {str(e)}")
            return JsonResponse({'success': False, 'error': f'Terjadi kesalahan: {str(e)}'})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
def transaksi_list(request):
    """Sales History dengan filter"""
    transaksi_list = Penjualan.objects.all().select_related('created_by').prefetch_related('items')
    
    # Filter by bulan dan tahun
    bulan = request.GET.get('bulan')
    tahun = request.GET.get('tahun')
    
    if bulan and tahun:
        transaksi_list = transaksi_list.filter(
            tanggal_penjualan__year=tahun,
            tanggal_penjualan__month=bulan
        )
    
    # Filter by date range
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    if start_date:
        transaksi_list = transaksi_list.filter(tanggal_penjualan__gte=start_date)
    if end_date:
        transaksi_list = transaksi_list.filter(tanggal_penjualan__lte=end_date)
    
    # Calculate summary
    total_penjualan = sum(t.total for t in transaksi_list)
    total_transaksi = transaksi_list.count()
    
    # Get available years for filter
    tahun_list = Penjualan.objects.dates('tanggal_penjualan', 'year')
    
    return render(request, 'penjualan/transaksi_list.html', {
        'transaksi_list': transaksi_list,
        'total_penjualan': total_penjualan,
        'total_transaksi': total_transaksi,
        'tahun_list': tahun_list,
        'title': 'Riwayat Penjualan'
    })

@login_required
def transaksi_detail(request, pk):
    """Transaction Detail"""
    transaksi = get_object_or_404(Penjualan, pk=pk)
    return render(request, 'penjualan/transaksi_detail.html', {
        'transaksi': transaksi,
        'title': f'Detail Transaksi {transaksi.nomor_transaksi}'
    })

@login_required
def get_product_info(request, product_id):
    """Get product info for AJAX"""
    try:
        product = Produk.objects.get(id=product_id)
        return JsonResponse({
            'success': True,
            'product': {
                'id': product.id,
                'nama_barang': product.nama_barang,
                'harga_jual': float(product.harga_jual),
                'stok': product.stok,
                'kode': product.kode
            }
        })
    except Produk.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Produk tidak ditemukan'})

@login_required
def export_excel(request):
    """Export transaksi ke Excel dengan PROFIT"""
    try:
        bulan = request.GET.get('bulan')
        tahun = request.GET.get('tahun')
        
        transaksi_list = Penjualan.objects.all().select_related('created_by').prefetch_related('items')
        
        if bulan and tahun:
            transaksi_list = transaksi_list.filter(
                tanggal_penjualan__year=tahun,
                tanggal_penjualan__month=bulan
            )
            filename = f"Laporan_Profit_{tahun}_{bulan}.xlsx"
        else:
            filename = f"Laporan_Profit_Semua.xlsx"
        
        # Prepare data dengan PROFIT
        data = []
        total_profit = 0
        
        for transaksi in transaksi_list:
            for item in transaksi.items.all():
                # HITUNG PROFIT
                profit = (float(item.harga) - float(item.produk.harga_beli)) * item.quantity
                total_profit += profit
                
                data.append({
                    'Tanggal': transaksi.tanggal_penjualan.strftime('%d/%m/%Y'),
                    'No. Transaksi': transaksi.nomor_transaksi,
                    'Produk': item.produk.nama_barang,
                    'Kode': item.produk.kode,
                    'Qty': item.quantity,
                    'Harga Beli': float(item.produk.harga_beli),
                    'Harga Jual': float(item.harga),
                    'Subtotal': float(item.subtotal),
                    'Profit': profit,
                    'Kasir': transaksi.created_by.username,
                })
        
        if not data:
            messages.warning(request, "Tidak ada data untuk diexport")
            return redirect('penjualan:transaksi_list')
        
        # SUMMARY
        summary_data = {
            'Tanggal': 'TOTAL SUMMARY',
            'No. Transaksi': '',
            'Produk': '',
            'Kode': '',
            'Qty': sum(item['Qty'] for item in data),
            'Harga Beli': '',
            'Harga Jual': '',
            'Subtotal': sum(item['Subtotal'] for item in data),
            'Profit': total_profit,
            'Kasir': f'{len(data)} items'
        }
        data.append(summary_data)
        
        # EXPORT KE EXCEL
        df = pd.DataFrame(data)
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        with pd.ExcelWriter(response, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Laporan Profit', index=False)
            
            # Auto-adjust column widths
            worksheet = writer.sheets['Laporan Profit']
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = (max_length + 2)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        messages.success(request, f"Excel berhasil diexport! Total Profit: Rp {total_profit:,.0f}")
        return response
        
    except Exception as e:
        messages.error(request, f"Error exporting Excel: {str(e)}")
        return redirect('penjualan:transaksi_list')