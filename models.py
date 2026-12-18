"""Database models. Users and admins live in separate tables on purpose."""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    pw_hash = db.Column(db.String(255), nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    analyses = db.relationship("Analysis", backref="user", cascade="all, delete-orphan")

    def set_password(self, pw):
        self.pw_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.pw_hash, pw)


class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    pw_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, pw):
        self.pw_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.pw_hash, pw)


class Skill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), unique=True, nullable=False)
    category = db.Column(db.String(40), nullable=False)
    aliases = db.Column(db.String(255), default="")  # comma separated
    hours = db.Column(db.Integer, default=20)  # time needed to learn the basics
    hint = db.Column(db.String(255), default="")  # what to build or study

    def terms(self):
        out = [self.name] + [a.strip() for a in (self.aliases or "").split(",") if a.strip()]
        return out


class Role(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(80), unique=True, nullable=False)
    blurb = db.Column(db.String(255), default="")
    icon = db.Column(db.String(8), default="*")
    skills = db.relationship("RoleSkill", backref="role", cascade="all, delete-orphan")


class RoleSkill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey("role.id"), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey("skill.id"), nullable=False)
    weight = db.Column(db.Integer, default=2)  # 1 nice to have, 2 expected, 3 core
    skill = db.relationship("Skill")


class StoredFile(db.Model):
    """Uploaded resumes are stored inside the database so they survive redeploys."""
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(160), nullable=False)
    mime = db.Column(db.String(80), nullable=False)
    size = db.Column(db.Integer, default=0)
    data = db.Column(db.LargeBinary, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Analysis(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    role_id = db.Column(db.Integer, db.ForeignKey("role.id"))
    file_id = db.Column(db.Integer, db.ForeignKey("stored_file.id"))
    match = db.Column(db.Integer, default=0)       # % of target role covered
    ats = db.Column(db.Integer, default=0)         # resume quality score
    words = db.Column(db.Integer, default=0)
    result = db.Column(db.JSON, default=dict)      # full breakdown shown on the result page
    done = db.Column(db.JSON, default=list)        # roadmap skills the user ticked off
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    role = db.relationship("Role")
    file = db.relationship("StoredFile")
