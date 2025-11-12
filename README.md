# MY SHOP APP

A small Flask-based shop management app with user and admin roles.

This README explains how to set up and run the app, how to create an admin user for testing, and what image assets to use and how to name them.

---

## Quick setup (Windows PowerShell)

1. Open PowerShell and activate your virtual environment:

```powershell
# from project root
.\venv\Scripts\Activate.ps1
```

2. Install dependencies (already present in `requirements.txt`):

```powershell
pip install -r requirements.txt
```

3. Create the database and run the app:

```powershell
python app.py
```

The app will run on http://127.0.0.1:5000 by default.

---

## Creating an initial admin user (quick script)

If you don't have an admin account yet, run this snippet from a Python REPL inside the project's virtualenv or create a small one-off script `create_admin.py` and run it.

Example (run in `python` REPL or save and run):

```python
from app import create_app
from models import db, User
from werkzeug.security import generate_password_hash

app = create_app()
with app.app_context():
    if not User.query.filter_by(email='admin@example.com').first():
        admin = User(email='admin@example.com', name='Admin', password=generate_password_hash('securepass'), role='admin')
        db.session.add(admin)
        db.session.commit()
        print('Admin created:', admin.email)
    else:
        print('Admin already exists')
```

Change the email and password to something secure before using in production.

---

## User flows / routes (high level)

- `/` — root; redirects to dashboard if logged in, otherwise to login.
- `/login` — login page (users and admins use this).
- `/register` — registration page (creates a `user` account by default).
- `/dashboard` — user dashboard (regular users).
- `/admin/dashboard` — admin dashboard (admins only).

Admin management pages (admin only):
- `/admin/users` — view users, edit, delete.
- `/admin/products` — admin product list (add/edit/delete via admin UI).

Product pages for general users:
- `/products` — list of products (viewable by logged-in users).

---

## Image assets: what to download, formats, sizes, and filenames

Where to put images:
- Use `static/images/` for project images. Create subfolders if desired, e.g. `static/images/products/`, `static/images/avatars/`, `static/images/ui/`.

Recommended formats and when to use them:
- SVG: icons, logo (if you have a vector version). Small file, scales cleanly for different screen sizes.
- PNG: product photos with transparency or sharp edges; good for web use when you need lossless.
- JPG / JPEG: product photos or photos with lots of colors/gradients where smaller file size is desirable.
- WebP (optional): best size/quality for images if you want modern optimization; ensure browser support for your target audience.

Recommended sizes (general guidelines):
- Logo: 200x60 px (keep a larger source SVG if possible). Save as `logo.svg` or `logo.png`.
- Header/hero: 1200x400 px (if used on landing pages).
- Product thumbnails: 400x400 px (square) — good for grid views.
- Product detail images: 1200x1200 px or higher (use responsive `srcset` in templates to serve smaller sizes on mobile).
- Avatars: 128x128 px or 256x256 px.

Suggested filenames (lowercase, hyphen-separated):
- Project/logo: `logo.svg` or `logo.png`
- Default product placeholder: `product-placeholder.png`
- Product images: `product-<id>-<slug>.jpg` or `product-<sku>.jpg` (example: `product-23-blue-sneakers.jpg`)
- User avatars: `avatar-<userid>.png` (example: `avatar-12.png`)
- Category images: `category-<name>.jpg` (example: `category-electronics.jpg`)
- UI icons (if local): `icon-logout.svg`, `icon-edit.svg`, `icon-delete.svg`

Why this naming:
- Lowercase and hyphens avoid case-sensitivity and URL issues on some servers.
- Including an ID or SKU ensures uniqueness and makes it easy to correlate files with DB records.

How to reference images in templates:

Use Flask's `url_for` helper. Example for a product image saved as `static/images/products/product-23.jpg`:

```jinja
<img src="{{ url_for('static', filename='images/products/product-23.jpg') }}" alt="Product">
```

If you store user-uploaded images with their DB record filename, keep the filename in the DB and use `url_for('static', filename='images/products/'+product.image_filename)`.

Serving user uploads in production:
- For simple apps you may store uploads in a `static/uploads` folder and serve them via the web server.
- For production use consider storing uploads in cloud storage (S3, Azure Blob, etc.) and storing the URL in the DB.

---

## Security & production notes

- Never use the example admin password in production. Use a strong, randomly generated password and consider preventing registration of admin accounts via the public `register` endpoint.
- Use HTTPS in production and configure `SECRET_KEY` in `config.py` or environment variables.
- Consider restricting the admin UI further (IP allow lists, 2FA).
- For file uploads, validate file type and size and sanitize filenames to avoid path traversal.

---

## Next steps and optional improvements

- Add image upload support (admin product add/edit forms) and automatic resizing.
- Add pagination for product lists.
- Add a `manage.py` or CLI helpers to create admin accounts, run migrations, or seed demo data.
- Add unit/integration tests for authentication and admin flows.

---

If you want, I can:
- Add an admin nav link to the base nav (I already added a Manage Users link — I can also add Manage Products link there).
- Add a simple `create_admin.py` script in the repo so you (or other maintainers) can run it easily.
- Implement image upload handling on the product add/edit pages and store filenames in the DB.

Tell me which of those you'd like next and I will implement it and update the todo list accordingly.
