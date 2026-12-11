(function () {
  'use strict';

  const installButton = document.getElementById('pwaInstallButton');
  const installPanel = document.getElementById('pwaInstallPanel');
  const installPanelClose = document.getElementById('pwaInstallPanelClose');
  const installPanelText = document.getElementById('pwaInstallPanelText');
  const networkStatus = document.getElementById('pwaNetworkStatus');
  const notificationButton = document.getElementById('pwaNotificationButton');
  let installPrompt;

  const isIos = /iphone|ipad|ipod/i.test(navigator.userAgent);
  const isStandalone = window.matchMedia('(display-mode: standalone)').matches
    || window.navigator.standalone === true;

  function hideInstallControls() {
    if (installButton) {
      installButton.hidden = true;
    }
    if (installPanel) {
      installPanel.hidden = true;
    }
  }

  function showIosInstructions() {
    if (!installPanel || !installPanelText) {
      return;
    }
    installPanelText.textContent = 'In Safari, tap Share, then choose Add to Home Screen.';
    installPanel.hidden = false;
  }

  if (isStandalone) {
    hideInstallControls();
  } else if (isIos) {
    if (installButton) {
      installButton.hidden = false;
      installButton.addEventListener('click', showIosInstructions);
    }
  }

  window.addEventListener('beforeinstallprompt', (event) => {
    event.preventDefault();
    installPrompt = event;
    if (installButton) {
      installButton.hidden = false;
    }
  });

  if (installButton) {
    installButton.addEventListener('click', async () => {
      if (!installPrompt) {
        return;
      }
      installPrompt.prompt();
      await installPrompt.userChoice;
      installPrompt = null;
      hideInstallControls();
    });
  }

  window.addEventListener('appinstalled', hideInstallControls);

  if (installPanelClose) {
    installPanelClose.addEventListener('click', () => {
      installPanel.hidden = true;
    });
  }

  function updateNetworkStatus() {
    if (!networkStatus) {
      return;
    }
    networkStatus.hidden = navigator.onLine;
    networkStatus.textContent = navigator.onLine
      ? ''
      : 'You are offline. Existing pages and static assets remain available.';
  }

  window.addEventListener('online', updateNetworkStatus);
  window.addEventListener('offline', updateNetworkStatus);
  updateNetworkStatus();

  function getCookie(name) {
    const match = document.cookie
      .split('; ')
      .find((row) => row.startsWith(`${name}=`));
    return match ? decodeURIComponent(match.split('=').slice(1).join('=')) : '';
  }

  function urlBase64ToUint8Array(base64String) {
    const padding = '='.repeat((4 - (base64String.length % 4)) % 4);
    const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
    const raw = window.atob(base64);
    return Uint8Array.from([...raw].map((character) => character.charCodeAt(0)));
  }

  async function postJson(url, payload) {
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCookie('csrftoken'),
      },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok || !result.success) {
      throw new Error(result.error || `Request failed with HTTP ${response.status}`);
    }
    return result;
  }

  async function refreshNotificationButton() {
    if (!notificationButton || !('serviceWorker' in navigator)
      || !('PushManager' in window) || !('Notification' in window)) {
      return;
    }

    try {
      const response = await fetch('/notifications/status/');
      const status = await response.json();
      if (!response.ok || !status.success || !status.configured) {
        return;
      }

      notificationButton.dataset.vapidPublicKey = status.vapid_public_key;
      notificationButton.dataset.subscribed = status.subscribed ? 'true' : 'false';
      notificationButton.hidden = false;
      notificationButton.innerHTML = status.subscribed
        ? '<i class="bi bi-bell-slash"></i> Disable Notifications'
        : '<i class="bi bi-bell"></i> Enable Notifications';
      notificationButton.disabled = Notification.permission === 'denied'
        && !status.subscribed;
      notificationButton.title = Notification.permission === 'denied'
        ? 'Notifications are blocked in browser settings.'
        : '';
    } catch (error) {
      console.error('Could not load notification status:', error);
    }
  }

  async function subscribeToNotifications() {
    const permission = await Notification.requestPermission();
    if (permission !== 'granted') {
      return;
    }

    const registration = await navigator.serviceWorker.ready;
    const publicKey = notificationButton.dataset.vapidPublicKey;
    const subscription = await registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(publicKey),
    });
    try {
      await postJson('/notifications/subscribe/', subscription.toJSON());
    } catch (error) {
      await subscription.unsubscribe();
      throw error;
    }
  }

  async function unsubscribeFromNotifications() {
    const registration = await navigator.serviceWorker.ready;
    const subscription = await registration.pushManager.getSubscription();
    if (!subscription) {
      return;
    }
    await postJson('/notifications/unsubscribe/', { endpoint: subscription.endpoint });
    await subscription.unsubscribe();
  }

  if (notificationButton) {
    notificationButton.addEventListener('click', async () => {
      notificationButton.disabled = true;
      try {
        if (notificationButton.dataset.subscribed === 'true') {
          await unsubscribeFromNotifications();
        } else {
          await subscribeToNotifications();
        }
        await refreshNotificationButton();
      } catch (error) {
        console.error('Notification preference update failed:', error);
        window.alert('Could not update notification preferences. Please try again.');
        notificationButton.disabled = false;
      }
    });
  }

  refreshNotificationButton();

  if ('serviceWorker' in navigator) {
    window.addEventListener('load', async () => {
      try {
        const registration = await navigator.serviceWorker.register('/sw.js', {
          scope: '/',
          updateViaCache: 'none',
        });
        registration.addEventListener('updatefound', () => {
          const worker = registration.installing;
          if (!worker) {
            return;
          }
          worker.addEventListener('statechange', () => {
            if (worker.state === 'installed' && navigator.serviceWorker.controller) {
              worker.postMessage({ type: 'SKIP_WAITING' });
            }
          });
        });
        navigator.serviceWorker.addEventListener('controllerchange', () => {
          window.location.reload();
        });
      } catch (error) {
        console.error('Service worker registration failed:', error);
      }
    });
  }
})();
