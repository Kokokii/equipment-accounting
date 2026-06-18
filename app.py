import os
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, User, Department, Employee, Equipment, Assignment, Movement, WriteOff

app = Flask(__name__)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
os.makedirs(INSTANCE_DIR, exist_ok=True)

database_url = os.environ.get("DATABASE_URL")
if database_url and database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url or (
    "sqlite:///" + os.path.join(INSTANCE_DIR, "project.db")
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "diplom_secret_key_2026")

db.init_app(app)


def ensure_employee_columns():
    """SQLite create_all does not add new columns to an existing database."""
    table_exists = db.session.execute(
        db.text("SELECT name FROM sqlite_master WHERE type='table' AND name='employees'")
    ).first()
    if not table_exists:
        return

    employee_columns = {
        column["name"]
        for column in db.session.execute(db.text("PRAGMA table_info(employees)")).mappings()
    }
    columns_to_add = {
        "personnel_number": "VARCHAR(50)",
        "phone": "VARCHAR(50)",
        "email": "VARCHAR(120)",
        "hire_date": "VARCHAR(20)",
        "notes": "TEXT",
    }

    for column_name, column_type in columns_to_add.items():
        if column_name not in employee_columns:
            db.session.execute(db.text(f"ALTER TABLE employees ADD COLUMN {column_name} {column_type}"))

    db.session.commit()


def ensure_database_views():
    db.session.execute(db.text("DROP VIEW IF EXISTS assignment_details"))
    db.session.execute(db.text("""
        CREATE VIEW assignment_details AS
        SELECT
            assignments.id AS id,
            equipment.inventory_number AS equipment_inventory_number,
            equipment.name AS equipment_name,
            employees.last_name AS employee_last_name,
            employees.first_name AS employee_first_name,
            employees.middle_name AS employee_middle_name,
            employees.position AS employee_position,
            employees.phone AS employee_phone,
            employees.email AS employee_email,
            departments.name AS department_name,
            assignments.assignment_date AS assignment_date,
            assignments.comment AS comment
        FROM assignments
        JOIN equipment ON equipment.id = assignments.equipment_id
        JOIN employees ON employees.id = assignments.employee_id
        JOIN departments ON departments.id = assignments.department_id
    """))
    db.session.execute(db.text("DROP VIEW IF EXISTS employee_details"))
    db.session.execute(db.text("""
        CREATE VIEW employee_details AS
        SELECT
            employees.id AS id,
            employees.last_name AS last_name,
            employees.first_name AS first_name,
            employees.middle_name AS middle_name,
            employees.position AS position,
            departments.name AS department_name,
            employees.phone AS phone,
            employees.email AS email,
            employees.personnel_number AS personnel_number,
            employees.hire_date AS hire_date,
            employees.notes AS notes
        FROM employees
        JOIN departments ON departments.id = employees.department_id
    """))
    db.session.commit()


def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapped_view


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            session["user_id"] = user.id
            session["username"] = user.username
            return redirect(url_for("index"))

        flash("Неверный логин или пароль", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    departments_count = Department.query.count()
    employees_count = Employee.query.count()
    equipment_count = Equipment.query.count()
    write_off_count = WriteOff.query.count()

    return render_template(
        "index.html",
        departments_count=departments_count,
        employees_count=employees_count,
        equipment_count=equipment_count,
        write_off_count=write_off_count
    )


@app.route("/departments", methods=["GET", "POST"])
@login_required
def departments():
    if request.method == "POST":
        name = request.form.get("name")
        description = request.form.get("description")

        if name:
            existing = Department.query.filter_by(name=name).first()
            if not existing:
                new_department = Department(name=name, description=description)
                db.session.add(new_department)
                db.session.commit()

        return redirect(url_for("departments"))

    all_departments = Department.query.all()
    return render_template("departments.html", departments=all_departments)


@app.route("/departments/edit/<int:department_id>", methods=["GET", "POST"])
@login_required
def edit_department(department_id):
    department = Department.query.get_or_404(department_id)

    if request.method == "POST":
        department.name = request.form.get("name")
        department.description = request.form.get("description")
        db.session.commit()
        return redirect(url_for("departments"))

    return render_template("department_edit.html", department=department)


@app.route("/departments/delete/<int:department_id>")
@login_required
def delete_department(department_id):
    department = Department.query.get_or_404(department_id)
    db.session.delete(department)
    db.session.commit()
    return redirect(url_for("departments"))


@app.route("/employees", methods=["GET", "POST"])
@login_required
def employees():
    if request.method == "POST":
        last_name = request.form.get("last_name")
        first_name = request.form.get("first_name")
        middle_name = request.form.get("middle_name")
        position = request.form.get("position")
        personnel_number = request.form.get("personnel_number")
        phone = request.form.get("phone")
        email = request.form.get("email")
        hire_date = request.form.get("hire_date")
        notes = request.form.get("notes")
        department_id = request.form.get("department_id")

        if last_name and first_name and position and department_id:
            new_employee = Employee(
                last_name=last_name,
                first_name=first_name,
                middle_name=middle_name,
                position=position,
                personnel_number=personnel_number,
                phone=phone,
                email=email,
                hire_date=hire_date,
                notes=notes,
                department_id=int(department_id)
            )
            db.session.add(new_employee)
            db.session.commit()

        return redirect(url_for("employees"))

    all_employees = Employee.query.all()
    all_departments = Department.query.all()
    return render_template(
        "employees.html",
        employees=all_employees,
        departments=all_departments
    )


@app.route("/employees/edit/<int:employee_id>", methods=["GET", "POST"])
@login_required
def edit_employee(employee_id):
    employee = Employee.query.get_or_404(employee_id)
    all_departments = Department.query.all()

    if request.method == "POST":
        employee.last_name = request.form.get("last_name")
        employee.first_name = request.form.get("first_name")
        employee.middle_name = request.form.get("middle_name")
        employee.position = request.form.get("position")
        employee.personnel_number = request.form.get("personnel_number")
        employee.phone = request.form.get("phone")
        employee.email = request.form.get("email")
        employee.hire_date = request.form.get("hire_date")
        employee.notes = request.form.get("notes")
        employee.department_id = int(request.form.get("department_id"))
        db.session.commit()
        return redirect(url_for("employees"))

    return render_template(
        "employee_edit.html",
        employee=employee,
        departments=all_departments
    )


@app.route("/employees/delete/<int:employee_id>")
@login_required
def delete_employee(employee_id):
    employee = Employee.query.get_or_404(employee_id)
    db.session.delete(employee)
    db.session.commit()
    return redirect(url_for("employees"))


@app.route("/equipment", methods=["GET", "POST"])
@login_required
def equipment():
    if request.method == "POST":
        inventory_number = request.form.get("inventory_number")
        name = request.form.get("name")
        equipment_type = request.form.get("equipment_type")
        manufacturer = request.form.get("manufacturer")
        model = request.form.get("model")
        serial_number = request.form.get("serial_number")
        condition = request.form.get("condition")
        status = request.form.get("status")
        department_id = request.form.get("department_id")
        employee_id = request.form.get("employee_id")

        if inventory_number and name and equipment_type and department_id:
            existing = Equipment.query.filter_by(inventory_number=inventory_number).first()
            if not existing:
                new_equipment = Equipment(
                    inventory_number=inventory_number,
                    name=name,
                    equipment_type=equipment_type,
                    manufacturer=manufacturer,
                    model=model,
                    serial_number=serial_number,
                    condition=condition or "Исправна",
                    status=status or "В эксплуатации",
                    department_id=int(department_id),
                    employee_id=int(employee_id) if employee_id else None
                )
                db.session.add(new_equipment)
                db.session.commit()

        return redirect(url_for("equipment"))

    all_equipment = Equipment.query.all()
    all_departments = Department.query.all()
    all_employees = Employee.query.all()

    return render_template(
        "equipment.html",
        equipment_items=all_equipment,
        departments=all_departments,
        employees=all_employees
    )


@app.route("/equipment/edit/<int:equipment_id>", methods=["GET", "POST"])
@login_required
def edit_equipment(equipment_id):
    equipment_item = Equipment.query.get_or_404(equipment_id)
    all_departments = Department.query.all()
    all_employees = Employee.query.all()

    if request.method == "POST":
        equipment_item.inventory_number = request.form.get("inventory_number")
        equipment_item.name = request.form.get("name")
        equipment_item.equipment_type = request.form.get("equipment_type")
        equipment_item.manufacturer = request.form.get("manufacturer")
        equipment_item.model = request.form.get("model")
        equipment_item.serial_number = request.form.get("serial_number")
        equipment_item.condition = request.form.get("condition")
        equipment_item.status = request.form.get("status")
        equipment_item.department_id = int(request.form.get("department_id"))
        employee_id = request.form.get("employee_id")
        equipment_item.employee_id = int(employee_id) if employee_id else None

        db.session.commit()
        return redirect(url_for("equipment"))

    return render_template(
        "equipment_edit.html",
        equipment_item=equipment_item,
        departments=all_departments,
        employees=all_employees
    )


@app.route("/equipment/delete/<int:equipment_id>")
@login_required
def delete_equipment(equipment_id):
    equipment_item = Equipment.query.get_or_404(equipment_id)
    db.session.delete(equipment_item)
    db.session.commit()
    return redirect(url_for("equipment"))


@app.route("/assignment", methods=["GET", "POST"])
@login_required
def assignment():
    if request.method == "POST":
        equipment_id = request.form.get("equipment_id")
        employee_id = request.form.get("employee_id")
        department_id = request.form.get("department_id")
        assignment_date = request.form.get("assignment_date")
        comment = request.form.get("comment")

        if equipment_id and employee_id and department_id and assignment_date:
            new_assignment = Assignment(
                equipment_id=int(equipment_id),
                employee_id=int(employee_id),
                department_id=int(department_id),
                assignment_date=assignment_date,
                comment=comment
            )
            db.session.add(new_assignment)

            equipment_item = Equipment.query.get(int(equipment_id))
            equipment_item.employee_id = int(employee_id)
            equipment_item.department_id = int(department_id)
            equipment_item.status = "В эксплуатации"

            db.session.commit()

        return redirect(url_for("assignment"))

    all_equipment = Equipment.query.all()
    all_employees = Employee.query.all()
    all_departments = Department.query.all()
    all_assignments = Assignment.query.all()

    return render_template(
        "assignment.html",
        equipment_items=all_equipment,
        employees=all_employees,
        departments=all_departments,
        assignments=all_assignments
    )


@app.route("/movement", methods=["GET", "POST"])
@login_required
def movement():
    if request.method == "POST":
        equipment_id = request.form.get("equipment_id")
        from_department_id = request.form.get("from_department_id")
        to_department_id = request.form.get("to_department_id")
        movement_date = request.form.get("movement_date")
        comment = request.form.get("comment")

        if equipment_id and from_department_id and to_department_id and movement_date:
            new_movement = Movement(
                equipment_id=int(equipment_id),
                from_department_id=int(from_department_id),
                to_department_id=int(to_department_id),
                movement_date=movement_date,
                comment=comment
            )
            db.session.add(new_movement)

            equipment_item = Equipment.query.get(int(equipment_id))
            equipment_item.department_id = int(to_department_id)
            equipment_item.employee_id = None

            db.session.commit()

        return redirect(url_for("movement"))

    all_equipment = Equipment.query.all()
    all_departments = Department.query.all()
    all_movements = Movement.query.all()

    return render_template(
        "movement.html",
        equipment_items=all_equipment,
        departments=all_departments,
        movements=all_movements
    )


@app.route("/writeoff", methods=["GET", "POST"])
@login_required
def writeoff():
    if request.method == "POST":
        equipment_id = request.form.get("equipment_id")
        write_off_date = request.form.get("write_off_date")
        reason = request.form.get("reason")
        comment = request.form.get("comment")

        if equipment_id and write_off_date and reason:
            new_writeoff = WriteOff(
                equipment_id=int(equipment_id),
                write_off_date=write_off_date,
                reason=reason,
                comment=comment
            )
            db.session.add(new_writeoff)

            equipment_item = Equipment.query.get(int(equipment_id))
            equipment_item.status = "Списана"
            equipment_item.employee_id = None

            db.session.commit()

        return redirect(url_for("writeoff"))

    all_equipment = Equipment.query.all()
    all_writeoffs = WriteOff.query.all()

    return render_template(
        "writeoff.html",
        equipment_items=all_equipment,
        writeoffs=all_writeoffs
    )


def init_database():
    with app.app_context():
        db.create_all()
        ensure_employee_columns()
        ensure_database_views()

        admin_user = User.query.filter_by(username="admin").first()
        if not admin_user:
            admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
            admin_user = User(
                username="admin",
                password_hash=generate_password_hash(admin_password),
                role="admin"
            )
            db.session.add(admin_user)
            db.session.commit()


if __name__ == "__main__":
    init_database()
    app.run(debug=True)