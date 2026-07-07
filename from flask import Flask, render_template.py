from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_pakistan_IntelliHire'  # Required for session tracking

# Mock Databases (In-memory dicts for simulation)
users_db = {
    "seekers": {},    # Format: {email: {name, password, degree, city}}
    "companies": {}   # Format: {email: {company_name, password, NTN, city}}
}

job_postings = [
    {"id": 1, "title": "Junior Python Developer", "company": "Systems Limited", "location": "Lahore", "type": "Full-time"},
    {"id": 2, "title": "Data Analyst Trainee", "company": "NetSol Technologies", "location": "Karachi", "type": "Internship"},
    {"id": 3, "title": "Associate Cybersecurity Engineer", "company": "Trillium Information Security", "location": "Islamabad", "type": "Full-time"}
]

@app.route('/')
def index():
    return render_template('index.html', jobs=job_postings)

# --- REGISTRATION: GRADUATES ---
@app.route('/register/seeker', methods=['GET', 'POST'])
def register_seeker():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        degree = request.form.get('degree')
        city = request.form.get('city')
        
        if email in users_db['seekers']:
            flash('Email already registered as a Graduate!', 'danger')
            return redirect(url_for('register_seeker'))
        
        # Securely hash password
        hashed_pw = generate_password_hash(password)
        users_db['seekers'][email] = {
            'name': name,
            'password': hashed_pw,
            'degree': degree,
            'city': city
        }
        flash('Account created successfully! Please login.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register_seeker.html')

# --- REGISTRATION: PAKISTANI COMPANIES ---
@app.route('/register/company', methods=['GET', 'POST'])
def register_company():
    if request.method == 'POST':
        company_name = request.form.get('company_name')
        email = request.form.get('email')
        password = request.form.get('password')
        ntn = request.form.get('ntn')  # National Tax Number for verification
        city = request.form.get('city')
        
        if email in users_db['companies']:
            flash('Email already registered for a Company!', 'danger')
            return redirect(url_for('register_company'))
            
        hashed_pw = generate_password_hash(password)
        users_db['companies'][email] = {
            'company_name': company_name,
            'password': hashed_pw,
            'ntn': ntn,
            'city': city
        }
        flash('Company profile submitted successfully! Please login.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register_company.html')

# --- LOGIN SYSTEM ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user_type = request.form.get('user_type') # 'seeker' or 'company'
        
        db_pool = users_db['seekers'] if user_type == 'seeker' else users_db['companies']
        
        if email in db_pool and check_password_hash(db_pool[email]['password'], password):
            session['user'] = email
            session['user_type'] = user_type
            session['name'] = db_pool[email]['name'] if user_type == 'seeker' else db_pool[email]['company_name']
            flash(f"Welcome back, {session['name']}!", 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid email, password, or role selection.', 'danger')
            
    return render_template('login.html')

# --- LOGOUT ---
@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    # Running in debug mode for easy development
    app.run(debug=True)