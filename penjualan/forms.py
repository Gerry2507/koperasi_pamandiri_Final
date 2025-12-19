# penjualan/forms.py
from django import forms
from django.utils import timezone
from .models import Penjualan, PenjualanItem

class PenjualanForm(forms.ModelForm):
    tanggal_penjualan = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'max': timezone.now().date().isoformat()
        }),
        initial=timezone.now().date(),
        label="Tanggal Penjualan"
    )
    
    class Meta:
        model = Penjualan
        fields = ['tanggal_penjualan', 'bayar', 'catatan']
        widgets = {
            'bayar': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'step': '500'
            }),
            'catatan': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Catatan transaksi...'
            }),
        }
    
    def clean_tanggal_penjualan(self):
        tanggal = self.cleaned_data.get('tanggal_penjualan')
        if tanggal and tanggal > timezone.now().date():
            raise forms.ValidationError("Tanggal penjualan tidak boleh lebih dari hari ini")
        return tanggal

class PenjualanItemForm(forms.ModelForm):
    class Meta:
        model = PenjualanItem
        fields = ['produk', 'quantity', 'harga']
        widgets = {
            'produk': forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1'
            }),
            'harga': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'step': '500'
            }),
        }