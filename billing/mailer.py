"""Email the sales package (invoice PDFs + sales Excel) as a ZIP.

Configuration (environment / ``.env``):

``SALES_REPORT_EMAIL``
    Recipient address, e.g. ``you@gmail.com``. Leave empty to disable.
``EMAIL_HOST`` / ``EMAIL_PORT`` / ``EMAIL_HOST_USER`` /
``EMAIL_HOST_PASSWORD`` / ``EMAIL_USE_TLS``
    SMTP settings. For Gmail use ``smtp.gmail.com`` / ``587`` and an
    [App Password](https://myaccount.google.com/apppasswords) (requires
    2-step verification) as ``EMAIL_HOST_PASSWORD``.
"""
from __future__ import annotations

from django.conf import settings
from django.core.mail import EmailMessage


class MailNotConfigured(Exception):
    """Raised when the e-mail integration is missing or misconfigured."""


class MailError(Exception):
    """Raised when the SMTP send itself fails."""


def is_configured() -> bool:
    return bool(getattr(settings, 'SALES_REPORT_EMAIL', '')) and bool(
        getattr(settings, 'EMAIL_HOST_USER', '')
    )


def send_package(zip_bytes: bytes, zip_name: str, rng: dict, invoice_count: int) -> str:
    """E-mail the ZIP to ``SALES_REPORT_EMAIL``. Returns the recipient."""
    if not is_configured():
        raise MailNotConfigured(
            'E-mail delivery is not configured. Set SALES_REPORT_EMAIL and '
            'EMAIL_HOST_USER / EMAIL_HOST_PASSWORD in your .env file.'
        )

    recipient = settings.SALES_REPORT_EMAIL
    subject = f'TPK Sales {rng["label"]} ({rng["window"]}) - {invoice_count} invoice(s)'
    body = (
        f'Thaatha Petti Kadai sales package\n\n'
        f'Period: {rng["label"]} ({rng["window"]})\n'
        f'Invoices: {invoice_count}\n\n'
        f'Attached ZIP contains the sales Excel sheet and one PDF per invoice.'
    )

    message = EmailMessage(
        subject,
        body,
        getattr(settings, 'EMAIL_HOST_USER', '') or None,
        [recipient],
    )
    message.attach(zip_name, zip_bytes, 'application/zip')

    try:
        message.send(fail_silently=False)
    except Exception as exc:  # SMTP errors vary by backend
        raise MailError(f'Could not send the e-mail: {exc}') from exc

    return recipient
