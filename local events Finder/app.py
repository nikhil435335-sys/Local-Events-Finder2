from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date, time
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'eventhub_secret_key_2024'

# Configure Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Database configuration
DB_NAME = 'eventhub.db'

# Admin credentials
ADMIN_EMAIL = 'Nikhil435335@gmail.com'
ADMIN_PASSWORD = '@Nikhil@12'

def init_db():
    """Initialize database with tables"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Events table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            date DATE NOT NULL,
            time TIME NOT NULL,
            location TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL DEFAULT 0,
            capacity INTEGER DEFAULT 100,
            image_url TEXT,
            organizer_id INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (organizer_id) REFERENCES users (id)
        )
    ''')
    
    # Bookings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            event_id INTEGER NOT NULL,
            tickets INTEGER NOT NULL,
            total_price REAL NOT NULL,
            status TEXT DEFAULT 'confirmed',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (event_id) REFERENCES events (id)
        )
    ''')
    
    # Insert sample data
    cursor.execute("SELECT COUNT(*) FROM events")
    if cursor.fetchone()[0] == 0:
        sample_events = [
            ('Summer Music Festival', 'Annual summer music festival with live bands', '2025-07-15', '18:00', 'Central Park', 'Music', 50, 500, 'https://images.unsplash.com/photo-1459749411175-04bf5292ceea?w=800', 1),
            ('Tech Conference 2025', 'Leading tech conference with industry experts', '2025-08-20', '09:00', 'Convention Center', 'Technology', 150, 300, 'https://images.unsplash.com/photo-1540575467063-178a50c2df87?w=800', 1),
            ('Food & Wine Expo', 'Experience culinary delights from top chefs', '2025-06-10', '12:00', 'Exhibition Hall', 'Food', 35, 400, 'https://images.unsplash.com/photo-1414235077428-338989a2e8c0?w=800', 1),
            ('Art Gallery Opening', 'Contemporary art exhibition opening night', '2025-05-25', '19:00', 'Modern Art Gallery', 'Art', 25, 150, 'https://images.unsplash.com/photo-1531243269054-5ebf6f34081e?w=800', 1),
            ('Marathon Charity Run', 'Annual charity marathon event', '2025-09-05', '06:00', 'City Streets', 'Sports', 20, 1000, 'https://images.unsplash.com/photo-1552674605-db6ffd4facb5?w=800', 1),
            ('Comedy Night Live', 'Stand-up comedy show with top performers', '2025-06-20', '20:00', 'Comedy Club', 'Entertainment', 30, 200, 'https://images.unsplash.com/photo-1585699324551-f6c309eedeca?w=800', 1),
            ('Photography Workshop', 'Learn photography from professionals', '2025-07-08', '10:00', 'Community Center', 'Education', 45, 50, 'https://images.unsplash.com/photo-1542038784456-1ea8e935640e?w=800', 1),
            ('Jazz Evening', 'Smooth jazz night with local artists', '2025-08-12', '19:30', 'Blue Note Jazz Club', 'Music', 40, 120, 'https://images.unsplash.com/photo-1511192336575-5a79af67a629?w=800', 1),
        ]
        cursor.executemany("INSERT INTO events (title, description, date, category, price, time, location, capacity, image_url, organizer_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", sample_events)
    
    conn.commit()
    conn.close()

# User class for Flask-Login
class User(UserMixin):
    def __init__(self, id, name, email):
        self.id = id
        self.name = name
        self.email = email

@login_manager.user_loader
def load_user(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    if user:
        return User(user[0], user[1], user[2])
    return None

# Database helper functions
def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

# Routes
@app.route('/')
def index():
    conn = get_db_connection()
    featured_events = conn.execute("SELECT * FROM events WHERE date >= date('now') ORDER BY date LIMIT 6").fetchall()
    conn.close()
    return render_template('index.html', events=featured_events)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            user_obj = User(user['id'], user['name'], user['email'])
            login_user(user_obj)
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('user_login.html')

# Admin login route
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    # If already logged in as admin, redirect to admin dashboard
    if current_user.is_authenticated and current_user.id == 1:
        return redirect(url_for('admin'))
    
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        # Validate admin credentials
        if email == ADMIN_EMAIL and password == ADMIN_PASSWORD:
            conn = get_db_connection()
            
            # Check if admin user exists (id=1)
            admin_user = conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
            
            if not admin_user:
                # Create admin user if doesn't exist
                password_hash = generate_password_hash(ADMIN_PASSWORD)
                conn.execute("INSERT INTO users (id, name, email, password_hash) VALUES (?, ?, ?, ?)",
                            (1, 'Admin', ADMIN_EMAIL, password_hash))
                conn.commit()
                admin_user = conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
            else:
                # Check if the email matches (update if needed)
                if admin_user['email'] != ADMIN_EMAIL:
                    password_hash = generate_password_hash(ADMIN_PASSWORD)
                    conn.execute("UPDATE users SET email = ?, password_hash = ? WHERE id = 1",
                                (ADMIN_EMAIL, password_hash))
                    conn.commit()
                    admin_user = conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
                
                # Verify password, update if needed
                if not check_password_hash(admin_user['password_hash'], ADMIN_PASSWORD):
                    password_hash = generate_password_hash(ADMIN_PASSWORD)
                    conn.execute("UPDATE users SET password_hash = ? WHERE id = 1", (password_hash,))
                    conn.commit()
            
            conn.close()
            
            # Create user object and login
            user_obj = User(admin_user['id'], admin_user['name'], admin_user['email'])
            login_user(user_obj)
            flash('Admin login successful!', 'success')
            return redirect(url_for('admin'))
        else:
            flash('Invalid admin credentials', 'error')
    
    return render_template('admin_login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('register.html')
        
        conn = get_db_connection()
        existing_user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        
        if existing_user:
            flash('Email already registered', 'error')
            conn.close()
            return render_template('register.html')
        
        password_hash = generate_password_hash(password)
        conn.execute("INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)", 
                     (name, email, password_hash))
        conn.commit()
        conn.close()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully', 'success')
    return redirect(url_for('index'))

@app.route('/events')
def events():
    category = request.args.get('category', '')
    search = request.args.get('search', '')
    
    conn = get_db_connection()
    query = "SELECT * FROM events WHERE date >= date('now')"
    params = []
    
    if search:
        query += " AND (title LIKE ? OR description LIKE ? OR location LIKE ?)"
        search_term = f"%{search}%"
        params.extend([search_term, search_term, search_term])
    
    if category:
        query += " AND category = ?"
        params.append(category)
    
    query += " ORDER BY date"
    
    all_events = conn.execute(query, params).fetchall()
    conn.close()
    
    return render_template('events.html', events=all_events, search=search, category=category)

@app.route('/search', methods=['POST'])
def search():
    search_term = request.form.get('search', '')
    return redirect(url_for('events', search=search_term))

@app.route('/categories')
def categories():
    conn = get_db_connection()
    categories_data = conn.execute("""
        SELECT category, COUNT(*) as count, 
               MIN(image_url) as image
        FROM events 
        WHERE date >= date('now')
        GROUP BY category
    """).fetchall()
    conn.close()
    return render_template('categories.html', categories=categories_data)

@app.route('/add_event', methods=['GET', 'POST'])
@login_required
def add_event():
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        event_date = request.form['date']
        event_time = request.form['time']
        location = request.form['location']
        category = request.form['category']
        price = float(request.form['price'])
        capacity = int(request.form['capacity'])
        image_url = request.form['image_url']
        
        conn = get_db_connection()
        conn.execute("""
            INSERT INTO events (title, description, date, time, location, category, price, capacity, image_url, organizer_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (title, description, event_date, event_time, location, category, price, capacity, image_url, current_user.id))
        conn.commit()
        conn.close()
        
        flash('Event added successfully!', 'success')
        return redirect(url_for('events'))
    
    return render_template('add_event.html')

@app.route('/book/<int:event_id>', methods=['GET', 'POST'])
@login_required
def book(event_id):
    conn = get_db_connection()
    event = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    
    if not event:
        conn.close()
        flash('Event not found', 'error')
        return redirect(url_for('events'))
    
    if request.method == 'POST':
        tickets = int(request.form['tickets'])
        total_price = tickets * event['price']
        
        conn.execute("""
            INSERT INTO bookings (user_id, event_id, tickets, total_price)
            VALUES (?, ?, ?, ?)
        """, (current_user.id, event_id, tickets, total_price))
        conn.commit()
        conn.close()
        
        flash('Booking successful!', 'success')
        return redirect(url_for('my_bookings'))
    
    conn.close()
    return render_template('book.html', event=event)

@app.route('/my_bookings')
@login_required
def my_bookings():
    conn = get_db_connection()
    bookings = conn.execute("""
        SELECT b.*, e.title, e.date, e.time, e.location, e.image_url
        FROM bookings b
        JOIN events e ON b.event_id = e.id
        WHERE b.user_id = ?
        ORDER BY e.date
    """, (current_user.id,)).fetchall()
    conn.close()
    return render_template('my_bookings.html', bookings=bookings)

@app.route('/cancel_booking/<int:booking_id>', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    conn = get_db_connection()
    conn.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ? AND user_id = ?", 
                 (booking_id, current_user.id))
    conn.commit()
    conn.close()
    
    flash('Booking cancelled successfully', 'success')
    return redirect(url_for('my_bookings'))

# Admin routes
@app.route('/admin')
@login_required
def admin():
    # Check if user is admin (first user is admin)
    if current_user.id != 1:
        flash('Access denied. Admin only.', 'error')
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    events = conn.execute("SELECT * FROM events ORDER BY date").fetchall()
    users_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    bookings_count = conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
    conn.close()
    
    return render_template('admin.html', events=events, users_count=users_count, bookings_count=bookings_count)

@app.route('/delete_event/<int:event_id>', methods=['POST'])
@login_required
def delete_event(event_id):
    # Check if user is admin
    if current_user.id != 1:
        flash('Access denied. Admin only.', 'error')
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    # Delete bookings for this event first
    conn.execute("DELETE FROM bookings WHERE event_id = ?", (event_id,))
    # Delete the event
    conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
    conn.commit()
    conn.close()
    
    flash('Event deleted successfully!', 'success')
    return redirect(url_for('admin'))

# Initialize database and run app
if __name__ == '__main__':
    init_db()
    app.run(debug=True)
