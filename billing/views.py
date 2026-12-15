from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse, FileResponse, Http404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from urllib.parse import urlparse
from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncDate, TruncWeek, TruncMonth, TruncYear
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from django.utils.html import escape
from io import BytesIO
from . import gdrive, mailer, reporting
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
from .forms import CustomerForm, ProductForm, ProductCategoryForm, InvoiceSettingsForm
import json
import zipfile
from django.contrib.staticfiles.finders import find
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image as ReportLabImage
from reportlab.lib.units import inch


def service_worker(request):
    path = find('sw.js')
    if not path:
        raise Http404('Service worker not found')
    return FileResponse(open(path, 'rb'), content_type='application/javascript')


def offline(request):
    return render(request, 'billing/offline.html')


def _invoice_settings():
    saved = InvoiceSettings.get_settings()
    if saved:
        return saved
    return InvoiceSettings(
        company_name=settings.COMPANY_NAME,
        company_address=settings.COMPANY_ADDRESS,
        company_phone=settings.COMPANY_PHONE,
        company_email=settings.COMPANY_EMAIL,
        company_website=settings.COMPANY_WEBSITE,
        company_gstin=settings.COMPANY_GSTIN,
        company_state_name=settings.COMPANY_STATE_NAME,
        company_state_code=settings.COMPANY_STATE_CODE,
        company_pan=settings.COMPANY_PAN,
        bank_name=settings.COMPANY_BANK_NAME,
        bank_account=settings.COMPANY_BANK_ACCOUNT,
        bank_branch_ifsc=settings.COMPANY_BANK_BRANCH_IFSC,
    )


def invoice_settings(request):
    instance = InvoiceSettings.get_settings()
    if request.method == 'POST':
        form = InvoiceSettingsForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, 'Invoice settings saved successfully.')
            return redirect('invoice_settings')
    else:
        form = InvoiceSettingsForm(instance=instance or _invoice_settings())

    return render(request, 'billing/invoice_settings.html', {'form': form})


def _session_key(request):
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def _valid_push_subscription(payload):
    endpoint = str(payload.get('endpoint', '')).strip()
    keys = payload.get('keys') or {}
    p256dh = str(keys.get('p256dh', '')).strip()
    auth = str(keys.get('auth', '')).strip()
    parsed_endpoint = urlparse(endpoint)
    if parsed_endpoint.scheme != 'https' or not parsed_endpoint.netloc:
        return None
    if len(endpoint) > 2048 or not p256dh or not auth:
        return None
    return endpoint, p256dh, auth


@require_http_methods(['GET'])
def push_status(request):
    session_key = _session_key(request)
    subscribed = PushSubscription.objects.filter(
        session_key=session_key,
        active=True,
    ).exists()
    return JsonResponse({
        'success': True,
        'subscribed': subscribed,
        'configured': bool(settings.PUSH_VAPID_PUBLIC_KEY),
        'vapid_public_key': settings.PUSH_VAPID_PUBLIC_KEY,
    })


@csrf_protect
@require_http_methods(['POST'])
def push_subscribe(request):
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)

    subscription = _valid_push_subscription(payload)
    if not subscription:
        return JsonResponse({'success': False, 'error': 'Invalid push subscription'}, status=400)

    endpoint, p256dh, auth = subscription
    session_key = _session_key(request)
    existing = PushSubscription.objects.filter(endpoint=endpoint).first()
    if existing and existing.session_key != session_key:
        return JsonResponse({
            'success': False,
            'error': 'This subscription belongs to another browser session',
        }, status=409)

    PushSubscription.objects.update_or_create(
        endpoint=endpoint,
        defaults={
            'session_key': session_key,
            'p256dh': p256dh,
            'auth': auth,
            'active': True,
        },
    )
    return JsonResponse({'success': True})


@csrf_protect
@require_http_methods(['POST'])
def push_unsubscribe(request):
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)

    endpoint = str(payload.get('endpoint', '')).strip()
    if not endpoint:
        return JsonResponse({'success': False, 'error': 'Endpoint is required'}, status=400)

    updated = PushSubscription.objects.filter(
        session_key=_session_key(request),
        endpoint=endpoint,
    ).update(active=False)
    if not updated:
        return JsonResponse({'success': False, 'error': 'Subscription not found'}, status=404)
    return JsonResponse({'success': True})


def _send_push_notification(session_key, title, body, url='/'):
    if not settings.PUSH_VAPID_PUBLIC_KEY or not settings.PUSH_VAPID_PRIVATE_KEY:
        return

    from pywebpush import WebPushException, webpush

    subscriptions = PushSubscription.objects.filter(
        session_key=session_key,
        active=True,
    )
    payload = json.dumps({
        'title': title,
        'body': body,
        'url': url,
    })

    for subscription in subscriptions:
        subscription_info = {
            'endpoint': subscription.endpoint,
            'keys': {
                'p256dh': subscription.p256dh,
                'auth': subscription.auth,
            },
        }
        try:
            webpush(
                subscription_info=subscription_info,
                data=payload,
                vapid_private_key=settings.PUSH_VAPID_PRIVATE_KEY,
                vapid_claims={'sub': settings.PUSH_VAPID_SUBJECT},
            )
            NotificationHistory.objects.create(
                subscription=subscription,
                session_key=session_key,
                title=title,
                body=body,
                url=url,
                status='sent',
            )
        except WebPushException as error:
            status_code = error.response.status_code if error.response is not None else None
            expired = status_code in (404, 410)
            if expired:
                subscription.active = False
                subscription.save(update_fields=['active', 'updated_at'])
            NotificationHistory.objects.create(
                subscription=subscription,
                session_key=session_key,
                title=title,
                body=body,
                url=url,
                status='expired' if expired else 'failed',
                error=str(error),
            )


def dashboard(request):
    today = timezone.now().date()
    today_sales = Invoice.objects.filter(created_at__date=today).aggregate(
        total=Sum('total_amount'),
        count=Count('id')
    )
    today_profit = Invoice.objects.filter(created_at__date=today).aggregate(
        total=Sum('total_amount') - Sum('total_cost')
    )
    
    week_ago = today - timedelta(days=7)
    week_sales = Invoice.objects.filter(created_at__date__gte=week_ago).aggregate(
        total=Sum('total_amount'),
        count=Count('id')
    )
    
    month_ago = today - timedelta(days=30)
    month_sales = Invoice.objects.filter(created_at__date__gte=month_ago).aggregate(
        total=Sum('total_amount'),
        count=Count('id')
    )
    
    recent_invoices = Invoice.objects.all()[:10]
    low_stock_products = Product.objects.filter(stock_quantity__lt=10, is_active=True)
    
    context = {
        'today_sales': today_sales,
        'today_profit': today_profit,
        'week_sales': week_sales,
        'month_sales': month_sales,
        'recent_invoices': recent_invoices,
        'low_stock_products': low_stock_products,
    }
    return render(request, 'billing/dashboard.html', context)


def manage_items(request):
    products = Product.objects.all()
    invoice_settings = _invoice_settings()
    form = ProductForm(initial={
        'hsn_code': invoice_settings.default_hsn_code,
        'gst_rate': invoice_settings.default_gst_rate,
    })
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product added successfully!')
            return redirect('manage_items')
    return render(request, 'billing/manage_items.html', {
        'products': products,
        'form': form,
    })


def manage_categories(request):
    categories = ProductCategory.objects.annotate(product_count=Count('products'))
    form = ProductCategoryForm()
    if request.method == 'POST':
        form = ProductCategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category added successfully!')
            return redirect('manage_categories')
    return render(request, 'billing/manage_categories.html', {
        'categories': categories,
        'form': form,
    })


def edit_category(request, pk):
    category = get_object_or_404(ProductCategory, pk=pk)
    if request.method == 'POST':
        form = ProductCategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category updated successfully!')
            return redirect('manage_categories')
    else:
        form = ProductCategoryForm(instance=category)
    return render(request, 'billing/edit_category.html', {
        'category': category,
        'form': form,
    })


def delete_category(request, pk):
    category = get_object_or_404(ProductCategory, pk=pk)
    if request.method == 'POST':
        category.delete()
        messages.success(request, 'Category deleted. Products are now uncategorized.')
        return redirect('manage_categories')
    return render(request, 'billing/delete_category.html', {'category': category})


def edit_item(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product updated successfully!')
            return redirect('manage_items')
    else:
        form = ProductForm(instance=product)
    
    return render(request, 'billing/edit_item.html', {'form': form, 'product': product})


def delete_item(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        messages.success(request, 'Product deleted successfully!')
        return redirect('manage_items')
    return render(request, 'billing/delete_item.html', {'product': product})


def manage_customers(request):
    customers = Customer.objects.all()
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Customer added successfully!')
            return redirect('manage_customers')
    else:
        form = CustomerForm()
    
    return render(request, 'billing/manage_customers.html', {'customers': customers, 'form': form})


def edit_customer(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, 'Customer updated successfully!')
            return redirect('manage_customers')
    else:
        form = CustomerForm(instance=customer)
    
    return render(request, 'billing/edit_customer.html', {'form': form, 'customer': customer})


def delete_customer(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        customer.delete()
        messages.success(request, 'Customer deleted successfully!')
        return redirect('manage_customers')
    return render(request, 'billing/delete_customer.html', {'customer': customer})


def billing(request):
    products = Product.objects.filter(is_active=True).select_related('category')
    customers = Customer.objects.all()
    categories = ProductCategory.objects.filter(is_active=True)
    
    context = {
        'products': products,
        'customers': customers,
        'categories': categories,
    }
    return render(request, 'billing/billing.html', context)


def create_invoice(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request'}, status=405)

    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)

    customer_name = str(data.get('customer_name', '')).strip()
    customer_phone = str(data.get('customer_phone', '')).strip()
    customer_id = data.get('customer_id')
    items = data.get('items', [])
    if not customer_name:
        return JsonResponse({'success': False, 'error': 'Customer name is required'}, status=400)
    if not isinstance(items, list) or not items:
        return JsonResponse({'success': False, 'error': 'Please add items to the cart'}, status=400)

    try:
        normalized_items = []
        for item in items:
            quantity = int(item['quantity'])
            if quantity < 1:
                raise ValueError
            normalized_items.append({
                'product_id': int(item['product_id']),
                'quantity': quantity,
                'selling_price': Decimal(str(item['selling_price'])),
                'cost_price': Decimal(str(item['cost_price'])),
            })
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return JsonResponse({'success': False, 'error': 'Invalid sale item data'}, status=400)

    try:
        with transaction.atomic():
            products = {
                product.id: product
                for product in Product.objects.select_for_update().filter(
                    id__in=[item['product_id'] for item in normalized_items]
                )
            }

            for item in normalized_items:
                product = products.get(item['product_id'])
                if product is None:
                    return JsonResponse({'success': False, 'error': 'A selected product no longer exists'}, status=400)
                if not product.is_active:
                    return JsonResponse({'success': False, 'error': f'{product.name} is no longer available'}, status=400)
                if product.stock_quantity < item['quantity']:
                    return JsonResponse({
                        'success': False,
                        'error': f'Insufficient stock for {product.name}',
                    }, status=400)
                item['selling_price'] = product.selling_price
                item['cost_price'] = product.cost_price
                item['total'] = item['selling_price'] * item['quantity']

            customer = None
            customer_address = ''
            customer_gstin = ''
            customer_state_name = ''
            customer_state_code = ''
            if customer_id:
                try:
                    customer = Customer.objects.get(id=int(customer_id))
                except (Customer.DoesNotExist, TypeError, ValueError):
                    return JsonResponse({'success': False, 'error': 'Selected customer no longer exists'}, status=400)
                customer_name = customer.name
                customer_phone = customer.phone or ''
            elif customer_phone:
                customer, created = Customer.objects.get_or_create(
                    phone=customer_phone,
                    defaults={'name': customer_name}
                )
                if not created:
                    customer.name = customer_name
                    customer.save(update_fields=['name'])
            customer_address = customer.address or '' if customer else ''
            customer_gstin = customer.gstin or '' if customer else ''
            customer_state_name = customer.state_name or '' if customer else ''
            customer_state_code = customer.state_code or '' if customer else ''

            total_amount = sum((item['total'] for item in normalized_items), Decimal('0'))
            total_cost = sum(
                (item['cost_price'] * item['quantity'] for item in normalized_items),
                Decimal('0')
            )
            gst_total = sum(
                (item['total'] * products[item['product_id']].gst_rate / Decimal('100') for item in normalized_items),
                Decimal('0')
            )
            total_amount += gst_total

            existing_numbers = []
            for number in Invoice.objects.values_list('invoice_number', flat=True):
                candidate = str(number).strip().removeprefix('INV-')
                try:
                    existing_numbers.append(int(candidate))
                except ValueError:
                    continue
            invoice_num = max([1000, *existing_numbers]) + 1

            for _ in range(5):
                try:
                    with transaction.atomic():
                        invoice = Invoice.objects.create(
                            invoice_number=str(invoice_num),
                            customer=customer,
                            customer_name=customer_name,
                            customer_phone=customer_phone,
                            customer_address=customer_address,
                            customer_gstin=customer_gstin,
                            customer_state_name=customer_state_name,
                            customer_state_code=customer_state_code,
                            total_amount=total_amount,
                            total_cost=total_cost,
                            payment_mode=data.get('payment_mode', 'cash')
                        )
                    break
                except IntegrityError:
                    invoice_num += 1
            else:
                return JsonResponse({'success': False, 'error': 'Could not generate a unique invoice number'}, status=409)

            for item in normalized_items:
                product = products[item['product_id']]
                InvoiceItem.objects.create(
                    invoice=invoice,
                    product=product,
                    product_name=product.name,
                    quantity=item['quantity'],
                    selling_price=item['selling_price'],
                    cost_price=item['cost_price'],
                    total=item['total'],
                    hsn_code=product.hsn_code or '',
                    gst_rate=product.gst_rate
                )
                product.stock_quantity -= item['quantity']
                product.save(update_fields=['stock_quantity'])

        invoice_url = f'/invoices/{invoice.id}/'
        _send_push_notification(
            _session_key(request),
            'Sale completed',
            f'Invoice INV-{invoice.invoice_number} for ₹{invoice.total_amount} was created.',
            invoice_url,
        )
        return JsonResponse({'success': True, 'invoice_id': invoice.id})
    except IntegrityError:
        return JsonResponse({'success': False, 'error': 'Could not create invoice due to a data conflict'}, status=409)


def invoices(request):
    invoices_list = Invoice.objects.all()
    return render(request, 'billing/invoices.html', {'invoices': invoices_list})


def _invoice_tax_summary(invoice):
    items = list(invoice.items.all())
    taxable = sum((item.total for item in items), Decimal('0'))
    tax = sum((item.total * item.gst_rate / Decimal('100') for item in items), Decimal('0'))
    company_state = _invoice_settings().company_state_code.strip()
    customer_state = (invoice.customer_state_code or '').strip()
    interstate = bool(company_state and customer_state and company_state != customer_state)
    return {
        'items': items,
        'taxable': taxable,
        'cgst': Decimal('0') if interstate else tax / 2,
        'sgst': Decimal('0') if interstate else tax / 2,
        'igst': tax if interstate else Decimal('0'),
        'tax': tax,
        'grand_total': taxable + tax,
        'interstate': interstate,
    }


def _amount_to_words(amount):
    ones = ['', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine',
            'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen',
            'Seventeen', 'Eighteen', 'Nineteen']
    tens = ['', '', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty', 'Ninety']

    def words(number):
        if number < 20:
            return ones[number]
        if number < 100:
            return f'{tens[number // 10]} {ones[number % 10]}'.strip()
        if number < 1000:
            return f'{ones[number // 100]} Hundred {words(number % 100)}'.strip()
        if number < 100000:
            return f'{words(number // 1000)} Thousand {words(number % 1000)}'.strip()
        if number < 10000000:
            return f'{words(number // 100000)} Lakh {words(number % 100000)}'.strip()
        return f'{words(number // 10000000)} Crore {words(number % 10000000)}'.strip()

    rounded = amount.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    return f'{words(int(rounded))} Rupees Only'


def invoice_detail(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    invoice_settings = _invoice_settings()
    return render(request, 'billing/invoice_detail.html', {
        'invoice': invoice,
        'tax_summary': _invoice_tax_summary(invoice),
        'company': {
            'name': invoice_settings.company_name,
            'address': invoice_settings.company_address,
            'phone': invoice_settings.company_phone,
            'email': invoice_settings.company_email,
            'website': invoice_settings.company_website,
            'gstin': invoice_settings.company_gstin,
            'state_name': invoice_settings.company_state_name,
            'state_code': invoice_settings.company_state_code,
            'pan': invoice_settings.company_pan,
            'bank_name': invoice_settings.bank_name,
            'bank_account': invoice_settings.bank_account,
            'bank_branch_ifsc': invoice_settings.bank_branch_ifsc,
            'logo': invoice_settings.company_logo,
        },
        'invoice_settings': invoice_settings,
    })


def _render_invoice_pdf(invoice) -> bytes:
    tax_summary = _invoice_tax_summary(invoice)
    invoice_settings = _invoice_settings()

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=0.35 * inch,
        rightMargin=0.35 * inch,
        topMargin=0.35 * inch,
        bottomMargin=0.35 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = styles['Heading1']
    title_style.alignment = 1
    title_style.fontSize = 16
    title_style.leading = 19
    small_style = styles['Normal']
    small_style.fontSize = 8
    small_style.leading = 10
    bold_style = styles['Normal']
    bold_style.fontName = 'Helvetica-Bold'
    bold_style.fontSize = 8
    bold_style.leading = 10

    story = []
    if invoice_settings.company_logo:
        try:
            logo = ReportLabImage(
                invoice_settings.company_logo.path,
                width=0.65 * inch,
                height=0.65 * inch,
            )
            logo.hAlign = 'CENTER'
            story.append(logo)
        except OSError:
            pass
    story.append(Paragraph('TAX INVOICE', title_style))
    story.append(Spacer(1, 0.08 * inch))

    company_lines = [
        f'<b>{escape(invoice_settings.company_name)}</b>',
        escape(invoice_settings.company_address or 'Address not configured'),
        f'Phone: {escape(invoice_settings.company_phone)}',
        f'GSTIN / UIN: {escape(invoice_settings.company_gstin or "Not configured")}',
        f'State: {escape(invoice_settings.company_state_name or "Not configured")}'
        + (f' ({escape(invoice_settings.company_state_code)})' if invoice_settings.company_state_code else ''),
        f'Email: {escape(invoice_settings.company_email or "Not configured")}',
        f'Website: {escape(invoice_settings.company_website)}',
    ]
    invoice_lines = [
        f'<b>Invoice No.</b> {escape(invoice.invoice_number)}',
        f'<b>Dated</b> {invoice.created_at.strftime("%d-%b-%Y")}',
        f'<b>Mode / Terms of Payment</b> {escape(invoice_settings.default_payment_terms or invoice.get_payment_mode_display())}',
        f'<b>Supplier&apos;s Ref.</b> {escape(invoice_settings.default_supplier_reference or "-")}',
        f'<b>Other Reference(s)</b> {escape(invoice_settings.default_other_reference or "-")}',
        f'<b>Delivery Note</b> {escape(invoice_settings.default_delivery_note or "-")}',
        f'<b>Buyer&apos;s Order No.</b> {escape(invoice_settings.default_buyer_order_number or "-")}',
        f'<b>Order Date</b> {invoice_settings.default_buyer_order_date.strftime("%d-%b-%Y") if invoice_settings.default_buyer_order_date else "-"}',
    ]
    header_table = Table(
        [[Paragraph('<br/>'.join(company_lines), small_style),
          Paragraph('<br/>'.join(invoice_lines), small_style)]],
        colWidths=[3.65 * inch, 3.65 * inch],
    )
    header_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.75, colors.black),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(header_table)

    buyer_lines = [
        '<b>Buyer / Consignee</b>',
        escape(invoice.customer_name),
        escape(invoice.customer_address or 'Address not provided'),
        f'Phone: {escape(invoice.customer_phone or "-")}',
        f'GSTIN / UIN: {escape(invoice.customer_gstin or "Not provided")}',
        f'State: {escape(invoice.customer_state_name or "Not provided")}'
        + (f' ({escape(invoice.customer_state_code)})' if invoice.customer_state_code else ''),
        '<br/><b>Dispatch / Delivery Details</b>',
        f'Despatch Document: {escape(invoice_settings.default_despatch_document_number or "-")}',
        f'Delivery Note Date: {invoice_settings.default_delivery_note_date.strftime("%d-%b-%Y") if invoice_settings.default_delivery_note_date else "-"}',
        f'Dispatched Through: {escape(invoice_settings.default_dispatched_through or "-")}',
        f'Destination: {escape(invoice_settings.default_destination or "-")}',
    ]
    alternate_buyer_lines = [
        '<b>Buyer (if other than consignee)</b>',
        escape(invoice_settings.default_buyer_name or "-"),
        escape(invoice_settings.default_buyer_address or "-"),
        f'GSTIN / UIN: {escape(invoice_settings.default_buyer_gstin or "-")}',
        f'State: {escape(invoice_settings.default_buyer_state_name or "-")}'
        + (f' ({escape(invoice_settings.default_buyer_state_code)})' if invoice_settings.default_buyer_state_code else ''),
        '<br/><b>Terms &amp; Conditions</b>',
        escape(invoice_settings.default_terms_conditions),
        '<b>Note</b>',
        escape(invoice_settings.default_note or "-"),
    ]
    details_table = Table(
        [[Paragraph('<br/>'.join(buyer_lines), small_style),
          Paragraph('<br/>'.join(alternate_buyer_lines), small_style)]],
        colWidths=[3.65 * inch, 3.65 * inch],
    )
    details_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.75, colors.black),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(details_table)
    story.append(Spacer(1, 0.12 * inch))

    item_rows = [['Sl.', 'Description of Goods', 'HSN/SAC', 'GST %', 'Qty', 'Rate', 'Per', 'Amount']]
    for index, item in enumerate(tax_summary['items'], start=1):
        item_rows.append([
            str(index),
            escape(item.product_name),
            escape(item.hsn_code or '-'),
            f'{item.gst_rate:g}%',
            str(item.quantity),
            f'{item.selling_price:.2f}',
            invoice_settings.default_unit or 'Nos',
            f'{item.total:.2f}',
        ])
    item_table = Table(
        item_rows,
        colWidths=[0.3 * inch, 2.25 * inch, 0.72 * inch, 0.55 * inch,
                   0.45 * inch, 0.72 * inch, 0.48 * inch, 0.83 * inch],
        repeatRows=1,
    )
    item_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#19282F')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 7),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('ALIGN', (3, 1), (-1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(item_table)

    totals = [
        ['Taxable Amount / Subtotal', f'{tax_summary["taxable"]:.2f}'],
    ]
    if tax_summary['interstate']:
        totals.append(['Output IGST', f'{tax_summary["igst"]:.2f}'])
    else:
        totals.append(['Output CGST', f'{tax_summary["cgst"]:.2f}'])
        totals.append(['Output SGST', f'{tax_summary["sgst"]:.2f}'])
    totals.append(['GRAND TOTAL', f'{tax_summary["grand_total"]:.2f}'])
    totals_table = Table(totals, colWidths=[6.25 * inch, 1.05 * inch])
    totals_table.setStyle(TableStyle([
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (-1, -1), (-1, -1), 'Helvetica-Bold'),
        ('LINEABOVE', (0, -1), (-1, -1), 1, colors.black),
        ('GRID', (0, 0), (-1, -1), 0.25, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(totals_table)
    story.append(Spacer(1, 0.12 * inch))
    story.append(Paragraph(
        f'<b>Amount Chargeable (in words)</b><br/>{escape(_amount_to_words(tax_summary["grand_total"]))}',
        small_style,
    ))
    story.append(Spacer(1, 0.15 * inch))

    tax_rows = [['HSN/SAC', 'Taxable Value', 'Rate', 'Tax Amount']]
    grouped = {}
    for item in tax_summary['items']:
        key = (item.hsn_code or '-', item.gst_rate)
        grouped[key] = grouped.get(key, Decimal('0')) + item.total
    for (hsn, rate), taxable in grouped.items():
        tax = taxable * rate / Decimal('100')
        tax_rows.append([hsn, f'{taxable:.2f}', f'{rate:g}%', f'{tax:.2f}'])
    tax_rows.append(['Total', f'{tax_summary["taxable"]:.2f}', '-', f'{tax_summary["tax"]:.2f}'])
    tax_table = Table(tax_rows, colWidths=[1.5 * inch, 2 * inch, 1.5 * inch, 2.3 * inch], repeatRows=1)
    tax_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#19282F')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(tax_table)
    story.append(Spacer(1, 0.15 * inch))

    bank_lines = [
        '<b>Company&apos;s Bank Details</b>',
        f'Bank Name: {escape(invoice_settings.bank_name or "Not configured")}',
        f'A/c No.: {escape(invoice_settings.bank_account or "Not configured")}',
        f'Branch &amp; IFSC: {escape(invoice_settings.bank_branch_ifsc or "Not configured")}',
    ]
    declaration_lines = [
        '<b>Declaration</b>',
        escape(invoice_settings.default_declaration),
        f'Company PAN: {escape(invoice_settings.company_pan or "Not configured")}',
    ]
    footer_table = Table(
        [[Paragraph('<br/>'.join(declaration_lines), small_style),
          Paragraph('<br/>'.join(bank_lines), small_style)]],
        colWidths=[3.65 * inch, 3.65 * inch],
    )
    footer_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.75, colors.black),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(footer_table)
    story.append(Spacer(1, 0.12 * inch))
    story.append(Paragraph(
        f'<b>For {escape(invoice_settings.company_name)}</b><br/><br/><br/>Authorised Signatory',
        small_style,
    ))
    story.append(Paragraph(escape(invoice_settings.default_invoice_footer), small_style))

    doc.build(story)
    return buffer.getvalue()


def generate_pdf(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    response = HttpResponse(
        _render_invoice_pdf(invoice),
        content_type='application/pdf',
    )
    response['Content-Disposition'] = f'attachment; filename="INV-{invoice.invoice_number}.pdf"'
    return response


def send_whatsapp(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    phone = invoice.customer_phone
    
    # Remove any non-digit characters
    phone = ''.join(filter(str.isdigit, phone))
    
    # Add country code if not present
    if not phone.startswith('91'):
        phone = '91' + phone
    
    # Create WhatsApp message
    message = f"""*Thaatha Petti Kadai*
Invoice: INV-{invoice.invoice_number}
Date: {invoice.created_at.strftime('%Y-%m-%d')}

Items:"""
    
    for item in invoice.items.all():
        message += f"\n• {item.product_name} x{item.quantity} = ₹{item.total}"
    
    message += f"\n\n*Total: ₹{invoice.total_amount}*\nPayment: {invoice.get_payment_mode_display()}\n\nThank you for shopping with us!\nwww.thaathapettikadai.com"
    
    # Encode message for URL
    import urllib.parse
    encoded_message = urllib.parse.quote(message)
    
    whatsapp_url = f"https://wa.me/{phone}?text={encoded_message}"
    
    return JsonResponse({'success': True, 'whatsapp_url': whatsapp_url})


def reports(request):
    # Get date range from query params
    period = request.GET.get('period', 'monthly')
    
    if period == 'weekly':
        # Last 7 weeks
        start_date = timezone.now() - timedelta(weeks=7)
        invoices = Invoice.objects.filter(created_at__gte=start_date)
        invoices = invoices.annotate(period=TruncWeek('created_at'))
    elif period == 'yearly':
        # Last 5 years
        start_date = timezone.now() - timedelta(days=365*5)
        invoices = Invoice.objects.filter(created_at__gte=start_date)
        invoices = invoices.annotate(period=TruncYear('created_at'))
    else:  # monthly
        # Last 12 months
        start_date = timezone.now() - timedelta(days=365)
        invoices = Invoice.objects.filter(created_at__gte=start_date)
        invoices = invoices.annotate(period=TruncMonth('created_at'))
    
    # Aggregate data
    report_data = invoices.values('period').annotate(
        revenue=Sum('total_amount'),
        cost=Sum('total_cost'),
        profit=Sum('total_amount') - Sum('total_cost'),
        count=Count('id')
    ).order_by('period')
    
    # Prepare chart data
    labels = []
    revenue_data = []
    cost_data = []
    profit_data = []
    
    for data in report_data:
        if period == 'weekly':
            labels.append(data['period'].strftime('%Y-W%U'))
        elif period == 'yearly':
            labels.append(str(data['period'].year))
        else:
            labels.append(data['period'].strftime('%Y-%m'))
        
        revenue_data.append(float(data['revenue'] or 0))
        cost_data.append(float(data['cost'] or 0))
        profit_data.append(float(data['profit'] or 0))
    
    # Calculate totals
    total_revenue = sum(revenue_data)
    total_cost = sum(cost_data)
    total_profit = total_revenue - total_cost
    
    # Sales data for the selected date range (day / week / month / custom)
    rng = reporting.resolve_range(request.GET)
    summary = reporting.range_summary(rng)
    invoices = list(reporting.invoices_in_range(rng)[:500])
    sales_rows = [
        {
            'invoice': invoice,
            'item_count': len(items),
            'quantity': sum(item.quantity for item in items),
        }
        for invoice in invoices
        for items in [list(invoice.items.all())]
    ]

    context = {
        'period': period,
        'labels': json.dumps(labels),
        'revenue_data': json.dumps(revenue_data),
        'cost_data': json.dumps(cost_data),
        'profit_data': json.dumps(profit_data),
        'total_revenue': total_revenue,
        'total_cost': total_cost,
        'total_profit': total_profit,
        'range': rng,
        'range_choices': reporting.RANGE_CHOICES,
        'summary': summary,
        'sales_rows': sales_rows,
        'sales_truncated': summary['orders'] > len(sales_rows),
        'gdrive_configured': gdrive.is_configured(),
        'email_configured': mailer.is_configured(),
    }

    return render(request, 'billing/reports.html', context)


@require_http_methods(['GET'])
def export_sales_excel(request):
    """Download the sale data of the selected range as an .xlsx workbook."""
    rng = reporting.resolve_range(request.GET)
    summary = reporting.range_summary(rng)
    payload = reporting.build_sales_workbook(
        reporting.invoices_in_range(rng),
        rng,
        summary,
    )
    response = HttpResponse(
        payload,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="{reporting.sales_filename(rng)}"'
    return response


def _request_params(request) -> dict:
    """Accept a JSON body or a normal form POST."""
    if request.content_type and 'application/json' in request.content_type:
        try:
            params = json.loads(request.body or '{}')
        except json.JSONDecodeError:
            return None
        if not isinstance(params, dict):
            return None
        return params
    return request.POST


@require_http_methods(['POST'])
def gdrive_upload(request):
    """Zip the invoices + sale data of the selected range and upload to Drive."""
    params = _request_params(request)
    if params is None:
        return JsonResponse({'success': False, 'error': 'Invalid JSON body.'}, status=400)

    rng = reporting.resolve_range(params)

    if not gdrive.is_configured():
        return JsonResponse({
            'success': False,
            'error': (
                'Google Drive is not configured. Set GDRIVE_CREDENTIALS_FILE '
                '(and optionally GDRIVE_FOLDER_ID) in the .env file, then reload '
                'the web app.'
            ),
        }, status=503)

    invoices = list(reporting.invoices_in_range(rng))
    if not invoices:
        return JsonResponse({
            'success': False,
            'error': f'No invoices found for {rng["label"]} ({rng["window"]}).',
        }, status=400)

    zip_bytes, zip_name, _count = reporting.build_sales_zip(rng, _render_invoice_pdf)

    try:
        result = gdrive.upload_file(zip_bytes, zip_name, 'application/zip')
    except gdrive.GDriveNotConfigured as exc:
        return JsonResponse({'success': False, 'error': str(exc)}, status=503)
    except gdrive.GDriveError as exc:
        return JsonResponse({'success': False, 'error': str(exc)}, status=502)

    return JsonResponse({
        'success': True,
        'file_name': result['name'],
        'file_url': result['url'],
        'invoices': len(invoices),
        'range': rng['label'],
        'window': rng['window'],
    })


@require_http_methods(['POST'])
def email_sales_report(request):
    """E-mail the invoices + sale data of the selected range as a ZIP."""
    params = _request_params(request)
    if params is None:
        return JsonResponse({'success': False, 'error': 'Invalid JSON body.'}, status=400)

    rng = reporting.resolve_range(params)

    if not mailer.is_configured():
        return JsonResponse({
            'success': False,
            'error': (
                'E-mail delivery is not configured. Set SALES_REPORT_EMAIL and '
                'EMAIL_HOST_USER / EMAIL_HOST_PASSWORD in the .env file, then '
                'reload the web app.'
            ),
        }, status=503)

    invoices = list(reporting.invoices_in_range(rng))
    if not invoices:
        return JsonResponse({
            'success': False,
            'error': f'No invoices found for {rng["label"]} ({rng["window"]}).',
        }, status=400)

    zip_bytes, zip_name, count = reporting.build_sales_zip(rng, _render_invoice_pdf)

    try:
        recipient = mailer.send_package(zip_bytes, zip_name, rng, count)
    except mailer.MailNotConfigured as exc:
        return JsonResponse({'success': False, 'error': str(exc)}, status=503)
    except mailer.MailError as exc:
        return JsonResponse({'success': False, 'error': str(exc)}, status=502)

    return JsonResponse({
        'success': True,
        'recipient': recipient,
        'file_name': zip_name,
        'invoices': count,
        'range': rng['label'],
        'window': rng['window'],
    })
