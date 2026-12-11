from django.urls import path
from . import views

urlpatterns = [
    path('sw.js', views.service_worker, name='service_worker'),
    path('offline/', views.offline, name='offline'),
    path('notifications/status/', views.push_status, name='push_status'),
    path('notifications/subscribe/', views.push_subscribe, name='push_subscribe'),
    path('notifications/unsubscribe/', views.push_unsubscribe, name='push_unsubscribe'),
    path('', views.dashboard, name='dashboard'),
    path('items/', views.manage_items, name='manage_items'),
    path('items/edit/<int:pk>/', views.edit_item, name='edit_item'),
    path('items/delete/<int:pk>/', views.delete_item, name='delete_item'),
    path('categories/', views.manage_categories, name='manage_categories'),
    path('categories/edit/<int:pk>/', views.edit_category, name='edit_category'),
    path('categories/delete/<int:pk>/', views.delete_category, name='delete_category'),
    path('customers/', views.manage_customers, name='manage_customers'),
    path('customers/edit/<int:pk>/', views.edit_customer, name='edit_customer'),
    path('customers/delete/<int:pk>/', views.delete_customer, name='delete_customer'),
    path('billing/', views.billing, name='billing'),
    path('billing/create/', views.create_invoice, name='create_invoice'),
    path('invoices/', views.invoices, name='invoices'),
    path('invoices/<int:pk>/', views.invoice_detail, name='invoice_detail'),
    path('invoices/<int:pk>/pdf/', views.generate_pdf, name='generate_pdf'),
    path('invoices/<int:pk>/whatsapp/', views.send_whatsapp, name='send_whatsapp'),
    path('reports/', views.reports, name='reports'),
    path('invoice-settings/', views.invoice_settings, name='invoice_settings'),
]
