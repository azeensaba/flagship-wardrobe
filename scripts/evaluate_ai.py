"""Manual AI evaluation entrypoint. Requires local image fixtures and AI_API_KEY."""
import json
from pathlib import Path
from app.recommendations.ai import VisionClient
DATA=json.loads(Path("evaluations/garments.json").read_text())
for case in DATA:
    image=Path("evaluations/images",case["id"]+".jpg")
    if not image.exists():print(f"skip {case['id']}: missing {image}");continue
    output,latency=VisionClient().reinvent(image.read_bytes(),"image/jpeg",case["target_style"]);print(case["id"],latency,[r.difficulty for r in output.recommendations])
