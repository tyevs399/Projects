import re

from django import forms


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(max_length=120, label='Full name')
    email = forms.EmailField()
    address = forms.CharField(max_length=220, label='Street address')
    city = forms.CharField(max_length=100)
    state = forms.CharField(max_length=50)
    postal_code = forms.CharField(max_length=24, label='Postal code')

    def clean_postal_code(self):
        postal_code = self.cleaned_data['postal_code'].strip()
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 -]{2,23}', postal_code):
            raise forms.ValidationError('Enter a valid postal code.')
        return postal_code

    def clean_address(self):
        address = self.cleaned_data['address'].strip()
        if len(address) < 5:
            raise forms.ValidationError('Enter a complete street address.')
        return address

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'field-input'