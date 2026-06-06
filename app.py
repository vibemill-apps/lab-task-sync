import os
from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///lab_tasks.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# --------------------- Models ---------------------
class LabTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(500), default='')
    assignee = db.Column(db.String(100), default='')
    status = db.Column(db.String(20), default='pending')  # pending, in_progress, done
    hardware_state = db.Column(db.String(20), default='available')  # available, in_use, broken, reserved
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = db.Column(db.DateTime, nullable=True)

    def __repr__(self):
        return f'<LabTask {self.id} {self.title}>'

# Create tables
with app.app_context():
    db.create_all()

# --------------------- Routes ---------------------
@app.route('/')
def index():
    filter_by = request.args.get('filter', 'all')
    sort_by = request.args.get('sort', 'created')
    query = LabTask.query

    if filter_by == 'pending':
        query = query.filter_by(status='pending')
    elif filter_by == 'in_progress':
        query = query.filter_by(status='in_progress')
    elif filter_by == 'done':
        query = query.filter_by(status='done')
    elif filter_by == 'hardware_available':
        query = query.filter_by(hardware_state='available')
    elif filter_by == 'hardware_in_use':
        query = query.filter_by(hardware_state='in_use')

    if sort_by == 'title':
        query = query.order_by(LabTask.title.asc())
    else:
        query = query.order_by(LabTask.created_at.desc())

    tasks = query.all()
    return render_template('index.html', tasks=tasks, current_filter=filter_by, current_sort=sort_by)

@app.route('/add', methods=['POST'])
def add_task():
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    assignee = request.form.get('assignee', '').strip()
    hardware_state = request.form.get('hardware_state', 'available')

    if title:
        task = LabTask(
            title=title,
            description=description,
            assignee=assignee,
            hardware_state=hardware_state,
            status='pending'
        )
        db.session.add(task)
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/edit/<int:task_id>', methods=['GET', 'POST'])
def edit_task(task_id):
    task = db.session.get(LabTask, task_id)
    if not task:
        return redirect(url_for('index'))

    if request.method == 'POST':
        task.title = request.form.get('title', task.title).strip()
        task.description = request.form.get('description', task.description).strip()
        task.assignee = request.form.get('assignee', task.assignee).strip()
        task.hardware_state = request.form.get('hardware_state', task.hardware_state)
        db.session.commit()
        return redirect(url_for('index'))

    return render_template('edit.html', task=task)

@app.route('/toggle_status/<int:task_id>')
def toggle_status(task_id):
    task = db.session.get(LabTask, task_id)
    if task:
        if task.status == 'pending':
            task.status = 'in_progress'
        elif task.status == 'in_progress':
            task.status = 'done'
            task.completed_at = datetime.now(timezone.utc)
        else:
            task.status = 'pending'
            task.completed_at = None
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/delete/<int:task_id>')
def delete_task(task_id):
    task = db.session.get(LabTask, task_id)
    if task:
        db.session.delete(task)
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/update_hardware/<int:task_id>/<state>')
def update_hardware(task_id, state):
    if state not in ('available', 'in_use', 'broken', 'reserved'):
        return redirect(url_for('index'))
    task = db.session.get(LabTask, task_id)
    if task:
        task.hardware_state = state
        db.session.commit()
    return redirect(url_for('index'))

# --------------------- Main ---------------------
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
# adjust
