from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import F  
from datetime import datetime, timedelta  
from inventori.models import Produk

@login_required
def index(request):
    # Hitung statistik
    total_produk = Produk.objects.count()
    stok_rendah = Produk.objects.filter(stok__lte=F('stok_minimum')).count() 
    stok_habis = Produk.objects.filter(stok=0).count()
    
    # Produk dengan stok rendah
    produk_stok_rendah = Produk.objects.filter(stok__lte=F('stok_minimum'))[:10]  
    
    # Data untuk grafik (sederhana)
    today = datetime.now().date()
    last_7_days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    
    # Data dummy untuk penjualan 
    penjualan_per_hari = [0, 0, 0, 0, 0, 0, 0]  # Data dummy
    
    context = {
        'total_produk': total_produk,
        'stok_rendah': stok_rendah,
        'stok_habis': stok_habis,
        'produk_stok_rendah': produk_stok_rendah,
        'labels': [day.strftime('%d/%m') for day in last_7_days],
        'penjualan_data': penjualan_per_hari,
    }
    
    return render(request, 'dashboard/index.html', context)