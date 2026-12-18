"""Admin console. Separate login, separate table, separate session key ('admin_id')."""
import csv
import io
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from functools import wraps

from flask import (Blueprint, Response, abort, flash, redirect, render_template, request, session, url_for)

from models import Admin, Analysis, Role, RoleSkill, Skill, StoredFile, User, db

admin_bp = Blueprint("admin", __name__)
_attempts = defaultdict(list)


def admin_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if not session.get("admin_id"):
            return redirect(url_for("admin.login"))
        return view(*a, **kw)
    return wrapped


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        key = request.remote_addr
        now = time.time()
        _attempts[key] = [t for t in _attempts[key] if now - t < 300]
        adm = Admin.query.filter_by(email=email).first()
        if len(_attempts[key]) >= 5:
            flash("Too many attempts. Wait five minutes.", "error")
        elif adm and adm.check_password(request.form.get("password", "")):
            session.clear()
            session["admin_id"] = adm.id
            session.permanent = False
            return redirect(url_for("admin.dashboard"))
        else:
            _attempts[key].append(now)
            flash("Invalid admin credentials.", "error")
    return render_template("admin/login.html")


@admin_bp.post("/logout")
def logout():
    session.pop("admin_id", None)
    return redirect(url_for("admin.login"))


def _days(n):
    today = datetime.utcnow().date()
    return [today - timedelta(days=i) for i in range(n - 1, -1, -1)]


@admin_bp.get("/")
@admin_required
def dashboard():
    analyses = Analysis.query.all()
    users = User.query.all()
    days = _days(14)
    signups = Counter(u.created_at.date() for u in users)
    runs = Counter(a.created_at.date() for a in analyses)
    role_counts = Counter(a.role.title for a in analyses if a.role)
    gaps = Counter(m["name"] for a in analyses for m in a.result.get("missing", []))
    buckets = [0, 0, 0, 0]
    for a in analyses:
        buckets[min(a.match // 25, 3)] += 1
    size = db.session.query(db.func.coalesce(db.func.sum(StoredFile.size), 0)).scalar()
    data = {
        "labels": [d.strftime("%d %b") for d in days],
        "signups": [signups.get(d, 0) for d in days],
        "runs": [runs.get(d, 0) for d in days],
        "roles": role_counts.most_common(6),
        "gaps": gaps.most_common(8),
        "buckets": buckets,
    }
    stats = {
        "users": len(users), "active": sum(1 for u in users if u.active), "analyses": len(analyses),
        "avg_match": round(sum(a.match for a in analyses) / len(analyses)) if analyses else 0,
        "avg_ats": round(sum(a.ats for a in analyses) / len(analyses)) if analyses else 0,
        "storage_mb": round(size / 1048576, 2),
    }
    recent = Analysis.query.order_by(Analysis.created_at.desc()).limit(6).all()
    return render_template("admin/dashboard.html", stats=stats, data=data, recent=recent)


# ---------------- roles ----------------
@admin_bp.get("/roles")
@admin_required
def roles():
    return render_template("admin/roles.html", roles=Role.query.order_by(Role.title).all())


@admin_bp.route("/roles/new", methods=["GET", "POST"])
@admin_bp.route("/roles/<int:rid>/edit", methods=["GET", "POST"])
@admin_required
def role_edit(rid=None):
    role = db.session.get(Role, rid) if rid else None
    if rid and not role:
        abort(404)
    skills = Skill.query.order_by(Skill.category, Skill.name).all()
    if request.method == "POST":
        title = request.form.get("title", "").strip()[:80]
        if not title:
            flash("A role needs a title.", "error")
        else:
            clash = Role.query.filter(Role.title == title, Role.id != (role.id if role else 0)).first()
            if clash:
                flash("A role with that title already exists.", "error")
            else:
                if not role:
                    role = Role()
                    db.session.add(role)
                role.title = title
                role.blurb = request.form.get("blurb", "").strip()[:255]
                role.icon = (request.form.get("icon", "").strip() or title[:2]).upper()[:8]
                db.session.flush()
                RoleSkill.query.filter_by(role_id=role.id).delete()
                for s in skills:
                    w = request.form.get(f"w_{s.id}", type=int) or 0
                    if 1 <= w <= 3:
                        db.session.add(RoleSkill(role_id=role.id, skill_id=s.id, weight=w))
                db.session.commit()
                flash("Role saved.", "ok")
                return redirect(url_for("admin.roles"))
    weights = {x.skill_id: x.weight for x in role.skills} if role else {}
    return render_template("admin/role_form.html", role=role, skills=skills, weights=weights)


@admin_bp.post("/roles/<int:rid>/delete")
@admin_required
def role_delete(rid):
    role = db.session.get(Role, rid) or abort(404)
    for a in Analysis.query.filter_by(role_id=rid).all():
        a.role_id = None
    db.session.delete(role)
    db.session.commit()
    flash("Role deleted.", "ok")
    return redirect(url_for("admin.roles"))


# ---------------- skills ----------------
@admin_bp.get("/skills")
@admin_required
def skills():
    q = request.args.get("q", "").strip().lower()
    rows = Skill.query.order_by(Skill.category, Skill.name).all()
    if q:
        rows = [s for s in rows if q in s.name.lower() or q in s.category.lower()]
    return render_template("admin/skills.html", skills=rows, q=q)


@admin_bp.route("/skills/new", methods=["GET", "POST"])
@admin_bp.route("/skills/<int:sid>/edit", methods=["GET", "POST"])
@admin_required
def skill_edit(sid=None):
    s = db.session.get(Skill, sid) if sid else None
    if sid and not s:
        abort(404)
    if request.method == "POST":
        name = request.form.get("name", "").strip()[:60]
        cat = request.form.get("category", "").strip()[:40]
        if not name or not cat:
            flash("Name and category are required.", "error")
        elif Skill.query.filter(Skill.name == name, Skill.id != (s.id if s else 0)).first():
            flash("That skill already exists.", "error")
        else:
            s = s or Skill()
            s.name, s.category = name, cat
            s.aliases = re.sub(r"\s*,\s*", ", ", request.form.get("aliases", "").strip())[:255]
            s.hours = max(1, min(request.form.get("hours", type=int) or 20, 300))
            s.hint = request.form.get("hint", "").strip()[:255]
            db.session.add(s)
            db.session.commit()
            flash("Skill saved. New analyses will use it.", "ok")
            return redirect(url_for("admin.skills"))
    return render_template("admin/skill_form.html", s=s)


@admin_bp.post("/skills/<int:sid>/delete")
@admin_required
def skill_delete(sid):
    s = db.session.get(Skill, sid) or abort(404)
    RoleSkill.query.filter_by(skill_id=sid).delete()
    db.session.delete(s)
    db.session.commit()
    flash("Skill deleted.", "ok")
    return redirect(url_for("admin.skills"))


# ---------------- users ----------------
@admin_bp.get("/users")
@admin_required
def users():
    q = request.args.get("q", "").strip().lower()
    rows = User.query.order_by(User.created_at.desc()).all()
    if q:
        rows = [u for u in rows if q in u.email.lower() or q in u.name.lower()]
    counts = dict(db.session.query(Analysis.user_id, db.func.count(Analysis.id)).group_by(Analysis.user_id).all())
    return render_template("admin/users.html", users=rows, counts=counts, q=q)


@admin_bp.post("/users/<int:uid>/toggle")
@admin_required
def user_toggle(uid):
    u = db.session.get(User, uid) or abort(404)
    u.active = not u.active
    db.session.commit()
    flash(f"{u.name} is now {'active' if u.active else 'disabled'}.", "ok")
    return redirect(request.referrer or url_for("admin.users"))


@admin_bp.post("/users/<int:uid>/delete")
@admin_required
def user_delete(uid):
    u = db.session.get(User, uid) or abort(404)
    for a in u.analyses:
        if a.file:
            db.session.delete(a.file)
    db.session.delete(u)
    db.session.commit()
    flash("User and their data deleted.", "ok")
    return redirect(url_for("admin.users"))


# ---------------- analyses ----------------
@admin_bp.get("/analyses")
@admin_required
def analyses():
    q = Analysis.query.order_by(Analysis.created_at.desc())
    rid = request.args.get("role", type=int)
    if rid:
        q = q.filter_by(role_id=rid)
    low = request.args.get("max", type=int)
    if low is not None:
        q = q.filter(Analysis.match <= low)
    return render_template("admin/analyses.html", rows=q.limit(300).all(), roles=Role.query.order_by(Role.title).all(),
                           rid=rid, low=low)


@admin_bp.get("/analyses/<int:aid>")
@admin_required
def analysis_view(aid):
    a = db.session.get(Analysis, aid) or abort(404)
    return render_template("admin/analysis.html", a=a, r=a.result)


@admin_bp.post("/analyses/<int:aid>/delete")
@admin_required
def analysis_delete(aid):
    a = db.session.get(Analysis, aid) or abort(404)
    if a.file:
        db.session.delete(a.file)
    db.session.delete(a)
    db.session.commit()
    flash("Analysis deleted.", "ok")
    return redirect(url_for("admin.analyses"))


@admin_bp.get("/file/<int:aid>")
@admin_required
def file_download(aid):
    a = db.session.get(Analysis, aid) or abort(404)
    if not a.file:
        abort(404)
    safe = re.sub(r"[^\w.\- ]", "_", a.file.filename)
    return Response(a.file.data, mimetype=a.file.mime, headers={"Content-Disposition": f'attachment; filename="{safe}"'})


@admin_bp.get("/export.csv")
@admin_required
def export():
    def cell(v):
        s = "" if v is None else str(v)
        return "'" + s if s[:1] in "=+-@" else s

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "date", "user", "email", "role", "match_pct", "resume_score", "words", "top_gaps"])
    for a in Analysis.query.order_by(Analysis.created_at.desc()).all():
        gaps = "; ".join(m["name"] for m in a.result.get("missing", [])[:5])
        w.writerow([a.id, a.created_at.strftime("%Y-%m-%d %H:%M"), cell(a.user.name), cell(a.user.email),
                    cell(a.role.title if a.role else "deleted role"), a.match, a.ats, a.words, cell(gaps)])
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=skillsprint-analyses.csv"})
