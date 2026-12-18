import io, os, re, tempfile
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["ADMIN_EMAIL"] = "boss@x.com"; os.environ["ADMIN_PASSWORD"] = "Passw0rd!!"
import pytest
from app import app
from models import Analysis, Role, Skill, db

RESUME = """Asha Rao  asha@example.com  +91 98765 43210  github.com/asha
Summary: BCA student focused on data and AI.
Education: BCA (AI and DS), 2027.
Projects
Built a face mask detection system using Python, TensorFlow, Keras and a CNN, reaching 96% accuracy on 5000 images.
Developed a Streamlit dashboard with Pandas and NumPy, and deployed it with Docker and Git.
Designed SQL queries in MySQL and analyzed sales data with Matplotlib for 20 stakeholders.
Skills: Python, SQL, Machine Learning, Deep Learning, Excel, Communication, Teamwork
Experience: Internship, implemented a REST API in Flask and improved response time by 35%. Created unit tests with pytest.
Certifications: Google Data Analytics course, Coursera machine learning course.
""" + "filler words to pad the resume length " * 6

def tok(client, url):
    r = client.get(url); m = re.search(r'name="_csrf" value="([^"]+)"', r.get_data(as_text=True)); return m.group(1)

@pytest.fixture
def c():
    app.config["TESTING"] = True
    with app.test_client() as cl: yield cl

def test_public_pages(c):
    for u in ["/", "/login", "/register", "/api/roles", "/healthz", "/admin/login"]:
        assert c.get(u).status_code == 200
    assert len(c.get("/api/roles").json) == 9
    assert c.get("/dashboard").status_code == 302 and c.get("/admin/").status_code == 302

def test_csrf_blocks(c):
    assert c.post("/login", data={"email": "a@b.c", "password": "x"}).status_code == 400

def test_user_flow(c):
    t = tok(c, "/register")
    r = c.post("/register", data={"_csrf": t, "name": "Asha Rao", "email": "asha@example.com", "password": "short"})
    assert b"at least 8" in r.data
    r = c.post("/register", data={"_csrf": t, "name": "Asha Rao", "email": "asha@example.com", "password": "longenough1"}, follow_redirects=True)
    assert b"Analyse your resume" in r.data
    t = tok(c, "/analyze")
    ml = Role.query.filter_by(title="Machine Learning Engineer").first().id if False else None
    with app.app_context():
        ml = Role.query.filter_by(title="Machine Learning Engineer").first().id
    # too short
    r = c.post("/analyze", data={"_csrf": t, "role_id": ml, "resume_text": "tiny"})
    assert b"too little readable text" in r.data
    # wrong type
    r = c.post("/analyze", data={"_csrf": t, "role_id": ml, "resume": (io.BytesIO(b"x"), "a.exe")}, content_type="multipart/form-data")
    assert b"PDF, DOCX or TXT" in r.data
    # real analysis, file upload
    r = c.post("/analyze", data={"_csrf": t, "role_id": ml, "resume": (io.BytesIO(RESUME.encode()), "resume.txt")}, content_type="multipart/form-data")
    assert r.status_code == 302
    page = c.get(r.headers["Location"]).get_data(as_text=True)
    assert "Machine Learning Engineer" in page and "What-if simulator" in page
    with app.app_context():
        a = Analysis.query.first()
        print("match", a.match, "ats", a.ats, "found", a.result["skills_found"], "missing", [m["name"] for m in a.result["missing"]])
        assert a.match >= 60 and a.ats >= 70 and a.file.size > 100
        aid = a.id
    # progress save
    miss = a.result["missing"][0]["name"]
    r = c.post(f"/analysis/{aid}/progress", json={"skill": miss, "done": True}, headers={"X-CSRF-Token": t})
    assert r.json["done"] == [miss]
    assert c.post(f"/analysis/{aid}/progress", json={"skill": "Nope", "done": True}, headers={"X-CSRF-Token": t}).status_code == 400
    assert c.get("/dashboard").status_code == 200
    assert c.get(f"/file/{aid}").data.startswith(b"Asha")
    # another user cannot see it
    with app.test_client() as c2:
        t2 = tok(c2, "/register")
        c2.post("/register", data={"_csrf": t2, "name": "B", "email": "b@example.com", "password": "longenough1"})
        assert c2.get(f"/analysis/{aid}").status_code == 404 and c2.get(f"/file/{aid}").status_code == 404
        assert c2.get("/admin/").status_code == 302

def test_admin_flow(c):
    assert c.post("/admin/login", data={"_csrf": tok(c, "/admin/login"), "email": "boss@x.com", "password": "bad"}).status_code == 200
    t = tok(c, "/admin/login")
    c.post("/admin/login", data={"_csrf": t, "email": "boss@x.com", "password": "Passw0rd!!"})
    for u in ["/admin/", "/admin/roles", "/admin/skills", "/admin/users", "/admin/analyses", "/admin/roles/new", "/admin/skills/new", "/admin/export.csv"]:
        assert c.get(u).status_code == 200, u
    assert b"Asha Rao" in c.get("/admin/export.csv").data
    t = tok(c, "/admin/skills/new")
    c.post("/admin/skills/new", data={"_csrf": t, "name": "Rust", "category": "Programming", "aliases": "rustlang", "hours": "40", "hint": "x"})
    with app.app_context():
        rust = Skill.query.filter_by(name="Rust").first(); assert rust
    t = tok(c, "/admin/roles/new")
    form = {"_csrf": t, "title": "Systems Dev", "blurb": "b", "icon": "SD", f"w_{rust.id}": "3"}
    c.post("/admin/roles/new", data=form)
    with app.app_context():
        r = Role.query.filter_by(title="Systems Dev").first(); assert r and len(r.skills) == 1
    with app.app_context():
        aid = Analysis.query.first().id
    assert c.get(f"/admin/analyses/{aid}").status_code == 200 and c.get(f"/admin/file/{aid}").status_code == 200
    c.post("/admin/users/1/toggle", data={"_csrf": t})
    with app.app_context():
        from models import User
        assert User.query.get(1).active is False
    # disabled user cannot sign in
    with app.test_client() as c3:
        rr = c3.post("/login", data={"_csrf": tok(c3, "/login"), "email": "asha@example.com", "password": "longenough1"})
        assert b"Wrong email" in rr.data
    c.post("/admin/users/1/toggle", data={"_csrf": t})
    c.post(f"/admin/roles/{r.id}/delete", data={"_csrf": t})
    c.post(f"/admin/skills/{rust.id}/delete", data={"_csrf": t})
    with app.app_context():
        assert not Skill.query.filter_by(name="Rust").first()
