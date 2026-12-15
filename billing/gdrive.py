"""Google Drive upload helpers using a service account.

Configuration (environment / ``.env``):

``GDRIVE_CREDENTIALS_FILE``
    Absolute path to a Google service account JSON key file.
``GDRIVE_FOLDER_ID``
    Optional target folder. The folder must be shared with the service
    account e-mail (``...@....iam.gserviceaccount.com``) so it can write
    into it. When empty the file is created in the service account's
    own Drive root.
"""
from __future__ import annotations

from io import BytesIO

from django.conf import settings

SCOPES = ['https://www.googleapis.com/auth/drive.file']


class GDriveNotConfigured(Exception):
    """Raised when Drive integration is missing or misconfigured."""


class GDriveError(Exception):
    """Raised when the Drive API call itself fails."""


def is_configured() -> bool:
    path = getattr(settings, 'GDRIVE_CREDENTIALS_FILE', '')
    return bool(path)


def _service():
    credentials_path = getattr(settings, 'GDRIVE_CREDENTIALS_FILE', '')
    if not credentials_path:
        raise GDriveNotConfigured(
            'Google Drive is not configured. Set GDRIVE_CREDENTIALS_FILE '
            '(path to a service account JSON key) in your .env file.'
        )

    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError as exc:  # pragma: no cover - depends on deployment
        raise GDriveNotConfigured(
            'Google API client is not installed. Run: '
            'pip install google-api-python-client google-auth'
        ) from exc

    from pathlib import Path

    if not Path(credentials_path).expanduser().exists():
        raise GDriveNotConfigured(
            f'Service account key not found at {credentials_path}.'
        )

    try:
        credentials = service_account.Credentials.from_service_account_file(
            credentials_path,
            scopes=SCOPES,
        )
        return build('drive', 'v3', credentials=credentials, cache_discovery=False)
    except Exception as exc:
        raise GDriveError(f'Could not initialise Google Drive client: {exc}') from exc


def upload_file(data: bytes, filename: str, mime_type: str) -> dict:
    """Upload ``data`` to Drive and return id/name/url metadata."""
    try:
        from googleapiclient.http import MediaIoBaseUpload
    except ImportError as exc:  # pragma: no cover - depends on deployment
        raise GDriveNotConfigured(
            'Google API client is not installed. Run: '
            'pip install google-api-python-client google-auth'
        ) from exc

    service = _service()
    body = {'name': filename}
    folder_id = getattr(settings, 'GDRIVE_FOLDER_ID', '')
    if folder_id:
        body['parents'] = [folder_id]

    media = MediaIoBaseUpload(BytesIO(data), mimetype=mime_type, resumable=True)
    try:
        created = service.files().create(
            body=body,
            media_body=media,
            fields='id, name, webViewLink',
        ).execute()
    except Exception as exc:
        raise GDriveError(f'Google Drive upload failed: {exc}') from exc

    file_id = created.get('id')
    return {
        'id': file_id,
        'name': created.get('name', filename),
        'url': created.get('webViewLink')
        or f'https://drive.google.com/file/d/{file_id}/view',
    }
