from django.db import models


class Customer(models.Model):
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=15, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    gstin = models.CharField(max_length=15, blank=True, null=True)
    state_name = models.CharField(max_length=100, blank=True, null=True)
    state_code = models.CharField(max_length=10, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.phone}"

    class Meta:
        ordering = ['-created_at']


class ProductCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']
        verbose_name = 'Product Category'
        verbose_name_plural = 'Product Categories'


class Product(models.Model):
    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products',
    )
    description = models.TextField(blank=True, null=True)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2)
    hsn_code = models.CharField(max_length=20, blank=True, null=True)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    stock_quantity = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    @property
    def profit(self):
        return self.selling_price - self.cost_price

    class Meta:
        ordering = ['category__name', 'name']


class Invoice(models.Model):
    PAYMENT_CHOICES = [
        ('cash', 'Cash'),
        ('upi', 'UPI'),
        ('card', 'Card'),
        ('bank_transfer', 'Bank Transfer'),
    ]

    invoice_number = models.CharField(max_length=50, unique=True)
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    customer_name = models.CharField(max_length=200)
    customer_phone = models.CharField(max_length=15, blank=True, null=True)
    customer_address = models.TextField(blank=True, null=True)
    customer_gstin = models.CharField(max_length=15, blank=True, null=True)
    customer_state_name = models.CharField(max_length=100, blank=True, null=True)
    customer_state_code = models.CharField(max_length=10, blank=True, null=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    total_cost = models.DecimalField(max_digits=10, decimal_places=2)
    payment_mode = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='cash')
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"INV-{self.invoice_number}"

    @property
    def profit(self):
        return self.total_amount - self.total_cost

    class Meta:
        ordering = ['-created_at']


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    product_name = models.CharField(max_length=200)
    quantity = models.IntegerField()
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    hsn_code = models.CharField(max_length=20, blank=True, null=True)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"

    @property
    def profit(self):
        return (self.selling_price - self.cost_price) * self.quantity

    class Meta:
        ordering = ['id']


class PushSubscription(models.Model):
    session_key = models.CharField(max_length=40, db_index=True)
    endpoint = models.TextField(unique=True)
    p256dh = models.TextField()
    auth = models.TextField()
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Push subscription {self.pk}'

    class Meta:
        ordering = ['-created_at']


class NotificationHistory(models.Model):
    STATUS_CHOICES = [
        ('sent', 'Sent'),
        ('failed', 'Failed'),
        ('expired', 'Expired'),
    ]

    subscription = models.ForeignKey(
        PushSubscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications',
    )
    session_key = models.CharField(max_length=40, db_index=True)
    title = models.CharField(max_length=200)
    body = models.TextField()
    url = models.CharField(max_length=500, default='/')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.title} ({self.status})'

    class Meta:
        ordering = ['-created_at']


class InvoiceSettings(models.Model):
    company_name = models.CharField(max_length=200, default='Thaatha Petti Kadai')
    company_address = models.TextField(blank=True)
    company_phone = models.CharField(max_length=30, blank=True)
    company_email = models.EmailField(blank=True)
    company_website = models.CharField(max_length=255, blank=True)
    company_gstin = models.CharField(max_length=15, blank=True)
    company_state_name = models.CharField(max_length=100, blank=True)
    company_state_code = models.CharField(max_length=10, blank=True)
    company_pan = models.CharField(max_length=10, blank=True)
    company_logo = models.ImageField(upload_to='invoice/', blank=True, null=True)
    bank_name = models.CharField(max_length=200, blank=True)
    bank_account = models.CharField(max_length=50, blank=True)
    bank_branch_ifsc = models.CharField(max_length=100, blank=True)
    default_payment_terms = models.CharField(max_length=200, blank=True)
    default_delivery_note = models.CharField(max_length=200, blank=True)
    default_supplier_reference = models.CharField(max_length=200, blank=True)
    default_other_reference = models.CharField(max_length=200, blank=True)
    default_buyer_order_number = models.CharField(max_length=200, blank=True)
    default_buyer_order_date = models.DateField(blank=True, null=True)
    default_despatch_document_number = models.CharField(max_length=200, blank=True)
    default_delivery_note_date = models.DateField(blank=True, null=True)
    default_dispatched_through = models.CharField(max_length=200, blank=True)
    default_destination = models.CharField(max_length=200, blank=True)
    default_buyer_name = models.CharField(max_length=200, blank=True)
    default_buyer_address = models.TextField(blank=True)
    default_buyer_gstin = models.CharField(max_length=15, blank=True)
    default_buyer_state_name = models.CharField(max_length=100, blank=True)
    default_buyer_state_code = models.CharField(max_length=10, blank=True)
    default_terms_conditions = models.TextField(
        blank=True,
        default='Goods once sold are not returnable.',
    )
    default_note = models.TextField(blank=True)
    default_declaration = models.TextField(
        blank=True,
        default='We declare that this invoice shows the actual price of the goods described and that all particulars are true and correct.',
    )
    default_invoice_footer = models.CharField(
        max_length=255,
        blank=True,
        default='This is a computer generated invoice.',
    )
    default_hsn_code = models.CharField(max_length=20, blank=True)
    default_gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    default_unit = models.CharField(max_length=30, blank=True, default='Nos')
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_settings(cls):
        return cls.objects.filter(pk=1).first()

    def __str__(self):
        return 'Invoice Settings'

    class Meta:
        verbose_name = 'Invoice Settings'
        verbose_name_plural = 'Invoice Settings'
