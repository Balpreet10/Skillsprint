"""Resume reading and scoring. Pure rule-based NLP: no API keys, runs anywhere."""
import io
import re
import zipfile
from pypdf import PdfReader

SECTIONS = {
    "Summary": r"\b(summary|objective|profile|about me)\b",
    "Education": r"\b(education|academic|qualification)",
    "Experience": r"\b(experience|internship|work history|employment)\b",
    "Projects": r"\bprojects?\b",
    "Skills": r"\b(skills|technologies|tech stack|tools)\b",
    "Certifications": r"\b(certification|certificate|achievements?|awards?|courses?)\b",
}
ACTION_VERBS = set("""built developed designed implemented created led managed improved optimized reduced increased
launched analyzed automated deployed trained engineered delivered migrated integrated tested collaborated
architected streamlined researched presented mentored organized established achieved generated""".split())
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(\+?\d[\d\s().-]{8,}\d)")
LINK = re.compile(r"(linkedin\.com|github\.com|portfolio|gitlab\.com)", re.I)
QUANT = re.compile(r"\d+\s?%|\b\d{2,}\b|\$\s?\d|\b\d+x\b")


class ResumeError(ValueError):
    pass


def extract_text(filename, data):
    name = filename.lower()
    try:
        if name.endswith(".pdf"):
            reader = PdfReader(io.BytesIO(data))
            text = "\n".join((p.extract_text() or "") for p in reader.pages[:8])
        elif name.endswith(".docx"):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                xml = z.read("word/document.xml").decode("utf8", "ignore")
            xml = re.sub(r"</w:p>", "\n", xml)
            text = re.sub(r"<[^>]+>", " ", xml)
        elif name.endswith(".txt"):
            text = data.decode("utf8", "ignore")
        else:
            raise ResumeError("Please upload a PDF, DOCX or TXT file.")
    except ResumeError:
        raise
    except Exception:
        raise ResumeError("We could not read that file. Try a text based PDF or paste the text instead.")
    text = re.sub(r"[ \t]+", " ", text).strip()
    if len(text.split()) < 40:
        raise ResumeError("That resume has too little readable text (under 40 words). Scanned images are not supported.")
    return text


def _pattern(term):
    esc = re.escape(term.lower())
    return re.compile(r"(?<![a-z0-9+#.])" + esc + r"(?![a-z0-9+#])")


def find_skills(text, skills):
    """Return {skill_id: mentions} for every skill that appears in the text."""
    low = text.lower()
    found = {}
    for s in skills:
        count = sum(len(_pattern(t).findall(low)) for t in s.terms())
        if count:
            found[s.id] = count
    return found


def ats_review(text):
    low = text.lower()
    words = len(text.split())
    checks = []

    def add(label, ok, pts, good, tip):
        checks.append({"label": label, "ok": bool(ok), "points": pts if ok else 0, "max": pts,
                       "note": good if ok else tip})

    add("Email address", EMAIL.search(text), 6, "Email found.", "Add a professional email at the top.")
    add("Phone number", PHONE.search(text), 4, "Phone found.", "Add a phone number recruiters can call.")
    add("GitHub / LinkedIn / portfolio", LINK.search(text), 8, "Profile links found.",
        "Link your GitHub or LinkedIn so recruiters can see real work.")
    present = [n for n, p in SECTIONS.items() if re.search(p, low)]
    for need, pts in (("Education", 6), ("Experience", 8), ("Projects", 10), ("Skills", 8)):
        add(need + " section", need in present, pts, need + " section found.",
            "Add a clear '" + need + "' heading so parsers can find it.")
    add("Resume length", 250 <= words <= 900, 10, f"{words} words is a good length.",
        f"{words} words. Aim for 250 to 900 (one to two pages).")
    verbs = sum(1 for w in re.findall(r"[a-z]+", low) if w in ACTION_VERBS)
    add("Action verbs", verbs >= 6, 20, f"{verbs} strong action verbs.",
        f"Only {verbs} action verbs. Start bullets with words like built, designed, optimized.")
    nums = len(QUANT.findall(text))
    add("Measurable results", nums >= 4, 20, "Numbers and results found.",
        "Add numbers: users, % improvement, dataset size, accuracy.")
    return {"score": sum(c["points"] for c in checks), "checks": checks, "sections": present,
            "words": words, "verbs": verbs}


def score_role(found, role_skills):
    """role_skills: list of (Skill, weight). Returns match %, matched list, missing list."""
    total = sum(w for _, w in role_skills) or 1
    got = sum(w for s, w in role_skills if s.id in found)
    matched = [{"id": s.id, "name": s.name, "category": s.category, "weight": w, "mentions": found[s.id]}
               for s, w in role_skills if s.id in found]
    missing = [{"id": s.id, "name": s.name, "category": s.category, "weight": w,
                "hours": s.hours, "hint": s.hint}
               for s, w in role_skills if s.id not in found]
    missing.sort(key=lambda m: (-m["weight"], m["hours"]))
    return round(got * 100 / total), matched, missing


def category_coverage(role_skills, found):
    cats = {}
    for s, w in role_skills:
        c = cats.setdefault(s.category, [0, 0])
        c[1] += w
        if s.id in found:
            c[0] += w
    return {k: round(v[0] * 100 / v[1]) for k, v in cats.items()}


def roadmap(missing, hours_per_week=8):
    steps, week_hours = [], 0
    for m in missing:
        start = week_hours // hours_per_week + 1
        week_hours += m["hours"]
        end = max(start, -(-week_hours // hours_per_week))
        steps.append({**m, "week_start": start, "week_end": end})
    return steps


def rank_roles(found, roles):
    ranked = []
    for r in roles:
        rs = [(x.skill, x.weight) for x in r.skills]
        if rs:
            ranked.append({"id": r.id, "title": r.title, "icon": r.icon, "match": score_role(found, rs)[0]})
    ranked.sort(key=lambda x: -x["match"])
    return ranked


def grade(match):
    if match >= 80: return "Interview ready"
    if match >= 60: return "Almost there"
    if match >= 35: return "Building momentum"
    return "Just getting started"
