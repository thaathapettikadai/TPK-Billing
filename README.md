# Thaatha Petti Kadai - Billing Software

A responsive billing software application for Web, Desktop, and Mobile built with Django. Features product management, quick POS-style billing, instant PDF bill downloads, WhatsApp bill sharing, and automated profit/loss financial reporting.

## Features

- **Dashboard**: Overview of daily sales, profit/loss metrics, and recent activity
- **Billing Page (POS)**: Interactive billing interface with click-to-add functionality
- **Invoices**: History of all generated bills with PDF download and WhatsApp sharing
- **Manage Customers**: Directory to view and manage customer details
- **Manage Items**: Interface to add, edit, and remove products
- **Financial Reports**: Detailed analytics with weekly, monthly, and yearly P&L charts

## Color Palette

| Color Role | Hex Code | Usage |
| :--- | :--- | :--- |
| Light Accent | `#D3ECA7` | Card highlights, active selection, profit badges |
| Primary Brand | `#A1B57D` | Buttons, borders, secondary headers |
| Alert Accent | `#B33030` | Delete actions, loss indicators, alerts |
| Dark Base | `#19282F` | Navigation, headings, text |

## Usage

### First Time Setup

1. **Add Products**: Navigate to the "Items" page and add your products with:
   - Product name
   - Description (optional)
   - Selling price
   - Cost price (for profit calculation)
   - Stock quantity
   - Active status

2. **Add Customers** (optional): Navigate to the "Customers" page to add customer details for quick billing.

### Creating a Bill

1. Go to the "Billing" page
2. Click on products to add them to the cart
3. Adjust quantities using + and - buttons
4. Enter customer name and phone number
5. Select payment mode (Cash, UPI, Card, Bank Transfer)
6. Click "Complete Sale" to generate the invoice

### Invoice Management

- View all invoices in the "Invoices" page
- Download PDF bills with branded header
- Share bills via WhatsApp directly to customer's phone
- View detailed invoice breakdown

### Financial Reports

- Navigate to "Reports" page
- Switch between Weekly, Monthly, and Yearly views
- View revenue, cost, and profit charts
- Track overall business performance

## Project Structure

```
TPK Billing Software/
├── manage.py                 # Django management script
├── requirements.txt          # Python dependencies
├── tpk_billing/             # Project settings
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── billing/                 # Main application
│   ├── __init__.py
│   ├── models.py           # Database models
│   ├── views.py            # View functions
│   ├── urls.py             # URL routing
│   ├── forms.py            # Form definitions
│   ├── admin.py            # Admin configuration
│   └── apps.py             # App configuration
├── templates/              # HTML templates
│   ├── base.html          # Base template
│   └── billing/           # App-specific templates
│       ├── dashboard.html
│       ├── billing.html
│       ├── invoices.html
│       ├── invoice_detail.html
│       ├── manage_items.html
│       ├── manage_customers.html
│       ├── reports.html
│       └── ...
└── media/                 # User-uploaded files (auto-created)
```

## Dependencies

- Django 5.0.1 - Web framework
- reportlab 4.1.0 - PDF generation
- weasyprint 60.2 - HTML to PDF conversion
- Pillow 10.2.0 - Image handling
- django-crispy-forms 2.1 - Form rendering
- crispy-bootstrap5 0.7 - Bootstrap 5 integration
- pywebpush 2.0.3 - Browser push notifications

## Progressive Web App

The application is installable from supported browsers and includes:

- A standalone web app manifest with 192px, 512px, maskable, and Apple touch icons.
- A root-scoped service worker with cache-first static assets and network-first page navigation.
- An offline fallback page and an online/offline status indicator.
- Android, Windows, and Safari installation support.
- Optional browser push notifications with session-scoped subscriptions and delivery history.

### PWA deployment requirements

1. Serve the application over HTTPS. Service workers and browser push require a secure origin.
2. Collect static files after deployment:
   ```bash
   python manage.py collectstatic --noinput
   ```
3. Ensure `/static/` maps to the collected `staticfiles` directory and `/sw.js` remains at the application root.
4. Generate VAPID keys for push notifications:
   ```bash
   python -m py_vapid --gen --applicationServerKey
   ```
   This creates `private_key.pem` and `public_key.pem`. Keep the private key outside source control.
5. Configure these environment variables:
   ```text
   PUSH_VAPID_PUBLIC_KEY=<public key output>
   PUSH_VAPID_PRIVATE_KEY=<path to private_key.pem>
   PUSH_VAPID_SUBJECT=mailto:admin@example.com
   ```
6. Reload the application and verify `/static/manifest.json`, `/sw.js`, `/offline/`, and the icons.

Push notifications are browser- and platform-dependent. The application requests permission only after the user selects **Enable Notifications**. No offline form synchronization is performed; unsaved operations remain client-side and are never reported as completed while offline.

## PythonAnywhere deployment

The project uses SQLite by default and does not require a separate database server.

1. Upload or clone the repository into `/home/YOUR_USERNAME/tpk-billing-software`.
2. Open a PythonAnywhere Bash console and create the virtual environment:
   ```bash
   cd ~/tpk-billing-software
   python3.10 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env`, replace `YOUR_USERNAME`, and set a long random `SECRET_KEY`.
4. Apply migrations and collect static files:
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py createsuperuser
   ```
5. In the PythonAnywhere **Web** tab, create a manual Django application using the virtual environment:
   ```text
   /home/YOUR_USERNAME/tpk-billing-software/venv
   ```
6. Set the source directory to:
   ```text
   /home/YOUR_USERNAME/tpk-billing-software
   ```
7. Replace the PythonAnywhere WSGI file with the contents of `pythonanywhere_wsgi.py`, then replace every `YOUR_USERNAME` placeholder.
8. Configure static and media mappings:
   ```text
   URL: /static/  Directory: /home/YOUR_USERNAME/tpk-billing-software/staticfiles
   URL: /media/   Directory: /home/YOUR_USERNAME/tpk-billing-software/media
   ```
9. Reload the web application. Verify `/`, `/static/manifest.json`, `/sw.js`, `/offline/`, `/admin/`, and `/invoice-settings/`.

For optional push notifications, generate VAPID keys and set `PUSH_VAPID_PUBLIC_KEY`, `PUSH_VAPID_PRIVATE_KEY`, and `PUSH_VAPID_SUBJECT` in `.env`. Keep the private key outside version control.

## Branding

All generated bills feature:
- **Brand Name**: Thaatha Petti Kadai
- **Website**: www.thaathapettikadai.com
- **Social**: @thaathapettikadai
- **Contact**: 9840265829

## License

This project is proprietary software for Thaatha Petti Kadai.

## Support

For issues or questions, contact the development team.
