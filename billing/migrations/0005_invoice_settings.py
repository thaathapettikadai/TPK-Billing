from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('billing', '0004_pwa_push_notifications'),
    ]

    operations = [
        migrations.CreateModel(
            name='InvoiceSettings',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('company_name', models.CharField(default='Thaatha Petti Kadai', max_length=200)),
                ('company_address', models.TextField(blank=True)),
                ('company_phone', models.CharField(blank=True, max_length=30)),
                ('company_email', models.EmailField(blank=True, max_length=254)),
                ('company_website', models.CharField(blank=True, max_length=255)),
                ('company_gstin', models.CharField(blank=True, max_length=15)),
                ('company_state_name', models.CharField(blank=True, max_length=100)),
                ('company_state_code', models.CharField(blank=True, max_length=10)),
                ('company_pan', models.CharField(blank=True, max_length=10)),
                ('company_logo', models.ImageField(blank=True, null=True, upload_to='invoice/')),
                ('bank_name', models.CharField(blank=True, max_length=200)),
                ('bank_account', models.CharField(blank=True, max_length=50)),
                ('bank_branch_ifsc', models.CharField(blank=True, max_length=100)),
                ('default_payment_terms', models.CharField(blank=True, max_length=200)),
                ('default_delivery_note', models.CharField(blank=True, max_length=200)),
                ('default_supplier_reference', models.CharField(blank=True, max_length=200)),
                ('default_other_reference', models.CharField(blank=True, max_length=200)),
                ('default_buyer_order_number', models.CharField(blank=True, max_length=200)),
                ('default_buyer_order_date', models.DateField(blank=True, null=True)),
                ('default_terms_conditions', models.TextField(blank=True, default='Goods once sold are not returnable.')),
                ('default_note', models.TextField(blank=True)),
                ('default_declaration', models.TextField(blank=True, default='We declare that this invoice shows the actual price of the goods described and that all particulars are true and correct.')),
                ('default_invoice_footer', models.CharField(blank=True, default='This is a computer generated invoice.', max_length=255)),
                ('default_hsn_code', models.CharField(blank=True, max_length=20)),
                ('default_gst_rate', models.DecimalField(decimal_places=2, default=0, max_digits=5)),
                ('default_unit', models.CharField(blank=True, default='Nos', max_length=30)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Invoice Settings',
                'verbose_name_plural': 'Invoice Settings',
            },
        ),
    ]
