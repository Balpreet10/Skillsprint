"""Starter skills, roles and the first admin account. Safe to run repeatedly."""
import os
from models import Admin, Role, RoleSkill, Skill, db

# name, category, aliases, hours to learn basics, what to build
SKILLS = [
    ("Python", "Programming", "python3", 40, "Solve 30 problems, then build a CLI tool."),
    ("Java", "Programming", "", 50, "Build a library management app with OOP."),
    ("C++", "Programming", "cpp", 50, "Implement data structures from scratch."),
    ("JavaScript", "Programming", "js, es6", 40, "Build an interactive to-do app without a framework."),
    ("TypeScript", "Programming", "", 20, "Convert a small JS project to TypeScript."),
    ("SQL", "Databases", "t-sql, plsql", 25, "Write joins, aggregates and window functions on a sample DB."),
    ("MySQL", "Databases", "", 15, "Design a normalised schema for a shop."),
    ("PostgreSQL", "Databases", "postgres", 15, "Deploy a Postgres DB and connect an app."),
    ("MongoDB", "Databases", "mongo", 15, "Build a notes API backed by MongoDB."),
    ("HTML", "Web", "html5", 10, "Clone a landing page."),
    ("CSS", "Web", "css3, tailwind, bootstrap", 15, "Make a responsive portfolio page."),
    ("React", "Web", "react.js, reactjs", 35, "Build a dashboard with state and API calls."),
    ("Node.js", "Web", "node, nodejs, express", 30, "Create a REST API with Express."),
    ("Flask", "Web", "", 20, "Build a CRUD app with login."),
    ("Django", "Web", "", 35, "Build a blog with an admin panel."),
    ("REST APIs", "Web", "rest api, restful, api development", 15, "Design and document five endpoints."),
    ("Machine Learning", "Data & AI", "ml, scikit-learn, sklearn", 60, "Predict house prices and compare models."),
    ("Deep Learning", "Data & AI", "cnn, neural network, neural networks, lstm", 60, "Train a CNN image classifier."),
    ("TensorFlow", "Data & AI", "keras", 30, "Build and deploy an image model."),
    ("PyTorch", "Data & AI", "", 30, "Re-implement a small model in PyTorch."),
    ("NLP", "Data & AI", "natural language processing, text mining", 35, "Build a sentiment classifier."),
    ("Computer Vision", "Data & AI", "opencv, image processing", 35, "Detect objects in a webcam feed."),
    ("Pandas", "Data & AI", "", 20, "Clean and explore a messy CSV."),
    ("NumPy", "Data & AI", "", 10, "Vectorise a loop-heavy script."),
    ("Data Visualization", "Data & AI", "matplotlib, seaborn, plotly", 15, "Tell a story with five charts."),
    ("Statistics", "Data & AI", "hypothesis testing, probability", 30, "Run an A/B test analysis."),
    ("Power BI", "Data & AI", "powerbi", 20, "Publish an interactive sales dashboard."),
    ("Tableau", "Data & AI", "", 20, "Build a KPI dashboard."),
    ("Excel", "Data & AI", "ms excel, pivot tables", 12, "Automate a report with formulas and pivots."),
    ("Data Structures", "Programming", "dsa, algorithms, data structures and algorithms", 60, "Practice 50 problems across arrays, trees, graphs."),
    ("OOP", "Programming", "object oriented, object-oriented", 15, "Model a real system with classes."),
    ("Git", "Tools", "github, version control, gitlab", 10, "Contribute a pull request to an open repo."),
    ("Docker", "Cloud & DevOps", "containers, containerization", 15, "Containerise one of your apps."),
    ("Kubernetes", "Cloud & DevOps", "k8s", 30, "Run a small app on a local cluster."),
    ("AWS", "Cloud & DevOps", "amazon web services, ec2, s3", 30, "Host a static site and API on AWS."),
    ("Azure", "Cloud & DevOps", "microsoft azure", 30, "Deploy a web app on Azure."),
    ("Linux", "Cloud & DevOps", "ubuntu, bash, shell scripting", 20, "Automate a backup with a shell script."),
    ("CI/CD", "Cloud & DevOps", "jenkins, github actions, continuous integration", 15, "Add a test and deploy pipeline."),
    ("Terraform", "Cloud & DevOps", "infrastructure as code", 20, "Provision a VM with code."),
    ("Networking", "Security", "tcp/ip, dns, http, firewall", 25, "Capture and read packets in Wireshark."),
    ("Cybersecurity", "Security", "cyber security, information security, infosec", 40, "Complete a beginner CTF."),
    ("Penetration Testing", "Security", "pentesting, ethical hacking, burp suite, metasploit", 40, "Attack an intentionally vulnerable app."),
    ("Cryptography", "Security", "encryption, hashing", 20, "Implement and break a simple cipher."),
    ("Selenium", "Tools", "test automation, automation testing", 20, "Automate a login flow test."),
    ("Unit Testing", "Tools", "pytest, junit, unittest, jest", 12, "Reach 80% coverage on a small project."),
    ("Agile", "Soft Skills", "scrum, kanban", 6, "Run a two week sprint on a team project."),
    ("Communication", "Soft Skills", "presentation, presentations, public speaking", 10, "Present a project in five minutes."),
    ("Teamwork", "Soft Skills", "collaboration, team player, collaborated", 6, "Ship a project with two other people."),
    ("Problem Solving", "Soft Skills", "analytical thinking, critical thinking", 8, "Document how you debugged a hard bug."),
    ("Jira", "Tools", "", 4, "Track a project on a Jira board."),
]

# role: (icon, blurb, {skill: weight})
ROLES = {
    "Data Analyst": ("DA", "Turn raw data into decisions with SQL, Excel and dashboards.",
        {"SQL": 3, "Excel": 3, "Python": 2, "Pandas": 2, "Data Visualization": 3, "Statistics": 2, "Power BI": 2, "Tableau": 1, "Communication": 2}),
    "Machine Learning Engineer": ("ML", "Build, train and ship models that work in production.",
        {"Python": 3, "Machine Learning": 3, "Deep Learning": 3, "TensorFlow": 2, "PyTorch": 2, "Pandas": 2, "NumPy": 2, "Statistics": 2, "Docker": 2, "Git": 1, "Data Structures": 1}),
    "Data Scientist": ("DS", "Find insight and build predictive models from messy data.",
        {"Python": 3, "Machine Learning": 3, "Statistics": 3, "Pandas": 3, "NumPy": 2, "SQL": 2, "Data Visualization": 2, "NLP": 1, "Deep Learning": 1, "Communication": 2}),
    "Full-Stack Developer": ("FS", "Own features from the database to the browser.",
        {"JavaScript": 3, "HTML": 2, "CSS": 2, "React": 3, "Node.js": 3, "SQL": 2, "MongoDB": 1, "REST APIs": 3, "Git": 3, "Docker": 1, "Unit Testing": 1}),
    "Frontend Developer": ("FE", "Craft fast, accessible and beautiful interfaces.",
        {"HTML": 3, "CSS": 3, "JavaScript": 3, "TypeScript": 2, "React": 3, "REST APIs": 2, "Git": 2, "Unit Testing": 1, "Communication": 1}),
    "Backend Developer": ("BE", "Design the APIs and data layer that apps rely on.",
        {"Python": 2, "Java": 2, "Node.js": 2, "SQL": 3, "PostgreSQL": 2, "REST APIs": 3, "Flask": 1, "Django": 1, "Docker": 2, "Git": 2, "Data Structures": 2, "Unit Testing": 1}),
    "DevOps Engineer": ("DO", "Automate delivery and keep systems running.",
        {"Linux": 3, "Docker": 3, "Kubernetes": 2, "CI/CD": 3, "AWS": 3, "Terraform": 2, "Git": 3, "Python": 1, "Networking": 2}),
    "Cybersecurity Analyst": ("CS", "Find weaknesses before attackers do.",
        {"Cybersecurity": 3, "Networking": 3, "Linux": 3, "Penetration Testing": 2, "Cryptography": 2, "Python": 1, "Problem Solving": 2}),
    "QA Automation Engineer": ("QA", "Prove software works, automatically and repeatedly.",
        {"Selenium": 3, "Unit Testing": 3, "Python": 2, "Java": 1, "Git": 2, "CI/CD": 2, "Agile": 2, "Jira": 1}),
}


def seed_all(app):
    with app.app_context():
        if not Skill.query.first():
            for name, cat, aliases, hours, hint in SKILLS:
                db.session.add(Skill(name=name, category=cat, aliases=aliases, hours=hours, hint=hint))
            db.session.commit()
        if not Role.query.first():
            by = {s.name: s for s in Skill.query.all()}
            for title, (icon, blurb, req) in ROLES.items():
                r = Role(title=title, icon=icon, blurb=blurb)
                db.session.add(r)
                db.session.flush()
                for sk, w in req.items():
                    db.session.add(RoleSkill(role_id=r.id, skill_id=by[sk].id, weight=w))
            db.session.commit()
        email = os.environ.get("ADMIN_EMAIL", "admin@skillsprint.local").lower()
        pw = os.environ.get("ADMIN_PASSWORD", "ChangeMe123!")
        if not Admin.query.first():
            a = Admin(email=email)
            a.set_password(pw)
            db.session.add(a)
            db.session.commit()
