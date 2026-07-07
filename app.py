from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_pakistan_IntelliHire'

DATABASE = 'intellihire.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # 1. Users Table (Seekers & Companies)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            meta_info TEXT, 
            city TEXT,
            verified INTEGER DEFAULT 0
        )
    ''')
    
    # 2. Job Postings Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            location TEXT NOT NULL,
            type TEXT NOT NULL,
            salary TEXT NOT NULL,
            category TEXT NOT NULL,
            company_email TEXT NOT NULL
        )
    ''')
    
    # Check if baseline data exists to avoid data duplication traps
    cursor.execute("SELECT COUNT(*) FROM jobs")
    if cursor.fetchone()[0] == 0:
        default_jobs = [
            ("Junior Python Developer (Flask/Django)", "Systems Limited", "Lahore, Pakistan", "Full-time", "Rs. 85,000 - 120,000", "Software Engineering", "admin@intellihire.com"),
            ("Associate Cybersecurity Analyst", "Trillium Security Systems", "Islamabad, Pakistan", "Full-time", "Rs. 90,000 - 130,000", "Cybersecurity", "admin@intellihire.com"),
            ("Data Analyst Trainee", "NetSol Technologies", "Karachi, Pakistan", "Internship", "Rs. 35,000", "Data Science", "admin@intellihire.com")
        ]
        cursor.executemany('''
            INSERT INTO jobs (title, company, location, type, salary, category, company_email)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', default_jobs)
    
    conn.commit()
    conn.close()

# Initialize the persistent local database engine safely
init_db()

@app.route('/')
def index():
    keyword = request.args.get('keyword', '')
    location = request.args.get('location', '')
    
    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT * FROM jobs WHERE 1=1"
    params = []
    
    if keyword:
        query += " AND (title LIKE ? OR company LIKE ? OR category LIKE ?)"
        like_key = f"%{keyword}%"
        params.extend([like_key, like_key, like_key])
    if location:
        query += " AND location LIKE ?"
        params.append(f"%{location}%")
        
    query += " ORDER BY id DESC"
    cursor.execute(query, params)
    jobs = cursor.fetchall()
    conn.close()
    
    heading = "Search Results" if (keyword or location) else "Featured Job Openings Across Pakistan"
    return render_template('index.html', jobs=jobs, searched_keyword=keyword, searched_location=location, results_heading=heading)


@app.route('/post-job', methods=['POST'])
def post_job():
    if 'user' not in session or session.get('user_type') != 'company':
        flash('Only authorized corporate account handlers can post jobs.', 'danger')
        return redirect(url_for('login'))
        
    title = request.form.get('title')
    category = request.form.get('category')
    job_type = request.form.get('type')
    salary = request.form.get('salary')
    location = request.form.get('location')
    company_name = session.get('name')
    company_email = session.get('user')
    
    if not (title and category and job_type and salary and location):
        flash('Please fill out all job posting fields completely.', 'warning')
        return redirect(url_for('dashboard'))
        
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO jobs (title, company, location, type, salary, category, company_email)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (title, company_name, location, job_type, salary, category, company_email))
    conn.commit()
    conn.close()
    
    flash('Your job posting has been successfully published to the main landing feed!', 'success')
    return redirect(url_for('index'))


@app.route('/delete-job/<int:job_id>', methods=['POST'])
def delete_job(job_id):
    if 'user' not in session or session.get('user_type') != 'company':
        flash('Unauthorized profile context actions.', 'danger')
        return redirect(url_for('login'))
        
    conn = get_db()
    cursor = conn.cursor()
    
    # Confirm that the logged-in company actually owns this job post
    cursor.execute("SELECT id FROM jobs WHERE id = ? AND company_email = ?", (job_id, session['user']))
    if cursor.fetchone():
        cursor.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        conn.commit()
        flash('Job position closed. Vacancy marked as filled successfully.', 'success')
    else:
        flash('Permission validation failure.', 'danger')
        
    conn.close()
    return redirect(url_for('dashboard'))


# --- OPTION DROP-DOWN REDIRECTION ROUTING WORKSPACES ---

@app.route('/companies')
def companies():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT name, city, meta_info FROM users WHERE role='company'")
    db_companies = cursor.fetchall()
    conn.close()
    return render_template('companies.html', db_companies=db_companies)

@app.route('/resume-builder', methods=['GET', 'POST'])
def resume_builder():
    generated_resume = None
    if request.method == 'POST':
        generated_resume = {
            "name": request.form.get('fullname'), "email": request.form.get('email'),
            "skills": request.form.get('skills'), "exp": request.form.get('experience'),
            "summary": f"Proactive Professional seeking software opportunities in Pakistan, skilled in {request.form.get('skills')}."
        }
    return render_template('resume_builder.html', resume=generated_resume)

@app.route('/salaries')
def salaries():
    benchmarks = [
        {"role": "AI & Machine Learning Engineer", "entry": "Rs. 95k - 140k", "mid": "Rs. 180k - 280k", "senior": "Rs. 380k+"},
        {"role": "Data Scientist", "entry": "Rs. 85k - 125k", "mid": "Rs. 160k - 240k", "senior": "Rs. 320k+"},
        {"role": "Cybersecurity Analyst", "entry": "Rs. 75k - 110k", "mid": "Rs. 140k - 210k", "senior": "Rs. 280k+"},
        {"role": "Software Engineer (Full-Stack / Backend)", "entry": "Rs. 70k - 100k", "mid": "Rs. 130k - 200k", "senior": "Rs. 260k+"},
        {"role": "DevOps & Cloud Engineer", "entry": "Rs. 80k - 115k", "mid": "Rs. 150k - 230k", "senior": "Rs. 300k+"},
        {"role": "Software Quality Assurance (SQA)", "entry": "Rs. 50k - 80k", "mid": "Rs. 100k - 150k", "senior": "Rs. 190k+"},
        {"role": "UI/UX Designer", "entry": "Rs. 45k - 75k", "mid": "Rs. 90k - 140k", "senior": "Rs. 180k+"}
    ]
    return render_template('salaries.html', benchmarks=benchmarks)

@app.route('/interview-prep')
def interview_prep():
    qa_set = [
        {"q": "What is the difference between Flask and Django?", "a": "Flask is a micro-framework focused on simplicity. Django is full-stack, providing a built-in admin workspace layout natively."},
        {"q": "What are indexes in a database setup?", "a": "Indexes are structures designed to minimize processing loops during record scans, speeding up operations."}
    ]
    return render_template('interview_prep.html', qa_set=qa_set)

@app.route('/faqs')
def faqs(): return render_template('faqs.html')

@app.route('/support', methods=['GET', 'POST'])
def support():
    if request.method == 'POST':
        flash('Support ticket dispatched successfully.', 'success')
        return redirect(url_for('support'))
    return render_template('support.html')


# --- CENTRAL SECURE SECURE AUTHENTICATION FLOWS ---

@app.route('/register/seeker', methods=['GET', 'POST'])
def register_seeker():
    if request.method == 'POST':
        name, email, degree, city, password = request.form.get('name'), request.form.get('email'), request.form.get('education'), request.form.get('location'), request.form.get('password')
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        if cursor.fetchone():
            flash('Email already registered inside engine records!', 'danger')
            conn.close()
            return redirect(url_for('register_seeker'))
        cursor.execute("INSERT INTO users (name, email, password, role, meta_info, city) VALUES (?, ?, ?, ?, ?, ?)",
                       (name, email, generate_password_hash(password), 'seeker', degree, city))
        conn.commit()
        conn.close()
        import random
        otp_code = str(random.randint(100000, 999999))
        session['otp_verification'] = {'email': email, 'user_type': 'seeker', 'code': otp_code}
        flash(f"[SECURITY] Your registration OTP token is: {otp_code}", 'info')
        return redirect(url_for('verify_otp_page'))
    return render_template('register_seeker.html')

@app.route('/register/company', methods=['GET', 'POST'])
def register_company():
    if request.method == 'POST':
        name, email, ntn, city, password = request.form.get('name'), request.form.get('email'), request.form.get('ntn'), request.form.get('city'), request.form.get('password')
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        if cursor.fetchone():
            flash('Company structural email address already exists!', 'danger')
            conn.close()
            return redirect(url_for('register_company'))
        cursor.execute("INSERT INTO users (name, email, password, role, meta_info, city) VALUES (?, ?, ?, ?, ?, ?)",
                       (name, email, generate_password_hash(password), 'company', ntn, city))
        conn.commit()
        conn.close()
        import random
        otp_code = str(random.randint(100000, 999999))
        session['otp_verification'] = {'email': email, 'user_type': 'company', 'code': otp_code}
        flash(f"[SECURITY] Your corporate authentication OTP token is: {otp_code}", 'info')
        return redirect(url_for('verify_otp_page'))
    return render_template('register_company.html')

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp_page():
    otp_data = session.get('otp_verification')
    if not otp_data:
        flash('No active verification session found.', 'warning')
        return redirect(url_for('index'))
    if request.method == 'POST':
        if request.form.get('otp') == otp_data['code']:
            email = otp_data['email']
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET verified = 1 WHERE email = ?", (email,))
            conn.commit()
            conn.close()
            session.pop('otp_verification', None)
            flash('Identity checked and verified successfully! You can now sign in.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Incorrect entry token confirmation error.', 'danger')
    return render_template('verify_otp.html', email=otp_data['email'])

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email, password, user_type = request.form.get('email'), request.form.get('password'), request.form.get('user_type')
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ? AND role = ?", (email, user_type))
        user = cursor.fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            if not user['verified']:
                import random
                otp_code = str(random.randint(100000, 999999))
                session['otp_verification'] = {'email': email, 'user_type': user_type, 'code': otp_code}
                flash(f"[SECURITY] Verify account setup. Code: {otp_code}", 'warning')
                return redirect(url_for('verify_otp_page'))
            session['user'] = user['email']
            session['user_type'] = user['role']
            session['name'] = user['name']
            flash(f"Welcome back, {user['name']}!", 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credential pairings or role settings.', 'danger')
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        flash('Please authenticate to view your dashboard.', 'warning')
        return redirect(url_for('login'))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (session['user'],))
    user_data = cursor.fetchone()
    posted_jobs = []
    if session['user_type'] == 'company':
        cursor.execute("SELECT * FROM jobs WHERE company_email = ? ORDER BY id DESC", (session['user'],))
        posted_jobs = cursor.fetchall()
    conn.close()
    return render_template('dashboard.html', user_data=user_data, posted_jobs=posted_jobs)

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)