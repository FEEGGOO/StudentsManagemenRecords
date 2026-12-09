from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy.exc import IntegrityError

from config import Config
from models import db, Student

app = Flask(__name__)
app.config.from_object(Config)

CORS(app)
db.init_app(app)

VALID_STATUSES = ["Active", "Inactive", "Graduated", "On Leave"]
DUPLICATE_EMAIL = "A student with this email already exists."


def validate_student(data):
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()

    if not name or not email:
        return "Please enter both student name and email."

    if "@" not in email:
        return "Please enter a valid email address."

    try:
        gpa = float(data.get("gpa", 0))
    except (TypeError, ValueError):
        return "GPA must be a number."

    if gpa < 0 or gpa > 4:
        return "GPA must be between 0.0 and 4.0."

    if data.get("status", "Active") not in VALID_STATUSES:
        return "Invalid student status."

    return None


# READ: all students
@app.route("/api/students", methods=["GET"])
def get_students():
    students = Student.query.order_by(Student.id.asc()).all()
    return jsonify([s.to_dict() for s in students]), 200


# READ: one student
@app.route("/api/students/<int:id>", methods=["GET"])
def get_student(id):
    student = db.session.get(Student, id)
    if not student:
        return jsonify({"error": "Student not found"}), 404
    return jsonify(student.to_dict()), 200


# CREATE
@app.route("/api/students", methods=["POST"])
def create_student():
    data = request.get_json(silent=True) or {}

    error = validate_student(data)
    if error:
        return jsonify({"error": error}), 400

    student = Student(
        name=data["name"].strip(),
        email=data["email"].strip().lower(),
        major=data.get("major", "Computer Science"),
        gpa=float(data.get("gpa", 0)),
        status=data.get("status", "Active"),
    )

    try:
        db.session.add(student)
        db.session.commit()
        return jsonify(student.to_dict()), 201
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": DUPLICATE_EMAIL}), 409


# UPDATE
@app.route("/api/students/<int:id>", methods=["PUT"])
def update_student(id):
    student = db.session.get(Student, id)
    if not student:
        return jsonify({"error": "Student not found"}), 404

    data = request.get_json(silent=True) or {}

    error = validate_student(data)
    if error:
        return jsonify({"error": error}), 400

    student.name = data["name"].strip()
    student.email = data["email"].strip().lower()
    student.major = data.get("major", student.major)
    student.gpa = float(data.get("gpa", student.gpa))
    student.status = data.get("status", student.status)

    try:
        db.session.commit()
        return jsonify(student.to_dict()), 200
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": DUPLICATE_EMAIL}), 409


# DELETE
@app.route("/api/students/<int:id>", methods=["DELETE"])
def delete_student(id):
    student = db.session.get(Student, id)
    if not student:
        return jsonify({"error": "Student not found"}), 404

    db.session.delete(student)
    db.session.commit()
    return jsonify({"message": "Student deleted successfully"}), 200


# DASHBOARD stats
@app.route("/api/stats", methods=["GET"])
def get_stats():
    total = Student.query.count()
    active = Student.query.filter_by(status="Active").count()
    graduated = Student.query.filter_by(status="Graduated").count()
    avg = db.session.query(db.func.avg(Student.gpa)).scalar() or 0

    return jsonify({
        "totalStudents": total,
        "activeStudents": active,
        "graduated": graduated,
        "averageGpa": round(avg, 2),
    }), 200


def seed_data():
    if Student.query.count() > 0:
        return
    db.session.add_all([
        Student(name="Aline Uwimana", email="aline.uwimana@example.edu",
                major="Computer Science", gpa=3.85, status="Active"),
        Student(name="Jean-Luc Habimana", email="jl.habimana@example.edu",
                major="Data Science", gpa=3.62, status="Active"),
        Student(name="Diane Mukamana", email="diane.mukamana@example.edu",
                major="Electrical Engineering", gpa=3.91,
                status="Graduated"),
        Student(name="Eric Niyonzima", email="eric.niyonzima@example.edu",
                major="Business Analytics", gpa=2.95, status="On Leave"),
    ])
    db.session.commit()


with app.app_context():
    db.create_all()
    seed_data()


if __name__ == "__main__":
    app.run(debug=True, port=5000)
