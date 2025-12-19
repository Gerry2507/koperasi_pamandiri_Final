from django import forms

class UploadFileForm(forms.Form):
    file = forms.FileField(
        label='Pilih File Excel',
        help_text='File harus berformat .xlsx',
        widget=forms.FileInput(attrs={'accept': '.xlsx,.xls'})
    )