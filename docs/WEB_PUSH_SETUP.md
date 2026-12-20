# Web Push setup

The order notification system uses browser Web Push with VAPID. It does not need Firebase.

## Generate keys

From the project root, after installing requirements, run:

```powershell
python scripts/generate_vapid_keys.py
```

Copy the three printed values into the Vercel project's Environment Variables:

- `VAPID_PUBLIC_KEY` — public key (safe to expose to browsers)
- `VAPID_PRIVATE_KEY` — secret; never commit or share it
- `VAPID_CLAIMS_SUB` — a real contact address in `mailto:you@example.com` format

Add them to Production and Preview as needed, then redeploy.

## Enable notifications

- Admin: sign in, open the dashboard, and select **Enable alerts** on every device that should receive new-order alerts.
- Rider: sign in to the rider dashboard and select **Enable delivery alerts** on the rider's device.
- Customer: open the order tracking link and select **Enable order notifications** for that order. A device can subscribe to more than one order.

The site must be served over HTTPS. The browser must be allowed to send notifications, and the device must be online. On iPhone/iPad, install the site to the Home Screen and enable notifications for the installed web app where supported.

## Sound behavior

Notifications are shown with sound enabled (not silent) and vibration hints where supported. The actual sound is selected by the browser/operating system's notification settings; the Web Push API does not let a website force a custom notification sound. Device silent/focus modes can suppress it.
