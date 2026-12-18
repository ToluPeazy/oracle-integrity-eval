"""Install into a checkout without replacing existing tools or rules."""
from pathlib import Path
import sys

source = Path(__file__).resolve().parent
target = Path(sys.argv[1]).resolve()
if not (target / ".git").exists():
    sys.exit("Expected a repository root")
files = [p for p in source.rglob("*") if p.is_file() and p.suffix in {".py", ".md", ".json"}
         and p.name not in {"install.py", "SETUP.md"}]
pairs = [(p, target / p.relative_to(source)) for p in files]
conflicts = [str(q) for p, q in pairs if q.exists() and q.read_bytes() != p.read_bytes()]
if conflicts:
    sys.exit("Merge these files manually before installation:\n" + "\n".join(conflicts))
with (target / ".gitignore").open("a+", encoding="utf-8") as ignore:
    ignore.seek(0)
    if ".advisor/" not in ignore.read().splitlines():
        ignore.write("\n.advisor/\n")
for p, q in pairs:
    if not q.exists():
        q.parent.mkdir(parents=True, exist_ok=True)
        with q.open("xb") as out:
            out.write(p.read_bytes())
print("Installed. Review project hooks in /hooks.")
