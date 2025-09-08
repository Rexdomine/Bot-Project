import threading
from bot.trader import run_bot, get_bot_logs, stop_bot
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from bot.api import GateAPI
import sqlite3
import os
import datetime

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "supersecret")
DB_PATH = "users.db"

# Global bot running state
bot_running = False

@app.route('/set_trade_amount', methods=['POST'])
def set_trade_amount():
    if 'username' not in session:
        return redirect(url_for('login'))
    trade_amount = request.form.get('trade_amount')
    try:
        trade_amount = float(trade_amount)
        username = session['username']
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        # Add trade_amount column if missing
        try:
            c.execute('ALTER TABLE users ADD COLUMN trade_amount REAL')
        except sqlite3.OperationalError:
            pass
        c.execute("UPDATE users SET trade_amount=? WHERE username=?", (trade_amount, username))
        conn.commit()
        conn.close()
        flash(f'Trade amount set to {trade_amount} USDT')
    except Exception:
        flash('Invalid trade amount.')
    return redirect(url_for('dashboard'))

def start_user_bot(username):
    import os
    global bot_running
    os.environ['CURRENT_USER'] = username
    bot_running = True
    run_bot()

@app.route('/start_bot', methods=['POST'])
def start_bot():
    global bot_running
    if 'username' not in session:
        flash('You must be logged in to start the bot.')
        return redirect(url_for('dashboard'))
    if not bot_running:
        username = session['username']
        # Start bot in background thread
        bot_thread = threading.Thread(target=start_user_bot, args=(username,), daemon=True)
        bot_thread.start()
        flash('Bot started!')
    return redirect(url_for('dashboard'))


@app.route('/subscribe', methods=['POST'])
def subscribe():
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401
    username = session['username']
    # Here you would verify the payment reference with Paystack API
    # For demo, assume payment is successful
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    # Set subscription active and store expiry (e.g., 30 days from now)
    expiry = (datetime.datetime.now() + datetime.timedelta(days=30)).strftime('%Y-%m-%d %H:%M:%S')
    c.execute("UPDATE users SET subscribed=1, subscription_expiry=? WHERE username=?", (expiry, username))
    conn.commit()
    conn.close()
    return jsonify({'status': 'success', 'expiry': expiry})


# Endpoint to stream bot logs
@app.route('/bot_logs', methods=['GET'])
def bot_logs():
    logs = get_bot_logs()
    return jsonify({'logs': logs})

# Endpoint to stop the bot
@app.route('/stop_bot', methods=['POST'])
def stop_bot_route():
    global bot_running
    stop_bot()
    bot_running = False
    return redirect('/dashboard')
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        api_key TEXT,
        api_secret TEXT,
        subscribed INTEGER DEFAULT 0,
        subscription_expiry TEXT
    )''')
    # Add subscription_expiry column if missing
    try:
        c.execute('ALTER TABLE users ADD COLUMN subscription_expiry TEXT')
    except sqlite3.OperationalError:
        pass
    # Add trade_amount column if missing
    try:
        c.execute('ALTER TABLE users ADD COLUMN trade_amount REAL')
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password, subscribed) VALUES (?, ?, 0)", (username, password))
            conn.commit()
            session['username'] = username
            flash('Account created! Please subscribe to access the dashboard.')
            return redirect(url_for('subscribe_page'))
        except sqlite3.IntegrityError:
            flash('Username already exists.')
        finally:
            conn.close()
    return render_template('register.html')

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    global bot_running
    if 'username' in session:
        username = session['username']
        # Get API key status and subscription
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT api_key, subscribed, subscription_expiry FROM users WHERE username=?", (username,))
        row = c.fetchone()
        api_key = row[0] if row else None
        subscribed = row[1] if row else 0
        subscription_expiry = row[2] if row else None
        conn.close()

        # Calculate days left
        days_left = None
        if subscription_expiry:
            try:
                expiry_dt = datetime.datetime.strptime(subscription_expiry, '%Y-%m-%d %H:%M:%S')
                now_dt = datetime.datetime.now()
                days_left = (expiry_dt - now_dt).days
            except Exception:
                days_left = None

        # Load bot trade logs
        import json
        bot_trades = []
        try:
            with open("bot/trades_log.json", "r") as f:
                bot_trades = json.load(f)
        except Exception:
            bot_trades = []

        # Load user trade history
        user_trades = []
        for trade in bot_trades:
            if trade.get('user') == username:
                user_trades.append(trade)

    # Get trade amount from DB
    trade_amount = None
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT trade_amount FROM users WHERE username=?", (username,))
    row = c.fetchone()
    if row:
        trade_amount = row[0]
    conn.close()
    return render_template('dashboard.html', username=username, api_key=api_key, bot_trades=bot_trades, user_trades=user_trades, subscribed=subscribed, subscription_expiry=subscription_expiry, days_left=days_left, bot_running=bot_running, trade_amount=trade_amount)
    return redirect(url_for('home'))
    # ...existing code...

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()
        if user:
            session['username'] = username
            # Check subscription status
            if user[-1] == 1:  # subscribed column
                flash('Logged in successfully!')
                return redirect(url_for('home'))
            else:
                flash('Please subscribe to access the dashboard.')
                return redirect(url_for('subscribe_page'))
        else:
            flash('Invalid credentials.')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash('Logged out.')
    return redirect(url_for('home'))

@app.route('/api_keys', methods=['GET', 'POST'])
def api_keys():
    if 'username' not in session:
        return redirect(url_for('login'))
    username = session['username']
    api_key = None
    api_secret = None
    if request.method == 'POST':
        api_key = request.form['api_key']
        api_secret = request.form['api_secret']
        # Validate Gate.io API keys
        valid = False
        error_msg = None
        try:
            gate = GateAPI(api_key, api_secret)
            # Try to get balance (will fail if keys are invalid)
            _ = gate.get_balance()
            valid = True
        except Exception as e:
            error_msg = str(e)
            valid = False
        if valid:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("UPDATE users SET api_key=?, api_secret=? WHERE username=?", (api_key, api_secret, username))
            conn.commit()
            conn.close()
            flash('API keys updated and validated!')
        else:
            flash(f'API key validation failed: {error_msg}')
    else:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT api_key, api_secret FROM users WHERE username=?", (username,))
        row = c.fetchone()
        api_key = row[0] if row else None
        api_secret = row[1] if row else None
        conn.close()
    return render_template('api_keys.html', api_key=api_key, api_secret=api_secret)

@app.route('/subscribe_page')
def subscribe_page():
    if 'username' in session:
        username = session['username']
        # Get API key status and subscription
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT api_key, subscribed FROM users WHERE username=?", (username,))
        row = c.fetchone()
        api_key = row[0] if row else None
        subscribed = row[1] if row else 0
        conn.close()

        # Load bot trade logs
        import json
        bot_trades = []
        try:
            with open("bot/trades_log.json", "r") as f:
                bot_trades = json.load(f)
        except Exception:
            bot_trades = []

        # Load user trade history
        user_trades = []
        for trade in bot_trades:
            if trade.get('user') == username:
                user_trades.append(trade)

        # Force subscribed=0 for blur
        return render_template('dashboard.html', username=username, api_key=api_key, bot_trades=bot_trades, user_trades=user_trades, subscribed=0)
    return redirect(url_for('home'))

# Flask entry point
if __name__ == "__main__":
    print("Registered routes:")
    for rule in app.url_map.iter_rules():
        print(rule)
    app.run(debug=True)
