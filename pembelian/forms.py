from django import forms
from .models import Supplier, PurchaseOrder, PurchaseOrderItem

class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['nama', 'alamat', 'telepon', 'email']
        widgets = {
            'nama': forms.TextInput(attrs={'class': 'form-control'}),
            'alamat': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'telepon': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

class PurchaseOrderForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = ['supplier', 'tanggal', 'catatan']
        widgets = {
            'supplier': forms.Select(attrs={'class': 'form-control'}),
            'tanggal': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'catatan': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

# Optional: Tambah placeholder di forms.py untuk harga
class PurchaseOrderItemForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrderItem
        fields = ['produk', 'quantity', 'harga']
        widgets = {
            'produk': forms.Select(attrs={
                'class': 'form-control',
                'placeholder': 'Pilih Produk'
            }),
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Jumlah'
            }),
            'harga': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Harga Beli'
            }),
        }