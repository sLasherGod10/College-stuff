from flask import Flask, render_template_string, request, redirect, url_for
import collections

app = Flask(__name__)

class Task:
    def __init__(self, task_id, title, priority):
        self.task_id = int(task_id)
        self.title = title
        self.priority = int(priority)  # 1=High, 2=Medium, 3=Low

    def __repr__(self):
        return f"[ID: {self.task_id}] {self.title} (Priority: {self.priority})"


# our "database" for this assignment - just python data structures in memory
task_array = []
incoming_queue = collections.deque()
undo_stack = []
search_result = None


@app.route('/')
def index():
    global search_result
    # show the search result once then clear it, otherwise it sticks around forever
    res = search_result
    search_result = None

    return render_template_string(HTML_TEMPLATE,
                                  queue=list(incoming_queue),
                                  array=task_array,
                                  stack=undo_stack,
                                  search_result=res)


@app.route('/enqueue', methods=['POST'])
def enqueue():
    task_id = request.form.get('task_id')
    title = request.form.get('title')
    priority = request.form.get('priority')

    if task_id and title and priority:
        new_task = Task(task_id, title, priority)
        incoming_queue.append(new_task)  # append = add to the back, FIFO

    return redirect(url_for('index'))


@app.route('/dequeue')
def dequeue():
    if incoming_queue:
        task = incoming_queue.popleft()  # take from the front
        task_array.append(task)

    return redirect(url_for('index'))


@app.route('/sort')
def sort_tasks():
    # bubble sort, ascending by priority (1 high -> 3 low)
    n = len(task_array)
    for i in range(n):
        for j in range(n - i - 1):
            if task_array[j].priority > task_array[j + 1].priority:
                task_array[j], task_array[j + 1] = task_array[j + 1], task_array[j]

    return redirect(url_for('index'))


@app.route('/search', methods=['POST'])
def search_task():
    global search_result
    target_id = request.form.get('search_id')

    if not target_id or not task_array:
        search_result = "Not Found (or Array is empty)"
        return redirect(url_for('index'))

    target_id = int(target_id)

    # Binary search needs the list sorted by id first. We sort a copy here
    # INstead of task_array itself - otherwise searching would Wipe Out
    # whateveR order sort put the array in (found this the hard way)
    ids_sorted = sorted(task_array, key=lambda t: t.task_id)

    low, high = 0, len(ids_sorted) - 1
    found_task = None

    while low <= high:
        mid = (low + high) // 2
        mid_task = ids_sorted[mid]

        if mid_task.task_id == target_id:
            found_task = mid_task
            break
        elif mid_task.task_id < target_id:
            low = mid + 1
        else:
            high = mid - 1

    if found_task:
        search_result = f"FOUND: {found_task}"
    else:
        search_result = f"Task ID {target_id} not found."

    return redirect(url_for('index'))


@app.route('/delete/<int:task_id>')
def delete_task(task_id):
    for i in range(len(task_array)):
        if task_array[i].task_id == task_id:
            deleted = task_array.pop(i)
            undo_stack.append(deleted)
            break  # found it, no need to keep looping

    return redirect(url_for('index'))


@app.route('/undo')
def undo_deletion():
    if undo_stack:
        last = undo_stack.pop()
        task_array.append(last)

    return redirect(url_for('index'))


HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Data Structures Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 30px; background-color: #f4f6f9; color: #333; }
        h1 { color: #2c3e50; }
        .container { display: flex; gap: 20px; flex-wrap: wrap; margin-bottom: 20px; }
        .card { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); flex: 1; min-width: 280px; }
        .btn { background: #3498db; color: white; padding: 8px 12px; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; }
        .btn:hover { background: #2980b9; }
        .btn-danger { background: #e74c3c; }
        .btn-danger:hover { background: #c0392b; }
        .btn-success { background: #2ecc71; }
        .btn-success:hover { background: #27ae60; }
        ul { list-style-type: none; padding: 0; }
        li { background: #f8f9fa; margin: 5px 0; padding: 10px; border-left: 5px solid #3498db; display: flex; justify-content: space-between; align-items: center; }
        .search-box { background: #e8f4f8; padding: 15px; border-radius: 8px; margin-bottom: 20px; }
        .badge { font-size: 10px; font-weight: bold; padding: 3px 8px; border-radius: 10px; color: white; margin-left: 8px; white-space: nowrap; }
        .badge-1 { background: #e74c3c; }
        .badge-2 { background: #f39c12; }
        .badge-3 { background: #2ecc71; }
        .empty-msg { color: #999; font-style: italic; font-size: 13px; padding: 8px 0; }
        .subtitle { color: #7f8c8d; font-size: 13px; margin-top: -8px; }
    </style>
</head>
<body>

    <h1>🧠 Task Manager: Data Structures Dashboard</h1>
    <p>Interact with the HTTP client to watch Arrays, Queues, Stacks, Searching, and Sorting work in real-time.</p>
    <p class="subtitle">Array: {{ array|length }} task(s) &nbsp;|&nbsp; Queue: {{ queue|length }} waiting &nbsp;|&nbsp; Undo Stack: {{ stack|length }} deleted</p>

    <div class="card" style="margin-bottom: 20px;">
        <h3>📥 Step 1: Add Task to Incoming Queue</h3>
        <form action="/enqueue" method="POST" style="display: flex; gap: 10px; flex-wrap: wrap;">
            <input type="number" name="task_id" placeholder="Task ID (e.g. 101)" required style="padding: 8px;">
            <input type="text" name="title" placeholder="Task Title" required style="padding: 8px; flex-grow: 1;">
            <select name="priority" style="padding: 8px;">
                <option value="1">Priority 1 (High)</option>
                <option value="2">Priority 2 (Medium)</option>
                <option value="3">Priority 3 (Low)</option>
            </select>
            <button type="submit" class="btn">Enqueue Task</button>
        </form>
    </div>

    <div class="search-box">
        <h3>🔍 Search & 🔀 Sort Operations</h3>
        <form action="/search" method="POST" style="display: inline-block; margin-right: 20px;">
            <input type="number" name="search_id" placeholder="Search by ID" required style="padding: 8px;">
            <button type="submit" class="btn">Binary Search</button>
        </form>
        <a href="/sort" class="btn btn-success">Bubble Sort Array by Priority</a>
        <a href="/undo" class="btn btn-danger" style="float: right;">⏪ Undo Last Delete (Stack Pop)</a>

        {% if search_result %}
            <p style="margin-top: 10px; font-weight: bold; color: #2c3e50;">ℹ️ Search Result: {{ search_result }}</p>
        {% endif %}
    </div>

    <div class="container">

        <div class="card">
            <h3>👥 2. Incoming Queue (FIFO)</h3>
            <p><a href="/dequeue" class="btn">Process Next Task (Pop Left)</a></p>
            <ul>
                {% for task in queue %}
                    <li style="border-left-color: #f1c40f;">{{ task }} <span><span class="badge badge-{{ task.priority }}">P{{ task.priority }}</span> <span style="font-size: 11px; color: gray;">(Waiting)</span></span></li>
                {% else %}
                    <p class="empty-msg">Queue is empty — add a task above.</p>
                {% endfor %}
            </ul>
        </div>

        <div class="card">
            <h3>📋 3. Master Array (Random Access)</h3>
            <p style="font-size: 12px; color: gray;">Tasks currently live in memory storage.</p>
            <ul>
                {% for task in array %}
                    <li style="border-left-color: #2ecc71;">
                        {{ task }}
                        <span><span class="badge badge-{{ task.priority }}">P{{ task.priority }}</span>
                        <a href="/delete/{{ task.task_id }}" class="btn btn-danger" style="padding: 4px 8px; font-size: 12px;">Delete</a></span>
                    </li>
                {% else %}
                    <p class="empty-msg">Array is empty — process the queue to add tasks.</p>
                {% endfor %}
            </ul>
        </div>

        <div class="card">
            <h3>📚 4. Undo History Stack (LIFO)</h3>
            <p style="font-size: 12px; color: gray;">Top of stack is at the bottom (Last In).</p>
            <ul>
                {% for task in stack %}
                    <li style="border-left-color: #e74c3c;">{{ task }} <span class="badge badge-{{ task.priority }}">P{{ task.priority }}</span></li>
                {% else %}
                    <p class="empty-msg">No deleted tasks yet.</p>
                {% endfor %}
            </ul>
        </div>

    </div>

</body>
</html>
"""

if __name__ == '__main__':
    app.run(debug=True)