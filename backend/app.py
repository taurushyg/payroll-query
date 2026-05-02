import os
import jwt
import datetime
import uuid
from functools import wraps
from openpyxl import load_workbook, Workbook
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from config import Config
from models import db, User, Salary

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)
db.init_app(app)


# ---------- 工具函数 ----------

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        if not token:
            return jsonify({"msg": "缺少认证令牌"}), 401
        try:
            data = jwt.decode(token, Config.JWT_SECRET, algorithms=["HS256"])
            current_user = User.query.get(data["user_id"])
            if not current_user:
                return jsonify({"msg": "用户不存在"}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({"msg": "令牌已过期，请重新登录"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"msg": "无效令牌"}), 401
        return f(current_user, *args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        if not token:
            return jsonify({"msg": "缺少认证令牌"}), 401
        try:
            data = jwt.decode(token, Config.JWT_SECRET, algorithms=["HS256"])
            current_user = User.query.get(data["user_id"])
            if not current_user or current_user.role != "admin":
                return jsonify({"msg": "需要管理员权限"}), 403
        except jwt.ExpiredSignatureError:
            return jsonify({"msg": "令牌已过期"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"msg": "无效令牌"}), 401
        return f(current_user, *args, **kwargs)
    return decorated


# ---------- 模板下载 ----------

@app.route("/api/template", methods=["GET"])
def download_template():
    wb = Workbook()
    ws = wb.active
    ws.title = "工资表模板"
    ws.append(["工号", "姓名", "部门", "基本工资", "绩效奖金", "社保扣除", "实发工资", "月份"])
    ws.append(["E001", "张三", "技术部", 15000, 3000, 1200, 16800, "2026-04"])
    ws.append(["E002", "李四", "市场部", 12000, 2500, 960, 13540, "2026-04"])

    # 设置列宽
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 14

    filepath = os.path.join(Config.UPLOAD_FOLDER, "template.xlsx")
    wb.save(filepath)
    return send_file(filepath, as_attachment=True, download_name="工资表模板.xlsx")


# ---------- 认证 API ----------

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    employee_id = data.get("employee_id", "").strip()
    password = data.get("password", "")

    if not employee_id or not password:
        return jsonify({"msg": "请输入工号和密码"}), 400

    user = User.query.filter_by(employee_id=employee_id).first()
    if not user or not user.check_password(password):
        return jsonify({"msg": "工号或密码错误"}), 401

    token = jwt.encode(
        {
            "user_id": user.id,
            "role": user.role,
            "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=Config.JWT_EXPIRATION_HOURS),
        },
        Config.JWT_SECRET,
        algorithm="HS256",
    )

    return jsonify({
        "token": token,
        "user": user.to_dict(),
    })


# ---------- 工资查询 API ----------

@app.route("/api/change-password", methods=["POST"])
@token_required
def change_password(current_user):
    data = request.get_json()
    new_password = data.get("new_password", "")
    if not new_password or len(new_password) < 4:
        return jsonify({"msg": "密码长度不能少于4位"}), 400
    current_user.set_password(new_password)
    current_user.must_change_password = False
    db.session.commit()
    return jsonify({"msg": "密码修改成功"})


@app.route("/api/salary", methods=["GET"])
@token_required
def get_salary(current_user):
    month = request.args.get("month", "")
    emp_id = request.args.get("employee_id", "")

    # 管理员可查看所有员工，普通用户只能看自己
    if current_user.role == "admin":
        query = Salary.query
        if emp_id:
            query = query.filter_by(employee_id=emp_id)
    else:
        query = Salary.query.filter_by(employee_id=current_user.employee_id)

    if month:
        query = query.filter_by(month=month)

    salaries = query.order_by(Salary.month.desc()).all()
    return jsonify({"data": [s.to_dict() for s in salaries]})


# ---------- 管理员 API ----------

@app.route("/api/admin/upload", methods=["POST"])
@admin_required
def upload_excel(current_user):
    if "file" not in request.files:
        return jsonify({"msg": "请选择文件"}), 400

    file = request.files["file"]
    if not file.filename.endswith((".xlsx", ".xls")):
        return jsonify({"msg": "仅支持 .xlsx 格式"}), 400

    # 保存文件
    filename = f"{uuid.uuid4().hex}_{file.filename}"
    filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
    file.save(filepath)

    # 解析 Excel
    try:
        wb = load_workbook(filepath, read_only=True)
        ws = wb.active

        # 读取表头，建立列映射
        headers = [str(cell.value).strip() if cell.value else "" for cell in next(ws.iter_rows(min_row=1, max_row=1))]

        column_map = {}
        keywords = {
            "employee_id": ["工号", "员工编号", "员工工号"],
            "name": ["姓名", "名字"],
            "department": ["部门", "科室"],
            "month": ["月份", "发放月份", "工资月份"],
            "base_salary": ["基本工资", "基础工资", "底薪"],
            "bonus": ["绩效奖金", "奖金", "绩效"],
            "deduction": ["社保扣除", "社保", "扣除", "扣款"],
            "net_salary": ["实发工资", "实发", "应发", "到手"],
        }

        for key, kws in keywords.items():
            for i, h in enumerate(headers):
                if any(kw in h for kw in kws):
                    column_map[key] = i
                    break

        if "employee_id" not in column_map:
            return jsonify({"msg": "Excel 中未找到'工号'列"}), 400

        # 逐行解析
        batch_id = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        count = 0
        errors = []

        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            try:
                emp_id = str(row[column_map.get("employee_id", -1)] or "").strip()
                if not emp_id:
                    continue

                month_val = str(row[column_map.get("month", -1)] or "").strip() if "month" in column_map else ""
                # 尝试格式化月份为 YYYY-MM
                if month_val:
                    try:
                        if isinstance(row[column_map["month"]], datetime.datetime):
                            month_val = row[column_map["month"]].strftime("%Y-%m")
                        else:
                            # 尝试解析各种格式
                            for fmt in ("%Y-%m", "%Y/%m", "%Y年%m月"):
                                try:
                                    month_val = datetime.datetime.strptime(month_val, fmt).strftime("%Y-%m")
                                    break
                                except ValueError:
                                    continue
                    except Exception:
                        pass

                def safe_float(val):
                    if val is None:
                        return 0.0
                    try:
                        return float(val)
                    except (ValueError, TypeError):
                        return 0.0

                emp_name = str(row[column_map.get("name", -1)] or "").strip()
                emp_dept = str(row[column_map.get("department", -1)] or "").strip()

                salary = Salary(
                    employee_id=emp_id,
                    name=emp_name,
                    department=emp_dept,
                    month=month_val,
                    base_salary=safe_float(row[column_map.get("base_salary", -1)]),
                    bonus=safe_float(row[column_map.get("bonus", -1)]),
                    deduction=safe_float(row[column_map.get("deduction", -1)]),
                    net_salary=safe_float(row[column_map.get("net_salary", -1)]),
                    upload_batch=batch_id,
                )
                db.session.add(salary)

                # 自动创建员工账号（工号即账号，初始密码也是工号，强制改密）
                if not User.query.filter_by(employee_id=emp_id).first():
                    user = User(employee_id=emp_id, name=emp_name, role="user", department=emp_dept, must_change_password=True)
                    user.set_password(emp_id)
                    db.session.add(user)

                count += 1
            except Exception as e:
                errors.append(f"第{row_idx}行: {str(e)}")

        db.session.commit()
        wb.close()

        msg = f"成功导入 {count} 条记录"
        if errors:
            msg += f"，{len(errors)} 行有错误"

        return jsonify({"msg": msg, "count": count, "errors": errors[:10]})

    except Exception as e:
        return jsonify({"msg": f"解析Excel失败: {str(e)}"}), 500


@app.route("/api/admin/users", methods=["GET"])
@admin_required
def get_users(current_user):
    users = User.query.order_by(User.id).all()
    return jsonify({"data": [u.to_dict() for u in users]})


@app.route("/api/admin/users", methods=["POST"])
@admin_required
def create_user(current_user):
    data = request.get_json()
    employee_id = data.get("employee_id", "").strip()
    name = data.get("name", "").strip()
    password = data.get("password", "")
    role = data.get("role", "user")
    department = data.get("department", "").strip()

    if not employee_id or not name or not password:
        return jsonify({"msg": "工号、姓名和密码不能为空"}), 400

    if User.query.filter_by(employee_id=employee_id).first():
        return jsonify({"msg": "该工号已存在"}), 400

    user = User(employee_id=employee_id, name=name, role=role, department=department)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({"msg": "用户创建成功", "data": user.to_dict()})


@app.route("/api/admin/users/<int:user_id>", methods=["PUT"])
@admin_required
def update_user(current_user, user_id):
    user = User.query.get_or_404(user_id)
    data = request.get_json()

    if "name" in data:
        user.name = data["name"].strip()
    if "department" in data:
        user.department = data["department"].strip()
    if "role" in data:
        user.role = data["role"]
    if "password" in data and data["password"]:
        user.set_password(data["password"])

    db.session.commit()
    return jsonify({"msg": "更新成功", "data": user.to_dict()})


@app.route("/api/admin/users/<int:user_id>", methods=["DELETE"])
@admin_required
def delete_user(current_user, user_id):
    if current_user.id == user_id:
        return jsonify({"msg": "不能删除自己"}), 400
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    return jsonify({"msg": "删除成功"})


# ---------- 初始化 ----------

def init_db():
    db.create_all()
    # 创建默认管理员
    if not User.query.filter_by(employee_id="admin").first():
        admin = User(employee_id="admin", name="管理员", role="admin", department="系统")
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()
        print("已创建默认管理员: 工号 admin, 密码 admin123")


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True, port=5001)
