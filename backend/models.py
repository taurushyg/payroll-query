from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default="user")  # user / admin
    must_change_password = db.Column(db.Boolean, default=False)
    department = db.Column(db.String(100), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "employee_id": self.employee_id,
            "name": self.name,
            "role": self.role,
            "must_change_password": self.must_change_password,
            "department": self.department,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        }


class Salary(db.Model):
    __tablename__ = "salaries"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.String(50), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(100), default="")
    month = db.Column(db.String(7), nullable=False)  # 格式: 2024-01
    base_salary = db.Column(db.Float, default=0)
    bonus = db.Column(db.Float, default=0)
    deduction = db.Column(db.Float, default=0)
    net_salary = db.Column(db.Float, default=0)
    upload_batch = db.Column(db.String(50), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "employee_id": self.employee_id,
            "name": self.name,
            "department": self.department,
            "month": self.month,
            "base_salary": self.base_salary,
            "bonus": self.bonus,
            "deduction": self.deduction,
            "net_salary": self.net_salary,
        }
