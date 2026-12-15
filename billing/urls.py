from django.urls import path
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from . import views

urlpatterns = [
    path('login/', LoginView.as_view(template_name='billing/login.html'), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('sw.js', views.service_worker, name='service_worker'),
    path('offline/', views.offline, name='offline'),
    path('notifications/status/', views.push_status, name='push_status'),
    path('notifications/subscribe/', views.push_subscribe, name='push_subscribe'),
    path('notifications/unsubscribe/', views.push_unsubscribe, name='push_unsubscribe'),
    path('', login_required(views.dashboard), name='dashboard'),
    path('items/', login_required(views.manage_items), name='manage_items'),
    path('items/edit/<int:pk>/', login_required(views.edit_item), name='edit_item'),
    path('items/delete/<int:pk>/', login_required(views.delete_item), name='delete_item'),
    path('categories/', login_required(views.manage_categories), name='manage_categories'),
    path('categories/edit/<int:pk>/', login_required(views.edit_category), name='edit_category'),
    path('categories/delete/<int:pk>/', login_required(views.delete_category), name='delete_category'),
    path('customers/', login_required(views.manage_customers), name='manage_customers'),
    path('customers/edit/<int:pk>/', login_required(views.edit_customer), name='edit_customer'),
    path('customers/delete/<int:pk>/', login_required(views.delete_customer), name='delete_customer'),
    path('billing/', login_required(views.billing), name='billing'),
    path('billing/create/', login_required(views.create_invoice), name='create_invoice'),
    path('invoices/', login_required(views.invoices), name='invoices'),
    path('invoices/<int:pk>/', login_required(views.invoice_detail), name='invoice_detail'),
    path('invoices/<int:pk>/pdf/', login_required(views.generate_pdf), name='generate_pdf'),
    path('invoices/<int:pk>/whatsapp/', login_required(views.send_whatsapp), name='send_whatsapp'),
    path('reports/', login_required(views.reports), name='reports'),
    path('reports/export/excel/', login_required(views.export_sales_excel), name='export_sales_excel'),
    path('reports/gdrive/upload/', login_required(views.gdrive_upload), name='gdrive_upload'),
    path('reports/email/send/', login_required(views.email_sales_report), name='email_sales_report'),
    path('invoice-settings/', login_required(views.invoice_settings), name='invoice_settings'),
]
