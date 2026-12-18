"""Public site and signed-in user area. Uses the session key 'uid' only."""
import re
import time
from collections import defaultdict
from functools import wraps

from flask import (Blueprint, Response, abort, flash, jsonify, redirect, render_template, request,
                   session, url_for)

import analyzer
from models import Analysis, Role, Skill, StoredFile, User, db

user_bp = Blueprint("user", __name__)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_attempts = defaultdict(list)  # (ip, email) -> timestamps; small brute-force guard


def login_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if not session.get("uid"):
            flash("Please sign in to continue.", "info")
            return redirect(url_for("user.login"))
        return view(*a, **kw)
    return wrapped


def _too_many(key):
    now = time.time()
    _attempts[key] = [t for t in _attempts[key] if now - t < 300]
    return len(_attempts[key]) >= 6


@user_bp.get("/")
def home():
    stats = {"users": User.query.count(), "analyses": Analysis.query.count(),
             "roles": Role.query.count(), "skills": Skill.query.count()}
    return render_template("user/home.html", stats=stats, roles=Role.query.order_by(Role.title).all())


@user_bp.get("/api/roles")
def api_roles():
    out = []
    for r in Role.query.order_by(Role.title).all():
        out.append({"id": r.id, "title": r.title, "icon": r.icon, "blurb": r.blurb,
                    "skills": [{"name": x.skill.name, "category": x.skill.category, "weight": x.weight}
                               for x in sorted(r.skills, key=lambda x: -x.weight)]})
    return jsonify(out)


@user_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()[:80]
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        if not name or not EMAIL_RE.match(email) or len(pw) < 8:
            flash("Enter your name, a valid email and a password of at least 8 characters.", "error")
        elif User.query.filter_by(email=email).first():
            flash("That email is already registered. Try signing in.", "error")
        else:
            u = User(name=name, email=email)
            u.set_password(pw)
            db.session.add(u)
            db.session.commit()
            session.clear()
            session["uid"] = u.id
            session.permanent = True
            return redirect(url_for("user.analyze"))
    return render_template("user/register.html")


@user_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        key = (request.remote_addr, email)
        u = User.query.filter_by(email=email).first()
        if _too_many(key):
            flash("Too many attempts. Wait a few minutes and try again.", "error")
        elif u and u.active and u.check_password(request.form.get("password", "")):
            session.clear()
            session["uid"] = u.id
            session.permanent = True
            return redirect(url_for("user.dashboard"))
        else:
            _attempts[key].append(time.time())
            flash("Wrong email or password, or the account is disabled.", "error")
    return render_template("user/login.html")


@user_bp.post("/logout")
def logout():
    session.pop("uid", None)
    return redirect(url_for("user.home"))


@user_bp.get("/dashboard")
@login_required
def dashboard():
    rows = (Analysis.query.filter_by(user_id=session["uid"]).order_by(Analysis.created_at.desc()).all())
    trend = [{"label": a.created_at.strftime("%d %b"), "match": a.match, "ats": a.ats} for a in reversed(rows[:12])]
    best = max((a.match for a in rows), default=0)
    return render_template("user/dashboard.html", rows=rows, trend=trend, best=best)


@user_bp.route("/analyze", methods=["GET", "POST"])
@login_required
def analyze():
    roles = Role.query.order_by(Role.title).all()
    if request.method == "POST":
        role = db.session.get(Role, request.form.get("role_id", type=int) or 0)
        if not role:
            flash("Choose a target role first.", "error")
            return render_template("user/analyze.html", roles=roles)
        up = request.files.get("resume")
        pasted = request.form.get("resume_text", "").strip()
        try:
            if up and up.filename:
                data = up.read()
                fname, mime = up.filename[:150], (up.mimetype or "application/octet-stream")[:80]
                text = analyzer.extract_text(fname, data)
            elif pasted:
                data, fname, mime = pasted.encode("utf8"), "pasted-resume.txt", "text/plain"
                text = analyzer.extract_text(fname, data)
            else:
                raise analyzer.ResumeError("Upload your resume or paste its text.")
        except analyzer.ResumeError as e:
            flash(str(e), "error")
            return render_template("user/analyze.html", roles=roles, picked=role.id)

        skills = Skill.query.all()
        found = analyzer.find_skills(text, skills)
        role_skills = [(x.skill, x.weight) for x in role.skills]
        match, matched, missing = analyzer.score_role(found, role_skills)
        review = analyzer.ats_review(text)
        role_ids = {s.id for s, _ in role_skills}
        extra = sorted(s.name for s in skills if s.id in found and s.id not in role_ids)
        result = {
            "role_title": role.title, "grade": analyzer.grade(match),
            "matched": matched, "missing": missing, "extra": extra,
            "total_weight": sum(w for _, w in role_skills),
            "got_weight": sum(w for s, w in role_skills if s.id in found),
            "categories": analyzer.category_coverage(role_skills, found),
            "ats": review, "roadmap": analyzer.roadmap(missing),
            "ranked": analyzer.rank_roles(found, Role.query.all())[:5],
            "skills_found": len(found),
        }
        f = StoredFile(filename=fname, mime=mime, size=len(data), data=data)
        db.session.add(f)
        db.session.flush()
        a = Analysis(user_id=session["uid"], role_id=role.id, file_id=f.id, match=match,
                     ats=review["score"], words=review["words"], result=result, done=[])
        db.session.add(a)
        db.session.commit()
        return redirect(url_for("user.result", aid=a.id))
    return render_template("user/analyze.html", roles=roles, picked=request.args.get("role", type=int))


def _own(aid):
    a = db.session.get(Analysis, aid)
    if not a or a.user_id != session["uid"]:
        abort(404)
    return a


@user_bp.get("/analysis/<int:aid>")
@login_required
def result(aid):
    a = _own(aid)
    return render_template("user/result.html", a=a, r=a.result)


@user_bp.post("/analysis/<int:aid>/progress")
@login_required
def progress(aid):
    a = _own(aid)
    body = request.get_json(silent=True) or {}
    skill, done = str(body.get("skill", ""))[:60], bool(body.get("done"))
    valid = {m["name"] for m in a.result.get("missing", [])}
    if skill not in valid:
        abort(400, "Unknown skill.")
    cur = set(a.done or [])
    cur.add(skill) if done else cur.discard(skill)
    a.done = sorted(cur)
    db.session.commit()
    return jsonify({"done": a.done})


@user_bp.post("/analysis/<int:aid>/delete")
@login_required
def delete(aid):
    a = _own(aid)
    if a.file:
        db.session.delete(a.file)
    db.session.delete(a)
    db.session.commit()
    flash("Analysis deleted.", "info")
    return redirect(url_for("user.dashboard"))


@user_bp.get("/file/<int:aid>")
@login_required
def download(aid):
    f = _own(aid).file
    if not f:
        abort(404)
    safe = re.sub(r"[^\w.\- ]", "_", f.filename)
    return Response(f.data, mimetype=f.mime, headers={"Content-Disposition": f'attachment; filename="{safe}"'})
