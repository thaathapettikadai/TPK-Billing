from django import forms
from .models import Customer, Product, ProductCategory, InvoiceSettings


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['name', 'phone', 'email', 'address', 'gstin', 'state_name', 'state_code']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'required': False}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'gstin': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 15}),
            'state_name': forms.TextInput(attrs={'class': 'form-control'}),
            'state_code': forms.TextInput(attrs={'class': 'form-control'}),
        }


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'category', 'description', 'selling_price', 'cost_price', 'hsn_code', 'gst_rate', 'stock_quantity', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'selling_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'cost_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'hsn_code': forms.TextInput(attrs={'class': 'form-control'}),
            'gst_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'stock_quantity': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class ProductCategoryForm(forms.ModelForm):
    class Meta:
        model = ProductCategory
        fields = ['name', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class InvoiceSettingsForm(forms.ModelForm):
    class Meta:
        model = InvoiceSettings
        fields = [
            'company_name',
            'company_address',
            'company_phone',
            'company_email',
            'company_website',
            'company_gstin',
            'company_state_name',
            'company_state_code',
            'company_pan',
            'company_logo',
            'bank_name',
            'bank_account',
            'bank_branch_ifsc',
            'default_payment_terms',
            'default_delivery_note',
            'default_supplier_reference',
            'default_other_reference',
            'default_buyer_order_number',
            'default_buyer_order_date',
            'default_despatch_document_number',
            'default_delivery_note_date',
            'default_dispatched_through',
            'default_destination',
            'default_buyer_name',
            'default_buyer_address',
            'default_buyer_gstin',
            'default_buyer_state_name',
            'default_buyer_state_code',
            'default_terms_conditions',
            'default_note',
            'default_declaration',
            'default_invoice_footer',
            'default_hsn_code',
            'default_gst_rate',
            'default_unit',
        ]
        widgets = {
            'company_name': forms.TextInput(attrs={'class': 'form-control'}),
            'company_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'company_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'company_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'company_website': forms.TextInput(attrs={'class': 'form-control'}),
            'company_gstin': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 15}),
            'company_state_name': forms.TextInput(attrs={'class': 'form-control'}),
            'company_state_code': forms.TextInput(attrs={'class': 'form-control'}),
            'company_pan': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 10}),
            'company_logo': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'bank_name': forms.TextInput(attrs={'class': 'form-control'}),
            'bank_account': forms.TextInput(attrs={'class': 'form-control'}),
            'bank_branch_ifsc': forms.TextInput(attrs={'class': 'form-control'}),
            'default_payment_terms': forms.TextInput(attrs={'class': 'form-control'}),
            'default_delivery_note': forms.TextInput(attrs={'class': 'form-control'}),
            'default_supplier_reference': forms.TextInput(attrs={'class': 'form-control'}),
            'default_other_reference': forms.TextInput(attrs={'class': 'form-control'}),
            'default_buyer_order_number': forms.TextInput(attrs={'class': 'form-control'}),
            'default_buyer_order_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'default_despatch_document_number': forms.TextInput(attrs={'class': 'form-control'}),
            'default_delivery_note_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'default_dispatched_through': forms.TextInput(attrs={'class': 'form-control'}),
            'default_destination': forms.TextInput(attrs={'class': 'form-control'}),
            'default_buyer_name': forms.TextInput(attrs={'class': 'form-control'}),
            'default_buyer_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'default_buyer_gstin': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 15}),
            'default_buyer_state_name': forms.TextInput(attrs={'class': 'form-control'}),
            'default_buyer_state_code': forms.TextInput(attrs={'class': 'form-control'}),
            'default_terms_conditions': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'default_note': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'default_declaration': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'default_invoice_footer': forms.TextInput(attrs={'class': 'form-control'}),
            'default_hsn_code': forms.TextInput(attrs={'class': 'form-control'}),
            'default_gst_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'default_unit': forms.TextInput(attrs={'class': 'form-control'}),
        }
