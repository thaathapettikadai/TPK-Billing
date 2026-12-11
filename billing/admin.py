from django.contrib import admin
from .models import (
    Customer,
    Product,
    Invoice,
    InvoiceItem,
    PushSubscription,
    NotificationHistory,
    InvoiceSettings,
    ProductCategory,
)


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 0
    readonly_fields = ('total',)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'gstin', 'state_name', 'created_at')
    search_fields = ('name', 'phone', 'email', 'gstin')
    list_filter = ('created_at',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'selling_price', 'cost_price', 'hsn_code', 'gst_rate', 'stock_quantity', 'is_active', 'created_at')
    search_fields = ('name', 'description')
    list_filter = ('category', 'is_active', 'created_at')


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'created_at')
    search_fields = ('name', 'description')
    list_filter = ('is_active', 'created_at')


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'customer_name', 'customer_phone', 'total_amount', 'payment_mode', 'created_at')
    search_fields = ('invoice_number', 'customer_name', 'customer_phone')
    list_filter = ('payment_mode', 'created_at')
    inlines = [InvoiceItemInline]
    readonly_fields = ('total_amount', 'total_cost', 'created_at', 'updated_at')


@admin.register(PushSubscription)
class PushSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('id', 'session_key', 'active', 'created_at', 'updated_at')
    list_filter = ('active', 'created_at')
    search_fields = ('session_key', 'endpoint')
    readonly_fields = ('session_key', 'endpoint', 'p256dh', 'auth', 'created_at', 'updated_at')


@admin.register(NotificationHistory)
class NotificationHistoryAdmin(admin.ModelAdmin):
    list_display = ('title', 'session_key', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('title', 'body', 'session_key')
    readonly_fields = ('subscription', 'session_key', 'title', 'body', 'url', 'status', 'error', 'created_at')


@admin.register(InvoiceSettings)
class InvoiceSettingsAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'company_gstin', 'company_phone', 'updated_at')
    readonly_fields = ('updated_at',)
