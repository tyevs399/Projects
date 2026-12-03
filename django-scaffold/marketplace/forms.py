from django import forms


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(max_length=120, label='Full name')
    email = forms.EmailField()
    address = forms.CharField(max_length=220, label='Street address')
    city = forms.CharField(max_length=100)
    state = forms.CharField(max_length=50)
    postal_code = forms.CharField(max_length=24, label='Postal code')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'field-input'