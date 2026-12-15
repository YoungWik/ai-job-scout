"""A tailored one-page CV per offer, built by REORDERING a base CV, never by adding to it.

The AI agent only chooses: which role line (profile), which skills go first, which projects go first.
It cannot write new facts into the CV: every skill and project must already exist in the base file.
That is the whole point: a model that tailors a CV must not be able to invent experience.
"""
import html
import json
from pathlib import Path


def load_base(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def tailor(base, cv):
    """Returns a new CV dict. Raises ValueError if the agent asks for anything the base does not have."""
    profile = cv.get("profile")
    if profile not in base["roles"]:
        raise ValueError(f"unknown profile {profile!r}")
    skills = base["skills"]
    first = cv.get("skills_first") or []
    unknown = [s for s in first if s not in skills]
    if unknown:
        raise ValueError(f"skills not in the base CV: {unknown}")
    projects = {p["id"]: p for p in base["projects"]}
    order = cv.get("projects_order") or []
    unknown = [p for p in order if p not in projects]
    if unknown:
        raise ValueError(f"projects not in the base CV: {unknown}")
    return {
        "name": base["name"],
        "role": base["roles"][profile],
        "about": base["about"],
        "skills": first + [s for s in skills if s not in first],
        "projects": [projects[p] for p in order] + [p for p in base["projects"] if p["id"] not in order],
        "education": base["education"],
    }


def to_html(cv):
    e = html.escape
    chips = "".join(f'<span class="chip">{e(s)}</span>' for s in cv["skills"])
    projects = "".join(f"<li><b>{e(p['title'])}</b> — {e(p['text'])}</li>" for p in cv["projects"])
    edu = "".join(f"<li>{e(x)}</li>" for x in cv["education"])
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>CV — {e(cv['name'])}</title>
<style>body{{font:14px/1.45 system-ui,sans-serif;max-width:760px;margin:32px auto;padding:0 16px;color:#111}}
.role{{color:#555}}.chip{{display:inline-block;border:1px solid #ccc;border-radius:12px;padding:2px 9px;margin:2px}}</style>
<h1>{e(cv['name'])}</h1><div class="role">{e(cv['role'])}</div>
<p>{e(cv['about'])}</p><h2>Skills</h2><p>{chips}</p>
<h2>Projects</h2><ul>{projects}</ul><h2>Education</h2><ul>{edu}</ul></html>
"""
