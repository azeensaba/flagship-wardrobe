from pathlib import Path
roots=[Path("apps/api"),Path("worker")]
errors=[]
for root in roots:
    if not root.exists():continue
    for path in root.rglob("*.py"):
        text=path.read_text()
        if "\t" in text:errors.append(f"{path}: contains tab characters")
        if text and not text.endswith("\n"):errors.append(f"{path}: missing final newline")
        for number,line in enumerate(text.splitlines(),1):
            if line.rstrip()!=line:errors.append(f"{path}:{number}: trailing whitespace")
if errors:raise SystemExit("\n".join(errors))
print("python formatting hygiene ok")
