# Meghalaya Tourism & Travels

## Run locally

Use Python 3.10+ from this directory:

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export ADMIN_PASSWORD_HASH="$(python -c 'from getpass import getpass; from werkzeug.security import generate_password_hash; print(generate_password_hash(getpass()))')"
flask --app app run
```

Open `http://127.0.0.1:5000`. Sign in at `/admin` with the password you chose. Default database: `travel.sqlite3`. Data persists across restarts. Enquiries appear in the dashboard; no email notifications are configured. WhatsApp opens after enquiry submission when the admin configures `whatsapp`; customers review and send messages themselves. No payments or instant confirmations are included.

## Before public launch

- Confirm rates, vehicle details, seasonal advice, itineraries and transfer availability. Add approved photos (HTTPS URLs, with permission and credits); placeholders are not photos of the locations or fleet. Sample rates are deliberately marked. The Wikimedia file pages linked on the site provide the bundled photos’ credits and licensing terms; review these before publishing. Bundled card photos are resized and converted to WebP.
- Set verified phone, WhatsApp, email and office address, plus optional social URLs under Business settings. For reviews add a `name`, `rating` and `description` only with the customer’s consent. For listing edits use the existing JSON as a template; prices are numeric rupee amounts and day stops are separated by `|`.
- Deploy behind an HTTPS reverse proxy, point your domain to the host, and set `HTTPS=1`, a persistent strong `SECRET_KEY`, a strong `ADMIN_PASSWORD_HASH` and `DATABASE` to a private writable persistent-volume path. Run `gunicorn --workers 2 --bind 0.0.0.0:8000 app:app`. Use a single application host for SQLite. Enforce HTTPS, restrict admin access or rate-limit sign-in and public submissions at the proxy, and schedule encrypted database backups and retention/deletion. Test end to end using your actual business number and host.
- Publish your privacy notice and contact details before collecting personal data. The Google Maps iframe and Google Fonts load third-party resources. Configure domain verification and submit the production domain to Search Console. Search rankings are not guaranteed. The current interface is English; translations are not included.
