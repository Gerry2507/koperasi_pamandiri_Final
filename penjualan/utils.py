# penjualan/utils.py (FILE BARU)
import pandas as pd
from django.http import HttpResponse
from .models import Penjualan

def generate_excel_export(transaksi_queryset, filename):
    """Generate Excel export from transaction queryset"""
    data = []
    for transaksi in transaksi_queryset:
        for item in transaksi.items.all():
            data.append({
                'Tanggal': transaksi.tanggal_penjualan,
                'No. Transaksi': transaksi.nomor_transaksi,
                'Produk': item.produk.nama_barang,
                'Kode Produk': item.produk.kode,
                'Quantity': item.quantity,
                'Harga Satuan': float(item.harga),
                'Subtotal': float(item.subtotal),
                'Total Transaksi': float(transaksi.total),
                'Bayar': float(transaksi.bayar),
                'Kembalian': float(transaksi.kembalian),
                'Kasir': transaksi.created_by.username,
                'Catatan': transaksi.catatan or ''
            })
    
    if not data:
        return None
    
    df = pd.DataFrame(data)
    
    # Create HTTP response with Excel file
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    with pd.ExcelWriter(response, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Laporan Penjualan', index=False)
        
        # Auto-adjust column widths
        worksheet = writer.sheets['Laporan Penjualan']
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
    
    return response

def get_month_name(month_number):
    """Convert month number to Indonesian month name"""
    months = {
        1: 'Januari', 2: 'Februari', 3: 'Maret', 4: 'April',
        5: 'Mei', 6: 'Juni', 7: 'Juli', 8: 'Agustus',
        9: 'September', 10: 'Oktober', 11: 'November', 12: 'Desember'
    }
    return months.get(month_number, '')