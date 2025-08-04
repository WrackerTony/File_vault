import os
import json
import uuid
import datetime
from flask import Flask, request, render_template, redirect, url_for, session, flash, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.urandom(24)

# Define paths for data files
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(DATA_DIR, 'users.json')
FILES_FILE = os.path.join(DATA_DIR, 'files.json')
UPLOAD_FOLDER = os.path.join(DATA_DIR, 'uploads')

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure the upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Helper function to read users from JSON file
def get_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, 'r') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

# Helper function to write users to JSON file
def save_users(users):
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=4)

# Helper function to read files from JSON file
def get_files():
    if not os.path.exists(FILES_FILE):
        return {}
    with open(FILES_FILE, 'r') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

# Helper function to write files to JSON file
def save_files(files):
    with open(FILES_FILE, 'w') as f:
        json.dump(files, f, indent=4)

@app.route('/')
def index():
    if 'user_id' in session:
        return dashboard()
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        users = get_users()

        if email in [user['email'] for user in users.values()]:
            flash('Email already registered.', 'danger')
            return render_template('index.html')

        user_id = str(uuid.uuid4())
        hashed_password = generate_password_hash(password)
        
        default_categories = [
            "E. Books", "E. Comix Books", "Movies", "Series", "Audio", 
            "Applications", "Games", "Programs", "Other Thing"
        ]

        users[user_id] = {
            'email': email,
            'password': hashed_password,
            'categories': default_categories,
            'join_date': datetime.datetime.now().isoformat()
        }
        save_users(users)
        flash('Registration successful! Please log in.', 'success')
        return render_template('index.html')
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        users = get_users()

        user = next((user for user in users.values() if user['email'] == email), None)

        if user and check_password_hash(user['password'], password):
            user_id = next((uid for uid, u in users.items() if u['email'] == email), None)
            session['user_id'] = user_id
            session['user_email'] = email
            flash('Login successful!', 'success')
            return dashboard()
        else:
            flash('Invalid email or password.', 'danger')
            return render_template('index.html')
    return render_template('index.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('user_email', None)
    flash('You have been logged out.', 'info')
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return render_template('index.html')
    
    user_id = session['user_id']
    all_files = get_files()
    user_files_dict = {fid: f for fid, f in all_files.items() if f['user_id'] == user_id}

    # Filtering
    filter_format = request.args.get('filter_format', '').lower()
    if filter_format:
        user_files_dict = {fid: f for fid, f in user_files_dict.items() if filter_format in f.get('format', '').lower()}

    # Sorting
    sort_by = request.args.get('sort_by', 'newest')
    if sort_by == 'alphabetical':
        sorted_files = sorted(user_files_dict.items(), key=lambda item: item[1]['original_filename'])
    elif sort_by == 'oldest':
        sorted_files = sorted(user_files_dict.items(), key=lambda item: item[1]['upload_date'])
    else: # Default to newest
        sorted_files = sorted(user_files_dict.items(), key=lambda item: item[1]['upload_date'], reverse=True)
    
    user_files = dict(sorted_files)

    users = get_users()
    user_data = users.get(user_id, {})
    user_categories = user_data.get('categories', [])
    
    # Format join date
    user_join_date = None
    if 'join_date' in user_data:
        try:
            join_date = datetime.datetime.fromisoformat(user_data['join_date'])
            user_join_date = join_date.strftime('%B %Y')
        except:
            user_join_date = 'Recently'
    else:
        user_join_date = 'Recently'

    # Calculate additional stats for dashboard
    recent_uploads = len([f for f in user_files_dict.values() if 
                         (datetime.datetime.now() - datetime.datetime.fromisoformat(f['upload_date'])).days <= 7])
    
    # Calculate storage used in GB
    total_bytes = sum(f.get('file_size', 0) for f in user_files_dict.values())
    storage_gb = total_bytes / (1024 * 1024 * 1024)  # Convert to GB
    
    # Check if user is VIP
    is_vip = user_data.get('vip', False)
    
    if is_vip:
        storage_used = f"{storage_gb:.2f} GB (VIP - Unlimited)"
        storage_percentage = 0  # VIP users don't have limits
    else:
        max_storage_gb = 10.0
        storage_percentage = min((storage_gb / max_storage_gb) * 100, 100)
        storage_used = f"{storage_gb:.2f} GB / {max_storage_gb} GB"

    return render_template('index.html', 
                           files=user_files, 
                           categories=user_categories,
                           sort_by=sort_by,
                           filter_format=request.args.get('filter_format', ''),
                           recent_uploads=recent_uploads,
                           storage_used=storage_used,
                           storage_percentage=storage_percentage,
                           is_vip=is_vip,
                           user_join_date=user_join_date)

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'user_id' not in session:
        return render_template('index.html')

    if 'file' not in request.files:
        flash('No file part', 'danger')
        return dashboard()

    file = request.files['file']
    if file.filename == '':
        flash('No selected file', 'danger')
        return dashboard()

    if file:
        user_id = session['user_id']
        category = request.form['category']
        file_format = request.form.get('format', '') # Optional

        # Check if user is VIP
        users = get_users()
        user_data = users.get(user_id, {})
        is_vip = user_data.get('vip', False)
        
        # Calculate current storage usage
        files = get_files()
        current_storage = sum(f.get('file_size', 0) for f in files.values() if f['user_id'] == user_id)
        
        # Get file size before saving (estimate from request)
        file.seek(0, 2)  # Seek to end
        file_size = file.tell()
        file.seek(0)  # Reset to beginning
        
        # Check storage limit for non-VIP users
        if not is_vip:
            max_storage = 10 * 1024 * 1024 * 1024  # 10 GB in bytes
            if current_storage + file_size > max_storage:
                current_gb = current_storage / (1024 * 1024 * 1024)
                file_gb = file_size / (1024 * 1024 * 1024)
                flash(f'Storage limit exceeded! You have {current_gb:.2f} GB used. This file ({file_gb:.2f} GB) would exceed your 10 GB limit.', 'danger')
                return dashboard()

        filename = secure_filename(file.filename)
        user_upload_dir = os.path.join(app.config['UPLOAD_FOLDER'], user_id)
        os.makedirs(user_upload_dir, exist_ok=True)
        
        file_id = str(uuid.uuid4())
        file_path = os.path.join(user_upload_dir, f"{file_id}_{filename}")
        file.save(file_path)

        # Get actual file size after saving
        actual_file_size = os.path.getsize(file_path)
        
        files[file_id] = {
            'user_id': user_id,
            'original_filename': filename,
            'server_filename': f"{file_id}_{filename}",
            'upload_date': datetime.datetime.now().isoformat(),
            'category': category,
            'format': file_format,
            'file_size': actual_file_size
        }
        save_files(files)

        flash('File uploaded successfully!', 'success')
    return dashboard()

@app.route('/delete_file/<file_id>', methods=['POST'])
def delete_file(file_id):
    if 'user_id' not in session:
        return render_template('index.html')

    user_id = session['user_id']
    files = get_files()

    if file_id in files and files[file_id]['user_id'] == user_id:
        file_to_delete = files[file_id]
        
        # Construct file path and delete the physical file
        user_upload_dir = os.path.join(app.config['UPLOAD_FOLDER'], user_id)
        # The filename in path is not the original one, but the one with the id
        file_path = os.path.join(user_upload_dir, file_to_delete['server_filename'])
        
        if os.path.exists(file_path):
            os.remove(file_path)
        
        # Remove file metadata
        del files[file_id]
        save_files(files)
        flash('File deleted successfully.', 'success')
    else:
        flash('File not found or you do not have permission to delete it.', 'danger')

    return dashboard()

@app.route('/settings', methods=['GET'])
def settings():
    if 'user_id' not in session:
        return render_template('index.html')
    
    return dashboard()

@app.route('/add_category', methods=['POST'])
def add_category():
    if 'user_id' not in session:
        return render_template('index.html')
    
    user_id = session['user_id']
    new_category = request.form.get('category_name')

    if new_category:
        users = get_users()
        user_categories = users.get(user_id, {}).get('categories', [])
        if new_category not in user_categories:
            users[user_id]['categories'].append(new_category)
            save_users(users)
            flash(f"Category '{new_category}' added.", 'success')
        else:
            flash(f"Category '{new_category}' already exists.", 'info')
    else:
        flash("Category name cannot be empty.", 'danger')

    return dashboard()

@app.route('/remove_category', methods=['POST'])
def remove_category():
    if 'user_id' not in session:
        return render_template('index.html')

    user_id = session['user_id']
    category_to_remove = request.form.get('category_name')

    if category_to_remove:
        users = get_users()
        if category_to_remove in users.get(user_id, {}).get('categories', []):
            users[user_id]['categories'].remove(category_to_remove)
            save_users(users)
            flash(f"Category '{category_to_remove}' removed.", 'success')
    
    return dashboard()

@app.route('/change_password', methods=['POST'])
def change_password():
    if 'user_id' not in session:
        return render_template('index.html')
    
    user_id = session['user_id']
    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    
    if not all([current_password, new_password, confirm_password]):
        flash('All password fields are required.', 'danger')
        return dashboard()
    
    if new_password != confirm_password:
        flash('New passwords do not match.', 'danger')
        return dashboard()
    
    if len(new_password) < 6:
        flash('Password must be at least 6 characters long.', 'danger')
        return dashboard()
    
    users = get_users()
    user = users.get(user_id)
    
    if not user or not check_password_hash(user['password'], current_password):
        flash('Current password is incorrect.', 'danger')
        return dashboard()
    
    # Update password
    users[user_id]['password'] = generate_password_hash(new_password)
    save_users(users)
    
    flash('Password updated successfully!', 'success')
    return dashboard()

@app.route('/download/<file_id>')
def download_file(file_id):
    if 'user_id' not in session:
        return render_template('index.html')
    
    user_id = session['user_id']
    files = get_files()
    
    if file_id in files and files[file_id]['user_id'] == user_id:
        file_info = files[file_id]
        user_upload_dir = os.path.join(app.config['UPLOAD_FOLDER'], user_id)
        file_path = os.path.join(user_upload_dir, file_info['server_filename'])
        
        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=True, download_name=file_info['original_filename'])
        else:
            flash('File not found on server.', 'danger')
    else:
        flash('File not found or you do not have permission to download it.', 'danger')
    
    return dashboard()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
