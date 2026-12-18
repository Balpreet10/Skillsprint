# SkillSprint: AI resume and career-gap studio

A full-stack web app (Python, Flask, SQL) where a learner uploads a resume, picks a target job role, and gets:
a role-match score, a resume-quality score, a skill-gap map, a what-if simulator and a week-by-week learning
roadmap whose progress is saved. Staff manage everything from a **separate admin console**.

## Two separate applications in one codebase

| | Learner site | Admin console |
|---|---|---|
| URL | `/` | `/admin` |
| Login table | `user` | `admin` (separate table) |
| Session key | `uid` | `admin_id` |
| Templates / CSS | `templates/user`, `user.css` (dark, public) | `templates/admin`, `admin.css` (light, staff) |
| Can do | upload resumes, see own results | manage roles, skills, users, all analyses, export CSV |

A learner account can never open `/admin`; admins are created from environment variables, not by sign-up.

## Database and storage
- **Database:** SQLite locally, PostgreSQL in production (set `DATABASE_URL`). Tables: `user`, `admin`, `skill`, `role`,
  `role_skill`, `analysis`, `stored_file`.
- **File storage:** uploaded resumes (PDF, DOCX, TXT, max 5 MB) are stored in the `stored_file` table, so they survive
  redeploys on free hosts that wipe local disks.

## How the "AI" works (good for your viva)
Rule-based NLP, no paid API needed:
1. **Text extraction:** `pypdf` for PDFs, XML parsing for DOCX.
2. **Skill detection:** regular expressions with word boundaries over a skill vocabulary and aliases (handles `C++`, `Node.js`, `CI/CD`).
3. **Role match:** weighted coverage, `sum(weights of skills found) / sum(all weights)`, weights 1 to 3 set by admins.
4. **Resume quality score (100 pts):** contact info, links, required sections, length, action verbs, measurable results.
5. **Roadmap:** missing skills sorted by importance, scheduled at 8 hours a week using each skill's learning hours.
6. **Role recommender:** the same match score computed against every role.

Possible future work: embeddings for semantic matching, LLM-written feedback, job-board integration.

## Run locally
```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
export ADMIN_EMAIL=you@example.com ADMIN_PASSWORD='StrongPass123!'   # Windows: set instead of export
python app.py                                         # http://127.0.0.1:5000
python -m pytest -q tests                             # optional: run the tests (pip install pytest)
```
Admin sign-in: `http://127.0.0.1:5000/admin/login`. If you skip the variables, the default admin is
`admin@skillsprint.local` / `ChangeMe123!`. Change it before going public.

## Deploy so anyone can use it (free)
1. **Database:** create a free Postgres database on [Neon](https://neon.tech) and copy its connection string.
2. **Code:** push this folder to a new GitHub repository.
3. **Host:** on [Render](https://render.com) choose New, Blueprint (or Web Service), pick your repo. Render reads `render.yaml`.
4. Set the environment variables: `DATABASE_URL` (Neon string), `ADMIN_EMAIL`, `ADMIN_PASSWORD`. `SECRET_KEY` is generated for you.
5. Deploy. Your public URL looks like `https://skillsprint.onrender.com`; the admin console is at `/admin`.

Notes: free Render services sleep after about 15 minutes idle, so the first visit can take around 50 seconds. Open the site
once before your demo. Tables and starter data (50 skills, 9 roles) are created automatically on first start.

## Security measures included
Password hashing, CSRF tokens on every POST, login throttling, httpOnly and SameSite cookies, file type and size limits,
owner-only file access, output escaping, security headers, CSV formula-injection guard.

## Project structure
```
app.py            app factory, CSRF, error pages
models.py         database tables
analyzer.py       resume reading and scoring
seed.py           starter skills, roles, first admin
blueprints/       user.py (public site), admin.py (console)
templates/ static/ user and admin UI
tests/            end-to-end tests
```
