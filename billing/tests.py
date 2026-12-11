import json
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.test import Client, TestCase, override_settings
from pywebpush import WebPushException

from .models import InvoiceSettings, NotificationHistory, Product, ProductCategory, PushSubscription
from .views import _send_push_notification


class PwaAssetTests(TestCase):
    def test_manifest_and_icons_are_available(self):
        manifest_path = finders.find('manifest.json')
        self.assertIsNotNone(manifest_path)
        manifest = json.loads(Path(manifest_path).read_text(encoding='utf-8'))

        self.assertEqual(manifest['display'], 'standalone')
        self.assertEqual(manifest['start_url'], '/')
        self.assertEqual(
            {icon['sizes'] for icon in manifest['icons']},
            {'192x192', '512x512'},
        )
        for icon in manifest['icons']:
            self.assertTrue(Path(finders.find(icon['src'].removeprefix('/static/'))).is_file())

    def test_service_worker_and_offline_fallback(self):
        response = self.client.get('/sw.js')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/javascript')
        content = b''.join(response.streaming_content).decode('utf-8')
        self.assertIn("networkFirstPage", content)
        self.assertIn("cacheFirstStatic", content)
        self.assertIn("request.headers", content)

        offline_response = self.client.get('/offline/')
        self.assertEqual(offline_response.status_code, 200)
        self.assertContains(offline_response, 'You are offline')

    def test_base_template_links_pwa_assets(self):
        self.client.force_login(User.objects.create_user(username='pwa-user'))
        response = self.client.get('/')
        self.assertContains(response, 'rel="manifest"')
        self.assertContains(response, '/static/js/pwa.js')
        self.assertContains(response, 'id="pwaInstallButton"')


class LoginTests(TestCase):
    def test_web_pages_require_login(self):
        response = self.client.get('/categories/')
        self.assertRedirects(response, '/login/?next=/categories/')

    def test_superuser_can_login_to_the_web_app(self):
        user = User.objects.create_superuser(
            username='web-admin',
            email='web-admin@example.test',
            password='test-password',
        )

        response = self.client.post('/login/', {
            'username': user.username,
            'password': 'test-password',
        })

        self.assertRedirects(response, '/')
        self.assertTrue(self.client.get('/').wsgi_request.user.is_authenticated)


class ProductTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='product-user',
            password='test-password',
        )
        self.client.force_login(self.user)

    def test_item_can_be_added_from_manage_items_page(self):
        response = self.client.post('/items/', {
            'name': 'Test Item',
            'description': 'Test description',
            'category': '',
            'selling_price': '10.00',
            'cost_price': '5.00',
            'hsn_code': '1234',
            'gst_rate': '18.00',
            'stock_quantity': '10',
            'is_active': 'on',
        })

        self.assertRedirects(response, '/items/')
        product = Product.objects.get(name='Test Item')
        self.assertEqual(product.hsn_code, '1234')
        self.assertEqual(product.gst_rate, 18)


class PushSubscriptionTests(TestCase):
    def setUp(self):
        self.valid_subscription = {
            'endpoint': 'https://push.example.test/subscription/one',
            'keys': {
                'p256dh': 'public-key',
                'auth': 'auth-secret',
            },
        }

    def test_subscription_is_scoped_to_session(self):
        first_client = Client()
        status = first_client.get('/notifications/status/')
        self.assertEqual(status.status_code, 200)

        response = first_client.post(
            '/notifications/subscribe/',
            data=json.dumps(self.valid_subscription),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(PushSubscription.objects.get().active)

        second_client = Client()
        response = second_client.post(
            '/notifications/subscribe/',
            data=json.dumps(self.valid_subscription),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 409)

    def test_invalid_subscription_is_rejected(self):
        response = self.client.post(
            '/notifications/subscribe/',
            data=json.dumps({
                'endpoint': 'http://insecure.example.test',
                'keys': {'p256dh': 'public-key', 'auth': 'auth-secret'},
            }),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(PushSubscription.objects.exists())

    def test_subscription_endpoint_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.get('/')

        response = client.post(
            '/notifications/subscribe/',
            data=json.dumps(self.valid_subscription),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 403)

        csrf_token = client.cookies['csrftoken'].value
        response = client.post(
            '/notifications/subscribe/',
            data=json.dumps(self.valid_subscription),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(response.status_code, 200)

    def test_unsubscribe_only_changes_owned_subscription(self):
        client = Client()
        client.post(
            '/notifications/subscribe/',
            data=json.dumps(self.valid_subscription),
            content_type='application/json',
        )

        response = client.post(
            '/notifications/unsubscribe/',
            data=json.dumps({'endpoint': self.valid_subscription['endpoint']}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(PushSubscription.objects.get().active)

    @override_settings(
        PUSH_VAPID_PUBLIC_KEY='public-key',
        PUSH_VAPID_PRIVATE_KEY='private-key',
        PUSH_VAPID_SUBJECT='mailto:admin@example.test',
    )
    @patch('pywebpush.webpush')
    def test_successful_delivery_is_recorded(self, webpush):
        session_key = 'session-key'
        subscription = PushSubscription.objects.create(
            session_key=session_key,
            endpoint=self.valid_subscription['endpoint'],
            p256dh='public-key',
            auth='auth-secret',
        )

        _send_push_notification(session_key, 'Sale completed', 'Invoice created', '/invoices/1/')

        webpush.assert_called_once()
        history = NotificationHistory.objects.get()
        self.assertEqual(history.subscription, subscription)
        self.assertEqual(history.status, 'sent')

    @override_settings(
        PUSH_VAPID_PUBLIC_KEY='public-key',
        PUSH_VAPID_PRIVATE_KEY='private-key',
        PUSH_VAPID_SUBJECT='mailto:admin@example.test',
    )
    @patch('pywebpush.webpush')
    def test_expired_subscription_is_deactivated(self, webpush):
        response = type('Response', (), {'status_code': 410, 'text': 'Gone'})()
        webpush.side_effect = WebPushException('Subscription expired', response=response)
        subscription = PushSubscription.objects.create(
            session_key='session-key',
            endpoint=self.valid_subscription['endpoint'],
            p256dh='public-key',
            auth='auth-secret',
        )

        _send_push_notification('session-key', 'Sale completed', 'Invoice created')

        subscription.refresh_from_db()
        self.assertFalse(subscription.active)
        self.assertEqual(NotificationHistory.objects.get().status, 'expired')


class InvoiceSettingsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='invoice-admin',
            password='test-password',
        )

    def test_invoice_settings_requires_login(self):
        response = self.client.get('/invoice-settings/')
        self.assertRedirects(response, '/login/?next=/invoice-settings/')

    def test_invoice_settings_are_saved_as_single_record(self):
        self.client.force_login(self.user)
        response = self.client.post('/invoice-settings/', {
            'company_name': 'Sample GST Company',
            'company_address': '1 Market Road',
            'company_phone': '9999999999',
            'company_email': 'billing@example.test',
            'company_website': 'example.test',
            'company_gstin': '33ABCDE1234F1Z5',
            'company_state_name': 'Tamil Nadu',
            'company_state_code': '33',
            'company_pan': 'ABCDE1234F',
            'bank_name': 'Test Bank',
            'bank_account': '1234567890',
            'bank_branch_ifsc': 'TEST0001',
            'default_payment_terms': 'Credit',
            'default_delivery_note': 'Delivery note',
            'default_supplier_reference': 'Supplier ref',
            'default_other_reference': 'Other ref',
            'default_buyer_order_number': 'PO-1',
            'default_buyer_order_date': '2026-12-10',
            'default_terms_conditions': 'Terms',
            'default_note': 'Note',
            'default_declaration': 'Declaration',
            'default_invoice_footer': 'Computer generated',
            'default_hsn_code': '1234',
            'default_gst_rate': '18',
            'default_unit': 'Nos',
        })

        self.assertEqual(response.status_code, 302)
        settings = InvoiceSettings.get_settings()
        self.assertIsNotNone(settings)
        self.assertEqual(settings.pk, 1)
        self.assertEqual(settings.company_name, 'Sample GST Company')
        self.assertEqual(settings.company_gstin, '33ABCDE1234F1Z5')
        self.assertEqual(settings.default_gst_rate, 18)

        self.client.post('/invoice-settings/', {
            **{
                field.name: getattr(settings, field.name) or ''
                for field in InvoiceSettings._meta.fields
                if field.name not in {'id', 'company_logo', 'updated_at'}
            },
            'company_name': 'Updated Company',
        })
        self.assertEqual(InvoiceSettings.objects.count(), 1)
        self.assertEqual(InvoiceSettings.get_settings().company_name, 'Updated Company')


class ProductCategoryTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(
            username='category-user',
            password='test-password',
        )
        self.client.force_login(user)

    def test_category_is_assigned_to_product_and_shown_on_billing(self):
        category = ProductCategory.objects.create(name='Snacks')
        product = Product.objects.create(
            name='Murukku',
            category=category,
            selling_price='50',
            cost_price='30',
            stock_quantity=10,
        )

        response = self.client.get('/billing/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-category-filter="1"')
        self.assertContains(response, 'data-category="1"')
        self.assertContains(response, 'Murukku')
        self.assertEqual(product.category, category)

    def test_category_name_must_be_unique(self):
        ProductCategory.objects.create(name='Sweets')
        response = self.client.post('/categories/', {
            'name': 'Sweets',
            'description': 'Duplicate category',
            'is_active': 'on',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already exists')
        self.assertEqual(ProductCategory.objects.filter(name='Sweets').count(), 1)

    def test_category_can_be_updated_and_deleted_without_deleting_products(self):
        category = ProductCategory.objects.create(name='Snacks')
        product = Product.objects.create(
            name='Mixture',
            category=category,
            selling_price='40',
            cost_price='20',
            stock_quantity=5,
        )

        update_response = self.client.post(f'/categories/edit/{category.id}/', {
            'name': 'Savories',
            'description': 'Savory products',
            'is_active': 'on',
        })
        self.assertEqual(update_response.status_code, 302)
        category.refresh_from_db()
        self.assertEqual(category.name, 'Savories')

        delete_response = self.client.post(f'/categories/delete/{category.id}/')
        self.assertEqual(delete_response.status_code, 302)
        product.refresh_from_db()
        self.assertIsNone(product.category)
