from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('billing', '0005_invoice_settings'),
    ]

    operations = [
        migrations.AddField(
            model_name='invoicesettings',
            name='default_buyer_address',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='invoicesettings',
            name='default_buyer_gstin',
            field=models.CharField(blank=True, max_length=15),
        ),
        migrations.AddField(
            model_name='invoicesettings',
            name='default_buyer_name',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='invoicesettings',
            name='default_buyer_state_code',
            field=models.CharField(blank=True, max_length=10),
        ),
        migrations.AddField(
            model_name='invoicesettings',
            name='default_buyer_state_name',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='invoicesettings',
            name='default_delivery_note_date',
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='invoicesettings',
            name='default_despatch_document_number',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='invoicesettings',
            name='default_destination',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='invoicesettings',
            name='default_dispatched_through',
            field=models.CharField(blank=True, max_length=200),
        ),
    ]
