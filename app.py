from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import io
import base64
import matplotlib.pyplot as plt
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'secretkey'

# --- DB Setup ---
def init_db():
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT,
                    category TEXT,
                    amount REAL,
                    description TEXT)''')
    conn.commit()
    conn.close()

init_db()

# --- Graph Helpers ---
def generate_date_graph():
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute("SELECT date, SUM(amount) FROM expenses GROUP BY date ORDER BY date")
    data = c.fetchall()
    conn.close()
    if not data:
        return None
    dates, totals = zip(*data)
    plt.figure(figsize=(6, 4))
    plt.plot(dates, totals, marker='o', color='blue')
    plt.xticks(rotation=45)
    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close()
    return base64.b64encode(buf.getvalue()).decode()

def generate_category_graph():
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute("SELECT category, SUM(amount) FROM expenses GROUP BY category")
    data = c.fetchall()
    conn.close()
    if not data:
        return None
    categories, totals = zip(*data)
    plt.figure(figsize=(5, 5))
    plt.pie(totals, labels=categories, autopct='%1.1f%%', startangle=140)
    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close()
    return base64.b64encode(buf.getvalue()).decode()

# --- Routes ---
@app.route('/')
def home():
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
def dashboard():
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute("SELECT * FROM expenses ORDER BY date DESC")
    expenses = [dict(id=row[0], date=row[1], category=row[2], amount=row[3], description=row[4])
                for row in c.fetchall()]
    c.execute("SELECT SUM(amount) FROM expenses")
    total_expense = c.fetchone()[0] or 0
    conn.close()

    date_graph = generate_date_graph()
    cat_graph = generate_category_graph()

    return render_template('dashboard.html',
                           expenses=expenses,
                           total_expense=total_expense,
                           date_graph=date_graph,
                           cat_graph=cat_graph,
                           summary_data=None,
                           selected_range="current")

@app.route('/add', methods=['POST'])
def add():
    date = request.form['date']
    category = request.form['category']
    amount = request.form['amount']
    description = request.form.get('description', '')
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute("INSERT INTO expenses (date, category, amount, description) VALUES (?, ?, ?, ?)",
              (date, category, float(amount), description))
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))

@app.route('/edit/<int:expense_id>', methods=['POST'])
def edit(expense_id):
    date = request.form['date']
    category = request.form['category']
    amount = request.form['amount']
    description = request.form['description']
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute("UPDATE expenses SET date=?, category=?, amount=?, description=? WHERE id=?",
              (date, category, float(amount), description, expense_id))
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))

@app.route('/delete/<int:expense_id>', methods=['POST'])
def delete(expense_id):
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute("DELETE FROM expenses WHERE id=?", (expense_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))

@app.route('/category-summary', methods=['POST'])
def category_summary():
    range_option = request.form['range']
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()

    if range_option == "current":
        month_start = datetime.now().strftime('%Y-%m-01')
        c.execute("""SELECT category, SUM(amount) FROM expenses
                     WHERE date >= ?
                     GROUP BY category""", (month_start,))
    else:
        c.execute("SELECT category, SUM(amount) FROM expenses GROUP BY category")

    data = [{"category": row[0], "total": row[1]} for row in c.fetchall()]
    conn.close()

    # Re-render dashboard with summary
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute("SELECT * FROM expenses ORDER BY date DESC")
    expenses = [dict(id=row[0], date=row[1], category=row[2], amount=row[3], description=row[4])
                for row in c.fetchall()]
    c.execute("SELECT SUM(amount) FROM expenses")
    total_expense = c.fetchone()[0] or 0
    conn.close()

    date_graph = generate_date_graph()
    cat_graph = generate_category_graph()

    return render_template('dashboard.html',
                           expenses=expenses,
                           total_expense=total_expense,
                           date_graph=date_graph,
                           cat_graph=cat_graph,
                           summary_data=data,
                           selected_range=range_option)

if __name__ == '__main__':
    app.run(debug=True)
