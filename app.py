from flask import Flask, render_template, request, redirect, url_for, session, flash
import json, os, hashlib, datetime
import urllib.request, urllib.error

app = Flask(__name__)
app.secret_key = 'pwa_chat_secret_2024'

USERS_FILE = 'users.json'

# ── Firebase config ──────────────────────────────────────────
FIREBASE_URL = 'https://chat-app-27a16-default-rtdb.firebaseio.com'

def firebase_post(path, data):
    """POST (push) một object vào Firebase node — tạo key tự động"""
    url = f'{FIREBASE_URL}/{path}.json'
    payload = json.dumps(data, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(url, data=payload, method='POST',
                                 headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read())
    except urllib.error.URLError as e:
        print(f'[Firebase POST error] {e}')
        return None

def firebase_get(path):
    """GET toàn bộ data từ một Firebase node"""
    url = f'{FIREBASE_URL}/{path}.json'
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            return json.loads(resp.read())
    except urllib.error.URLError as e:
        print(f'[Firebase GET error] {e}')
        return None

def load_json(filepath, default):
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    return default

def save_json(filepath, data):
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

# ── Screen 1: Login ──────────────────────────────────────────
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'username' in session:
        return redirect(url_for('board'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        users = load_json(USERS_FILE, {})
        if username in users and users[username]['password'] == hash_pw(password):
            session['username'] = username
            return redirect(url_for('board'))
        flash('Tên đăng nhập hoặc mật khẩu không đúng.', 'error')
    return render_template('login.html')

# ── Screen 2: Board ──────────────────────────────────────────
@app.route('/board', methods=['GET', 'POST'])
def board():
    if 'username' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        if content:
            # Gửi tin nhắn lên Firebase node "messages"
            firebase_post('messages', {
                'user': session['username'],
                'text': content,
                'time': datetime.datetime.now().strftime('%H:%M %d/%m/%Y')
            })
        return redirect(url_for('board'))

    # Lấy tin nhắn từ Firebase để hiển thị
    raw = firebase_get('messages')
    messages = []
    if raw and isinstance(raw, dict):
        # Firebase trả về dict {key: {user, text, time}} — sort theo thứ tự key
        messages = [v for k, v in sorted(raw.items())]

    return render_template('board.html', messages=messages, username=session['username'])

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ── Screen 3: Register ───────────────────────────────────────
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm', '')
        users = load_json(USERS_FILE, {})
        if not username or not password:
            flash('Vui lòng điền đầy đủ thông tin.', 'error')
        elif username in users:
            flash('Tên đăng nhập đã tồn tại.', 'error')
        elif password != confirm:
            flash('Mật khẩu xác nhận không khớp.', 'error')
        else:
            users[username] = {'password': hash_pw(password)}
            save_json(USERS_FILE, users)
            flash('Đăng ký thành công! Vui lòng đăng nhập.', 'success')
            return redirect(url_for('login'))
    return render_template('register.html')

# ── Screen 4: Change Password ────────────────────────────────
@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if 'username' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        current  = request.form.get('current', '')
        new_pw   = request.form.get('new_pw', '')
        confirm  = request.form.get('confirm', '')
        users = load_json(USERS_FILE, {})
        username = session['username']
        if users[username]['password'] != hash_pw(current):
            flash('Mật khẩu hiện tại không đúng.', 'error')
        elif new_pw != confirm:
            flash('Mật khẩu mới không khớp.', 'error')
        elif len(new_pw) < 4:
            flash('Mật khẩu tối thiểu 4 ký tự.', 'error')
        else:
            users[username]['password'] = hash_pw(new_pw)
            save_json(USERS_FILE, users)
            flash('Đổi mật khẩu thành công!', 'success')
    return render_template('settings.html', username=session['username'])

if __name__ == '__main__':
    app.run(debug=True, port=5000)