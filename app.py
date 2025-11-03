from flask import Flask, render_template, request, redirect, session, flash, url_for
import mysql.connector

app = Flask(__name__)
app.secret_key = "replace_this_with_a_random_secret"

# MySQL connection (XAMPP defaults)
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",  # set your MySQL root password if you have one
    database="ecommerce_db"
)
cursor = db.cursor(dictionary=True)


# ---------------- Helper Functions ----------------
def get_all_products():
    cursor.execute("SELECT * FROM products")
    return cursor.fetchall()

def get_product_by_id(pid):
    cursor.execute("SELECT * FROM products WHERE id=%s", (pid,))
    return cursor.fetchone()


# ---------------- Home ----------------
@app.route('/')
def home():
    if 'user' not in session:
        flash("Please log in to access the site.")
        return redirect(url_for('login'))
    return render_template('index.html', user=session['user'])


# ---------------- Login ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip()
        password = request.form['password'].strip()

        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()

        # ✅ Direct plain-text password check
        if user and user['password'] == password:
            session['user'] = {
                "id": user['id'],
                "name": user['name'],
                "email": user['email']
            }

            if 'cart' not in session:
                session['cart'] = []

            flash(f"Welcome back, {user['name']}!")
            return redirect(url_for('home'))
        else:
            flash("Invalid email or password. Please try again.")
            return redirect(url_for('login'))

    return render_template('login.html')


# ---------------- Register ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip()
        password = request.form['password'].strip()

        if not name or not email or not password:
            flash("Please fill in all fields.")
            return redirect(url_for('register'))

        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        if cursor.fetchone():
            flash("Email already registered. Please log in.")
            return redirect(url_for('login'))

        # ✅ store plain password
        cursor.execute("INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
                       (name, email, password))
        db.commit()

        flash("Registration successful. Please log in.")
        return redirect(url_for('login'))

    return render_template('register.html')


# ---------------- Products ----------------
@app.route('/products')
def products():
    if 'user' not in session:
        flash("Please log in to view products.")
        return redirect(url_for('login'))

    products = get_all_products()
    return render_template('products.html', products=products)


# ---------------- Add to Cart ----------------
@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):
    if 'user' not in session:
        flash("Please log in first.")
        return redirect(url_for('login'))

    product = get_product_by_id(product_id)
    if not product:
        flash("Product not found.")
        return redirect(url_for('products'))

    cart = session.get('cart', [])
    found = False

    for item in cart:
        if item['id'] == product['id']:
            item['qty'] += 1
            found = True
            break

    if not found:
        cart.append({
            "id": product['id'],
            "name": product['name'],
            "price": float(product['price']),
            "image": product.get('image', ''),
            "qty": 1
        })

    session['cart'] = cart
    session.modified = True
    flash(f"{product['name']} added to cart.")
    return redirect(url_for('products'))


# ---------------- Cart ----------------
@app.route('/cart')
def cart():
    if 'user' not in session:
        flash("Please log in first.")
        return redirect(url_for('login'))

    cart = session.get('cart', [])
    total = sum(item['price'] * item.get('qty', 1) for item in cart)
    return render_template('cart.html', cart=cart, total=total)


# ---------------- Remove from Cart ----------------
@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    if 'user' not in session:
        flash("Please log in first.")
        return redirect(url_for('login'))

    cart = session.get('cart', [])
    session['cart'] = [item for item in cart if item['id'] != product_id]
    session.modified = True
    flash("Item removed from cart.")
    return redirect(url_for('cart'))


# ---------------- Update Quantity ----------------
@app.route('/update_qty', methods=['POST'])
def update_qty():
    if 'user' not in session:
        return redirect(url_for('login'))

    product_id = int(request.form.get('product_id', 0))
    qty = int(request.form.get('qty', 1))
    cart = session.get('cart', [])

    for item in cart:
        if item['id'] == product_id:
            item['qty'] = max(1, qty)
            break

    session['cart'] = cart
    session.modified = True
    return redirect(url_for('cart'))


# ---------------- Checkout ----------------
@app.route('/checkout')
def checkout():
    if 'user' not in session:
        flash("Please log in first.")
        return redirect(url_for('login'))

    cart = session.get('cart', [])
    if not cart:
        flash("Your cart is empty.")
        return redirect(url_for('cart'))

    session['cart'] = []
    session.modified = True
    flash("Checkout successful! Thank you for shopping with us.")
    return redirect(url_for('home'))


# ---------------- Logout ----------------
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully.")
    return redirect(url_for('login'))


# ---------------- Run App ----------------
if __name__ == '__main__':
    app.run(debug=True)
