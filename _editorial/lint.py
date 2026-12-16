"""Vérifie un article, un carrousel ou un post par rapport à la liste noire.

Usage :
    python _editorial/lint.py _posts/2026/2026-12-17-mon-article.md [autres fichiers...]

Fichiers acceptés : .md (articles), .html (carrousels, aperçus), .txt (posts LinkedIn).
Code de sortie : 1 s'il reste au moins un point bloquant, 0 sinon.
"""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
RULES_FILE = ROOT / "liste-noire.yml"


def load_rules():
    data = yaml.safe_load(RULES_FILE.read_text(encoding="utf-8"))
    rules = []
    for categorie, items in data.items():
        for r in items:
            rules.append({
                "categorie": categorie,
                "re": re.compile(r["motif"], re.IGNORECASE),
                "niveau": r["niveau"],
                "remplacer": r.get("remplacer", ""),
                "sauf": [re.compile(s, re.IGNORECASE) for s in r.get("sauf", [])],
            })
    return rules


def blank(match):
    """Remplace un passage par des espaces en gardant les sauts de ligne."""
    return re.sub(r"[^\n]", " ", match.group(0))


def clean_markdown(text):
    # Front matter : on ne garde que le titre.
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if m:
        fm = "\n".join(l if l.startswith("title:") else "" for l in m.group(1).split("\n"))
        text = "\n" + fm + "\n\n" + text[m.end():]
    # Section Sources : titres de pages en anglais, non vérifiés.
    text = re.sub(r"^## Sources\b.*", blank, text, flags=re.S | re.M)
    text = re.sub(r"```.*?```", blank, text, flags=re.S)           # blocs de code
    text = re.sub(r"`[^`\n]*`", blank, text)                        # code en ligne
    text = re.sub(r"\{%.*?%\}|\{\{.*?\}\}", blank, text, flags=re.S)  # Liquid
    text = re.sub(r"\]\([^)\n]*\)", blank, text)                    # cibles de liens
    text = re.sub(r"https?://\S+", blank, text)                     # URL
    text = re.sub(r"<[^>\n]+>", blank, text)                        # balises HTML
    text = re.sub(r"(?<![*\w])\*(?![*\s])[^*\n]+?(?<![*\s])\*(?![*\w])", blank, text)  # *interface*
    return text


def clean_html(text):
    for tag in ("style", "script", "svg", "pre", "code", "title"):
        text = re.sub(rf"<{tag}\b.*?</{tag}>", blank, text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", blank, text, flags=re.S)
    text = re.sub(r"https?://\S+", blank, text)
    return text


def lint(path, rules):
    raw = Path(path).read_text(encoding="utf-8")
    text = clean_html(raw) if path.endswith(".html") else clean_markdown(raw)
    raw_lines = raw.split("\n")
    findings = []
    for n, line in enumerate(text.split("\n"), 1):
        for rule in rules:
            for m in rule["re"].finditer(line):
                if any(
                    s.start() <= m.start() and s.end() >= m.end()
                    for exc in rule["sauf"]
                    for s in exc.finditer(line)
                ):
                    continue
                excerpt = raw_lines[n - 1].strip() if n - 1 < len(raw_lines) else line.strip()
                if len(excerpt) > 110:
                    i = max(0, excerpt.lower().find(m.group(0).lower()) - 40)
                    excerpt = ("…" if i else "") + excerpt[i:i + 110] + "…"
                findings.append((n, rule, m.group(0), excerpt))
    return findings


def main(paths):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    rules = load_rules()
    bloquants = 0
    for path in paths:
        findings = lint(path, rules)
        if not findings:
            print(f"{path} : rien à signaler")
            continue
        print(f"\n{path}")
        for n, rule, found, excerpt in findings:
            mark = "BLOQUANT" if rule["niveau"] == "bloquant" else "à vérifier"
            bloquants += rule["niveau"] == "bloquant"
            print(f"  ligne {n:<4} [{mark}] « {found.strip()} » -> {rule['remplacer']}")
            print(f"             {excerpt}")
    print(f"\n{bloquants} point(s) bloquant(s).")
    return 1 if bloquants else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1:]))
