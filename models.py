from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, default="admin")


class Department(db.Model):
    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)
    description = db.Column(db.Text)

    employees = db.relationship("Employee", backref="department", lazy=True)
    equipment_items = db.relationship("Equipment", backref="department", lazy=True)


class Employee(db.Model):
    __tablename__ = "employees"

    id = db.Column(db.Integer, primary_key=True)
    last_name = db.Column(db.String(100), nullable=False)
    first_name = db.Column(db.String(100), nullable=False)
    middle_name = db.Column(db.String(100))
    position = db.Column(db.String(150), nullable=False)
    personnel_number = db.Column(db.String(50))
    phone = db.Column(db.String(50))
    email = db.Column(db.String(120))
    hire_date = db.Column(db.String(20))
    notes = db.Column(db.Text)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)

    equipment_items = db.relationship("Equipment", backref="employee", lazy=True)


class Equipment(db.Model):
    __tablename__ = "equipment"

    id = db.Column(db.Integer, primary_key=True)
    inventory_number = db.Column(db.String(100), unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    equipment_type = db.Column(db.String(100), nullable=False)
    manufacturer = db.Column(db.String(100))
    model = db.Column(db.String(100))
    serial_number = db.Column(db.String(100))
    condition = db.Column(db.String(50), nullable=False, default="Исправна")
    status = db.Column(db.String(50), nullable=False, default="В эксплуатации")

    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=True)


class Assignment(db.Model):
    __tablename__ = "assignments"

    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey("equipment.id"), nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    assignment_date = db.Column(db.String(20), nullable=False)
    comment = db.Column(db.Text)

    equipment = db.relationship("Equipment", backref="assignments", lazy=True)
    employee = db.relationship("Employee", backref="assignments", lazy=True)
    department = db.relationship("Department", backref="assignments", lazy=True)


class Movement(db.Model):
    __tablename__ = "movements"

    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey("equipment.id"), nullable=False)
    from_department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    to_department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    movement_date = db.Column(db.String(20), nullable=False)
    comment = db.Column(db.Text)

    equipment = db.relationship("Equipment", backref="movements", lazy=True)
    from_department = db.relationship("Department", foreign_keys=[from_department_id], lazy=True)
    to_department = db.relationship("Department", foreign_keys=[to_department_id], lazy=True)


class WriteOff(db.Model):
    __tablename__ = "write_offs"

    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey("equipment.id"), nullable=False)
    write_off_date = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.String(255), nullable=False)
    comment = db.Column(db.Text)

    equipment = db.relationship("Equipment", backref="writeoffs", lazy=True)
