from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
import os
import csv
import pandas as pd
import subprocess
import sys

app = Flask(__name__)
CORS(app)

# -------------------------------------------------------------
# NO CACHE
# -------------------------------------------------------------
@app.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# -------------------------------------------------------------
# PATHS
# -------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(BASE_DIR, "images")
CSV_FILE = os.path.join(BASE_DIR, "students.csv")
FLAG_FILE = os.path.join(BASE_DIR, "reload.flag")
ATTENDANCE_SCRIPT = os.path.join(BASE_DIR, "attendance.py")

# -------------------------------------------------------------
# HOME
# -------------------------------------------------------------
@app.route("/")
def home():
    return render_template("index.html")

# -------------------------------------------------------------
# INIT FILES
# -------------------------------------------------------------
os.makedirs(IMAGE_DIR, exist_ok=True)

if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Name", "ParentPhone", "ParentEmail"])

# -------------------------------------------------------------
# ADD STUDENT
# -------------------------------------------------------------
@app.route("/add_student", methods=["POST"])
def add_student():
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    email = request.form.get("email", "").strip()
    photo = request.files.get("photo")

    if not all([name, phone, email, photo]):
        return "All fields are required", 400

    df = pd.read_csv(CSV_FILE)
    if name in df["Name"].values:
        return f"{name} already exists", 409

    photo.save(os.path.join(IMAGE_DIR, f"{name}.jpg"))
    df.loc[len(df)] = [name, phone, email]
    df.to_csv(CSV_FILE, index=False)

    return f"{name} added successfully"

# -------------------------------------------------------------
# LIST STUDENTS
# -------------------------------------------------------------
@app.route("/students")
def students():
    df = pd.read_csv(CSV_FILE)
    return jsonify(df["Name"].tolist())

# -------------------------------------------------------------
# UPDATE STUDENT ✅ FIXED
# -------------------------------------------------------------
@app.route("/update_student", methods=["POST"])
def update_student():
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    email = request.form.get("email", "").strip()

    if not name:
        return "Student name required", 400

    df = pd.read_csv(CSV_FILE)

    if name not in df["Name"].values:
        return "Student not found", 404

    if phone:
        df.loc[df["Name"] == name, "ParentPhone"] = phone
    if email:
        df.loc[df["Name"] == name, "ParentEmail"] = email

    df.to_csv(CSV_FILE, index=False)
    return f"{name} updated successfully"

# -------------------------------------------------------------
# DELETE STUDENT
# -------------------------------------------------------------
@app.route("/delete_student", methods=["POST"])
def delete_student():
    data = request.get_json()
    name = data.get("name", "").strip()

    if not name:
        return jsonify({"message": "Name required"}), 400

    df = pd.read_csv(CSV_FILE)
    if name not in df["Name"].values:
        return jsonify({"message": "Student not found"}), 404

    img = os.path.join(IMAGE_DIR, f"{name}.jpg")
    if os.path.exists(img):
        os.remove(img)

    df = df[df["Name"] != name]
    df.to_csv(CSV_FILE, index=False)

    return jsonify({"message": f"{name} deleted"})

# -------------------------------------------------------------
# START ATTENDANCE
# -------------------------------------------------------------
@app.route("/start-attendance", methods=["POST"])
def start_attendance():
    lecture = request.form.get("lecture", "Unnamed")

    with open(FLAG_FILE, "w") as f:
        f.write("start")

    subprocess.Popen(
        [sys.executable, ATTENDANCE_SCRIPT, lecture],
        cwd=BASE_DIR
    )

    return jsonify({
        "status": "success",
        "message": f"Attendance started for {lecture}"
    })

# -------------------------------------------------------------
# DOWNLOAD
# -------------------------------------------------------------
@app.route("/download/<filename>")
def download(filename):
    return send_from_directory(BASE_DIR, filename, as_attachment=True)

# -------------------------------------------------------------
# RUN
# -------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True, threaded=True)
