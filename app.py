from flask import Flask, jsonify, request
from datetime import datetime

app = Flask(__name__)

# In-memory task storage
tasks = [
    {"id": 1, "title": "Learn Kubernetes", "status": "in-progress"},
    {"id": 2, "title": "Build Jenkins Pipeline", "status": "completed"},
    {"id": 3, "title": "Master SRE concepts", "status": "in-progress"}
]

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }), 200

@app.route('/tasks', methods=['GET'])
def get_tasks():
    return jsonify({
        "tasks": tasks,
        "count": len(tasks)
    }), 200

@app.route('/tasks/<int:task_id>', methods=['GET'])
def get_task(task_id):
    task = next((t for t in tasks if t['id'] == task_id), None)
    if task:
        return jsonify(task), 200
    return jsonify({"error": "Task not found"}), 404

@app.route('/tasks', methods=['POST'])
def create_task():
    data = request.get_json()
    new_task = {
        "id": len(tasks) + 1,
        "title": data.get('title'),
        "status": "pending"
    }
    tasks.append(new_task)
    return jsonify(new_task), 201

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
