# Basic E-commerce Backend

A beginner-friendly e-commerce REST API built with Django, Django REST Framework and MySQL.
বাংলায় ব্যাখ্যা: [EXPLANATION_BN.md](EXPLANATION_BN.md)

## Features

- User registration and login (with email)
- JWT authentication
- Category CRUD and product CRUD (admin writes, everyone reads)
- Product image upload
- Shopping cart
- Order management with stock handling
- Django admin
- Swagger API documentation

## Project structure

```
config/            settings and main URLs
apps/accounts/     user model, register, login
apps/products/     categories, products, images
apps/cart/         shopping cart
apps/orders/       orders (business rules are in services.py)
```

## Run locally on Windows

Install Python 3.11 and Git. The project was tested with Python 3.11.5. From the project folder in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
notepad .env
```

Paste the generated key after `SECRET_KEY=` in `.env`. The example config uses SQLite locally, so no database server is needed. `.env` is ignored by Git and must not be committed.

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py test
python manage.py runserver
```

- Swagger: http://127.0.0.1:8000/api/docs/
- Django admin: http://127.0.0.1:8000/admin/

MySQL remains supported: configure the MySQL values in `.env` and set `DB_ENGINE=mysql`. When `DATABASE_URL` is set, it takes precedence over `DB_ENGINE`.

## Deploy to Render

The root [`render.yaml`](render.yaml) is a Render Blueprint for a mentor/demo deployment. It provisions a web service and PostgreSQL database, installs requirements, collects static files, runs migrations, and starts Django with Gunicorn. WhiteNoise serves collected static files.

1. Push this project to GitHub when you are ready to publish the deployment configuration.
2. In Render, choose **New → Blueprint**, connect the GitHub repository, and apply the Blueprint.
3. Render generates `SECRET_KEY` and injects the PostgreSQL `DATABASE_URL`. Do not copy real credentials into `render.yaml`, `.env.example`, or Git.
4. Once the service is live, open `https://<your-service>.onrender.com/api/docs/`. The service hostname is added to `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` automatically. For a custom domain, set comma-separated `ALLOWED_HOSTS` and scheme-qualified `CSRF_TRUSTED_ORIGINS` in Render's environment settings.
5. Create an admin user from the Render Shell on a plan that supports shell access:

   ```shell
   python manage.py createsuperuser
   ```

The Blueprint uses Render's free plans for a low-cost demo, not a production store. Free web services can sleep and have ephemeral local files; uploaded product images can disappear after restarts, deploys, or sleep. The current project also only serves media files through Django's development-only media route, so production image URLs need a production media-storage/serving setup. Free Render PostgreSQL databases expire after 30 days. Use paid resources and persistent or external storage for durable production data and uploaded images.

## API list

| Method | URL | Who | Purpose |
|---|---|---|---|
| POST | `/api/auth/register/` | anyone | create account |
| POST | `/api/auth/login/` | anyone | get tokens |
| POST | `/api/auth/token/refresh/` | anyone with refresh token | new access token |
| GET | `/api/categories/`, `/api/categories/{id}/` | anyone | read |
| POST, PUT, PATCH, DELETE | `/api/categories/`, `/api/categories/{id}/` | admin | manage |
| GET | `/api/products/`, `/api/products/{id}/` | anyone | read |
| POST, PUT, PATCH, DELETE | `/api/products/`, `/api/products/{id}/` | admin | manage |
| POST | `/api/products/{id}/images/` | admin | upload image (max 2 MB) |
| DELETE | `/api/products/{id}/images/{image_id}/` | admin | delete image |
| GET | `/api/cart/` | user | view cart |
| POST | `/api/cart/items/` | user | add product |
| PATCH, DELETE | `/api/cart/items/{id}/` | user | change quantity, remove |
| POST | `/api/orders/` | user | order everything in the cart |
| GET | `/api/orders/`, `/api/orders/{id}/` | user (own), admin (all) | read |
| POST | `/api/orders/{id}/cancel/` | owner (pending only), admin | cancel |
| PATCH | `/api/orders/{id}/status/` | admin | confirm, ship, deliver, cancel |

Order flow: `pending → confirmed → shipped → delivered`. Pending and confirmed orders can be cancelled.

## Test in Swagger

1. Login with your superuser at `/api/auth/login/`, copy `access`, click **Authorize** and paste it.
2. Create a category, then a product using its id. Upload an image.
3. Click Authorize → Logout. Register a customer, log in, and Authorize with that token.
4. Add the product to the cart, then `POST /api/orders/` with `phone` and `address`.
5. Authorize as the admin again and change the order status.

## Automated tests

```powershell
python manage.py test
```

## Limitations

This is a learning project: no online payment (orders are handled like cash on delivery), search,
pagination, logout endpoint or rate limiting. It is set up to run on your own computer, not on a public server.
