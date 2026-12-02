# EventSphere – Event Management System
Python / Streamlit academic web application with SQLite, customer registration, password hashing, service catalogue, cost estimation, booking management, admin dashboard and CSV export.

## Streamlit Cloud
Upload app.py, requirements.txt, README.md and .gitignore to the root of a GitHub repository. On https://share.streamlit.io select the repository, main branch and app.py. In Advanced settings > Secrets enter `EMS_ADMIN_PASSWORD = "your-own-strong-password"`. Deploy. Admin email: admin@events.local. The admin account is created on first startup; changing the secret does not reset an existing account. Register a separate customer account to demonstrate booking. Do not commit secrets.

## Local run
Python 3.11 or 3.12 recommended.
```
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
For admin access locally, create .streamlit/secrets.toml with the same secret shown above.

## Demo workflow
Register customer, sign in, select event date and service packages, submit booking, sign out, sign in as admin, confirm booking, export CSV. Sign back in as customer to see status.

## Limitations
SQLite is local to the server; Streamlit Community Cloud storage is not durable across restarts/redeployments. Use an external database for production. Prices are sample INR amounts. No payment, email verification, availability checks, or real vendor integrations. Use fictional customer data. This is a web application, not the JavaFX desktop implementation. Inspired by the event-service workflow of https://github.com/HxnDev/Event-Management-System; independently written Python code.

## Existing repository migration
Reference fork: https://github.com/Arpitsuiwal/Event-Management-System . Keep the original Java files and license. Upload the four web files to the repository root, leaving the original Readme.md if desired (rename this README to WEB_SETUP.md to avoid confusion). Select app.py in Streamlit Cloud. Original locations, catering, decor vendors and studios are represented by illustrative service packages; this is a functional reimplementation, not a direct port of the original database or email integration.
