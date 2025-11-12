from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json
from functools import wraps

# Initialize extensions
# Use the single SQLAlchemy instance declared in `models.py` to avoid multiple instances
from models import db
login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.config.from_object('config.Config')

    # Initialize extensions with app
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'login'

    # Import models
    from models import User, Product, Customer, Order, OrderItem, Inventory

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Authentication Routes
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            # Send admins to the admin dashboard, regular users to their dashboard
            if getattr(current_user, 'role', 'user') == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        return redirect(url_for('login'))

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            if getattr(current_user, 'role', 'user') == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
            
        if request.method == 'POST':
            # role choice from the login form: 'user' or 'admin'
            login_as = request.form.get('login_as', 'user')
            email = request.form.get('email')
            password = request.form.get('password')
            user = User.query.filter_by(email=email).first()

            if not user:
                # Show explicit not-found message
                flash(f"{login_as.capitalize()} account does not exist.", 'error')
            else:
                if not check_password_hash(user.password, password):
                    flash('Invalid password', 'error')
                else:
                    # Enforce selected login type matches user's role
                    if login_as == 'admin' and user.role != 'admin':
                        flash('This account is not an admin account. Choose User or use an admin account.', 'error')
                    elif login_as == 'user' and user.role != 'user':
                        flash('This account is not a regular user account. Choose Admin or use a user account.', 'error')
                    else:
                        login_user(user)
                        next_page = request.args.get('next')
                        if next_page:
                            return redirect(next_page)
                        return redirect(url_for('admin_dashboard')) if user.role == 'admin' else redirect(url_for('dashboard'))
        
        return render_template('auth/login.html')

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        from forms import RegisterForm
        form = RegisterForm()

        if form.validate_on_submit():
            email = form.email.data
            password = form.password.data
            name = form.name.data
            role = form.role.data or 'user'

            if User.query.filter_by(email=email).first():
                flash('Email already registered', 'error')
                return redirect(url_for('register'))

            hashed_password = generate_password_hash(password)
            new_user = User(email=email, password=hashed_password, name=name, role=role)
            db.session.add(new_user)
            db.session.commit()

            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))

        return render_template('auth/register.html', form=form)

    # Admin helper decorator
    def admin_required(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('login'))
            if getattr(current_user, 'role', 'user') != 'admin':
                flash('You do not have permission to access this page.', 'error')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated_function

    # Admin dashboard and user management
    @app.route('/admin/dashboard')
    @login_required
    @admin_required
    def admin_dashboard():
        total_users = User.query.count()
        total_products = Product.query.count()
        total_orders = Order.query.count()
        return render_template('admin/dashboard.html', total_users=total_users, total_products=total_products, total_orders=total_orders)

    @app.route('/admin/users')
    @login_required
    @admin_required
    def admin_users():
        users = User.query.order_by(User.created_at.desc()).all()
        return render_template('admin/users/index.html', users=users)

    @app.route('/admin/users/add', methods=['GET', 'POST'])
    @login_required
    @admin_required
    def admin_add_user():
        if request.method == 'POST':
            name = request.form.get('name')
            email = request.form.get('email')
            password = request.form.get('password')
            role = request.form.get('role', 'user')

            if User.query.filter_by(email=email).first():
                flash('Email already registered', 'error')
                return redirect(url_for('admin_add_user'))

            hashed_password = generate_password_hash(password)
            new_user = User(email=email, password=hashed_password, name=name, role=role)
            db.session.add(new_user)
            db.session.commit()
            flash('User created successfully', 'success')
            return redirect(url_for('admin_users'))

        return render_template('admin/users/add.html')

    @app.route('/admin/users/edit/<int:id>', methods=['GET', 'POST'])
    @login_required
    @admin_required
    def admin_edit_user(id):
        user = User.query.get_or_404(id)
        if request.method == 'POST':
            user.name = request.form.get('name')
            user.email = request.form.get('email')
            role = request.form.get('role', 'user')
            user.role = role
            password = request.form.get('password')
            if password:
                user.password = generate_password_hash(password)
            db.session.commit()
            flash('User updated successfully', 'success')
            return redirect(url_for('admin_users'))

        return render_template('admin/users/edit.html', user=user)

    @app.route('/admin/users/delete/<int:id>')
    @login_required
    @admin_required
    def admin_delete_user(id):
        user = User.query.get_or_404(id)
        # Prevent deleting self
        if user.id == current_user.id:
            flash('You cannot delete your own account while logged in.', 'error')
            return redirect(url_for('admin_users'))
        db.session.delete(user)
        db.session.commit()
        flash('User deleted successfully', 'success')
        return redirect(url_for('admin_users'))

    # Admin product management
    @app.route('/admin/products')
    @login_required
    @admin_required
    def admin_products():
        products = Product.query.order_by(Product.created_at.desc()).all()
        return render_template('admin/products/index.html', products=products)

    @app.route('/admin/products/add', methods=['GET', 'POST'])
    @login_required
    @admin_required
    def admin_add_product():
        if request.method == 'POST':
            name = request.form.get('name')
            description = request.form.get('description')
            try:
                price = float(request.form.get('price') or 0)
            except ValueError:
                price = 0.0
            try:
                quantity = int(request.form.get('quantity') or 0)
            except ValueError:
                quantity = 0
            category = request.form.get('category')
            try:
                low_stock_threshold = int(request.form.get('low_stock_threshold') or 10)
            except ValueError:
                low_stock_threshold = 10

            new_product = Product(
                name=name,
                description=description,
                price=price,
                quantity=quantity,
                category=category,
                low_stock_threshold=low_stock_threshold
            )
            db.session.add(new_product)
            db.session.commit()
            flash('Product created successfully', 'success')
            return redirect(url_for('admin_products'))

        return render_template('admin/products/add.html')

    @app.route('/admin/products/edit/<int:id>', methods=['GET', 'POST'])
    @login_required
    @admin_required
    def admin_edit_product(id):
        product = Product.query.get_or_404(id)
        if request.method == 'POST':
            product.name = request.form.get('name')
            product.description = request.form.get('description')
            try:
                product.price = float(request.form.get('price') or product.price)
            except ValueError:
                pass
            try:
                product.quantity = int(request.form.get('quantity') or product.quantity)
            except ValueError:
                pass
            product.category = request.form.get('category')
            try:
                product.low_stock_threshold = int(request.form.get('low_stock_threshold') or product.low_stock_threshold)
            except ValueError:
                pass
            db.session.commit()
            flash('Product updated successfully', 'success')
            return redirect(url_for('admin_products'))

        return render_template('admin/products/edit.html', product=product)

    @app.route('/admin/products/delete/<int:id>')
    @login_required
    @admin_required
    def admin_delete_product(id):
        product = Product.query.get_or_404(id)
        db.session.delete(product)
        db.session.commit()
        flash('Product deleted successfully', 'success')
        return redirect(url_for('admin_products'))

    @app.route('/logout')
    @login_required
    def logout():
        logout_user()
        return redirect(url_for('login'))

    # Dashboard
    @app.route('/dashboard')
    @login_required
    def dashboard():
        # Get dashboard statistics
        total_products = Product.query.count()
        total_customers = Customer.query.count()
        total_orders = Order.query.count()
        
        # Recent orders
        recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
        
        # Low stock products
        low_stock_products = Product.query.filter(Product.quantity <= Product.low_stock_threshold).all()
        
        return render_template('dashboard/index.html',
                             total_products=total_products,
                             total_customers=total_customers,
                             total_orders=total_orders,
                             recent_orders=recent_orders,
                             low_stock_products=low_stock_products)

    # Product Management
    @app.route('/products')
    @login_required
    def products():
        all_products = Product.query.all()
        return render_template('products/index.html', products=all_products)

    @app.route('/products/add', methods=['GET', 'POST'])
    @login_required
    @admin_required
    def add_product():
        if request.method == 'POST':
            name = request.form.get('name')
            description = request.form.get('description')
            price = float(request.form.get('price'))
            quantity = int(request.form.get('quantity'))
            category = request.form.get('category')
            low_stock_threshold = int(request.form.get('low_stock_threshold', 10))
            
            new_product = Product(
                name=name,
                description=description,
                price=price,
                quantity=quantity,
                category=category,
                low_stock_threshold=low_stock_threshold
            )
            
            db.session.add(new_product)
            db.session.commit()
            
            flash('Product added successfully!', 'success')
            return redirect(url_for('products'))
        
        return render_template('products/add.html')

    @app.route('/products/edit/<int:id>', methods=['GET', 'POST'])
    @login_required
    @admin_required
    def edit_product(id):
        product = Product.query.get_or_404(id)
        
        if request.method == 'POST':
            product.name = request.form.get('name')
            product.description = request.form.get('description')
            product.price = float(request.form.get('price'))
            product.quantity = int(request.form.get('quantity'))
            product.category = request.form.get('category')
            product.low_stock_threshold = int(request.form.get('low_stock_threshold'))
            
            db.session.commit()
            flash('Product updated successfully!', 'success')
            return redirect(url_for('products'))
        
        return render_template('products/edit.html', product=product)

    @app.route('/products/delete/<int:id>')
    @login_required
    @admin_required
    def delete_product(id):
        product = Product.query.get_or_404(id)
        db.session.delete(product)
        db.session.commit()
        flash('Product deleted successfully!', 'success')
        return redirect(url_for('products'))

    # Inventory Management
    @app.route('/inventory')
    @login_required
    def inventory():
        inventory_items = Product.query.all()
        return render_template('inventory/index.html', inventory_items=inventory_items)

    @app.route('/api/inventory/update', methods=['POST'])
    @login_required
    def update_inventory():
        data = request.get_json()
        product_id = data.get('product_id')
        new_quantity = data.get('quantity')
        
        product = Product.query.get(product_id)
        if product:
            product.quantity = new_quantity
            db.session.commit()
            return jsonify({'success': True, 'message': 'Inventory updated successfully'})
        
        return jsonify({'success': False, 'message': 'Product not found'})

    # Customer Management
    @app.route('/customers')
    @login_required
    def customers():
        all_customers = Customer.query.all()
        return render_template('customers/index.html', customers=all_customers)

    @app.route('/customers/add', methods=['GET', 'POST'])
    @login_required
    def add_customer():
        if request.method == 'POST':
            name = request.form.get('name')
            email = request.form.get('email')
            phone = request.form.get('phone')
            address = request.form.get('address')
            
            new_customer = Customer(
                name=name,
                email=email,
                phone=phone,
                address=address
            )
            
            db.session.add(new_customer)
            db.session.commit()
            
            flash('Customer added successfully!', 'success')
            return redirect(url_for('customers'))
        
        return render_template('customers/add.html')

    @app.route('/customers/edit/<int:id>', methods=['GET', 'POST'])
    @login_required
    def edit_customer(id):
        customer = Customer.query.get_or_404(id)
        
        if request.method == 'POST':
            customer.name = request.form.get('name')
            customer.email = request.form.get('email')
            customer.phone = request.form.get('phone')
            customer.address = request.form.get('address')
            
            db.session.commit()
            flash('Customer updated successfully!', 'success')
            return redirect(url_for('customers'))
        
        return render_template('customers/edit.html', customer=customer)

    @app.route('/customers/delete/<int:id>')
    @login_required
    def delete_customer(id):
        customer = Customer.query.get_or_404(id)
        db.session.delete(customer)
        db.session.commit()
        flash('Customer deleted successfully!', 'success')
        return redirect(url_for('customers'))

    # Order Management
    @app.route('/orders')
    @login_required
    def orders():
        all_orders = Order.query.order_by(Order.created_at.desc()).all()
        return render_template('orders/index.html', orders=all_orders)

    @app.route('/orders/create', methods=['GET', 'POST'])
    @login_required
    def create_order():
        if request.method == 'POST':
            customer_id = request.form.get('customer_id')
            order_items = json.loads(request.form.get('order_items'))
            
            # Calculate total
            total = sum(item['price'] * item['quantity'] for item in order_items)
            
            new_order = Order(
                customer_id=customer_id,
                total=total,
                status='pending'
            )
            
            db.session.add(new_order)
            db.session.flush()  # Get the order ID
            
            # Add order items
            for item in order_items:
                order_item = OrderItem(
                    order_id=new_order.id,
                    product_id=item['product_id'],
                    quantity=item['quantity'],
                    price=item['price']
                )
                db.session.add(order_item)
                
                # Update inventory
                product = Product.query.get(item['product_id'])
                if product:
                    product.quantity -= item['quantity']
            
            db.session.commit()
            flash('Order created successfully!', 'success')
            return redirect(url_for('orders'))
        
        customers = Customer.query.all()
        products = Product.query.all()
        return render_template('orders/create.html', customers=customers, products=products)

    @app.route('/orders/<int:id>')
    @login_required
    def view_order(id):
        order = Order.query.get_or_404(id)
        return render_template('orders/view.html', order=order)

    @app.route('/orders/update_status/<int:id>', methods=['POST'])
    @login_required
    def update_order_status(id):
        order = Order.query.get_or_404(id)
        new_status = request.form.get('status')
        order.status = new_status
        db.session.commit()
        flash('Order status updated successfully!', 'success')
        return redirect(url_for('view_order', id=id))

    @app.route('/orders/delete/<int:id>')
    @login_required
    def delete_order(id):
        order = Order.query.get_or_404(id)
        
        # Restore inventory
        for item in order.items:
            product = Product.query.get(item.product_id)
            if product:
                product.quantity += item.quantity
        
        db.session.delete(order)
        db.session.commit()
        flash('Order deleted successfully!', 'success')
        return redirect(url_for('orders'))

    return app

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        db.create_all()
    app.run(debug=True)