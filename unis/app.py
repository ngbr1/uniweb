from flask import Flask, render_template, request, redirect, url_for, session, flash
import os
from werkzeug.utils import secure_filename
import dbfunc 

app = Flask(__name__)
app.secret_key = 'super_secret_key_change_this_later'

# Configure upload folder for event posters
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# -----------------------------------------
# 1. LANDING PAGE
# -----------------------------------------
@app.route('/')
def index():
    # If this fails, double-check that index.html is inside the templates/ folder
    return render_template('index.html')

# -----------------------------------------
# 2. LOGIN & REGISTRATION
# -----------------------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        action = request.form.get('action')
        username = request.form.get('username')
        password = request.form.get('password')

        conn = dbfunc.getConnection()
        cursor = conn.cursor(dictionary=True) 

        if action == 'register':
            if not username or not password:
                flash("Please fill in both fields.")
                return redirect(url_for('login'))

            cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
            if cursor.fetchone():
                flash("Username already exists! Try another.")
            else:
                cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, 'student')", (username, password))
                conn.commit()
                flash("Registration successful! You can now log in.")

        elif action == 'login':
            cursor.execute("SELECT * FROM users WHERE username = %s AND password = %s", (username, password))
            user = cursor.fetchone()

            if user:
                session['username'] = user['username']
                session['role'] = user['role'] 
                return redirect(url_for('mainpage'))
            else:
                flash("Login failed. Incorrect username or password.")

        cursor.close()
        conn.close()

    return render_template('login.html')

# -----------------------------------------
# 3. LOGOUT
# -----------------------------------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# -----------------------------------------
# 4. MAIN DASHBOARD
# -----------------------------------------
@app.route('/mainpage')
def mainpage():
    if 'username' not in session:
        flash("Please log in first.")
        return redirect(url_for('login'))

    conn = dbfunc.getConnection()
    cursor = conn.cursor(dictionary=True)
    
    # Try to fetch events, but don't crash if the table doesn't exist yet
    try:
        cursor.execute("SELECT * FROM events ORDER BY id DESC")
        events = cursor.fetchall()
    except:
        events = []
        
    cursor.close()
    conn.close()

    return render_template('mainpage.html', username=session['username'], role=session.get('role'), events=events)

# -----------------------------------------
# 5. POST NEW EVENT (ADMIN ONLY)
# -----------------------------------------
@app.route('/post_event', methods=['GET', 'POST'])
def post_event():
    if 'username' not in session or session.get('role') != 'admin':
        flash("You do not have permission to access this page. Admin only.")
        return redirect(url_for('mainpage'))

    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        image = request.files.get('event_image')

        if not title or not description or not image:
            flash("Please provide all event details including an image.")
            return redirect(url_for('post_event'))

        if image.filename != '':
            filename = secure_filename(image.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            image.save(image_path)

            conn = dbfunc.getConnection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO events (title, description, image_filename) VALUES (%s, %s, %s)",
                           (title, description, filename))
            conn.commit()
            cursor.close()
            conn.close()

            flash("Event posted successfully!")
            return redirect(url_for('mainpage'))

    return render_template('post_event.html')

if __name__ == '__main__':
    app.run(debug=True)