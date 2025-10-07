from django import forms
from .models import Order

class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = [
            'first_name', 'last_name', 'phone', 'email',
            'address_line_1', 'address_line_2', 'country',
            'state', 'city', 'order_note'
        ]
        widgets = {
            'address_line_1': forms.TextInput(attrs={'maxlength': 150}),
            'address_line_2': forms.TextInput(attrs={'maxlength': 150}),
            'order_note': forms.Textarea(attrs={'maxlength': 200, 'rows': 3}),
        }
