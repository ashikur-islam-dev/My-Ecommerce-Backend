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

## Setup on Windows (PowerShell)

Install Python 3.12, MySQL 8 and Git. In the MySQL command line, create the database (choose your own password):

```sql
CREATE DATABASE basic_ecommerce_db CHARACTER SET utf8mb4;
CREATE USER 'ecommerce_user'@'localhost' IDENTIFIED BY 'choose-a-password';
GRANT ALL PRIVILEGES ON basic_ecommerce_db.* TO 'ecommerce_user'@'localhost';
GRANT ALL PRIVILEGES ON test_basic_ecommerce_db.* TO 'ecommerce_user'@'localhost';
```

If `ecommerce_user` already exists, skip the `CREATE USER` line. Then, in the project folder:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
notepad .env
```

Put the printed key after `SECRET_KEY=` (inside single quotes) and your database password after `DB_PASSWORD=`.

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

- Swagger: http://127.0.0.1:8000/api/docs/
- Django admin: http://127.0.0.1:8000/admin/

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
