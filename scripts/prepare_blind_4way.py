import json
import random
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
TASKS_FILE = BASE / "tasks.json"
MODELS = {
    "neon-high": BASE / "outputs" / "neon-high",
    "neon-task": BASE / "outputs" / "neon-task",
    "astra-6.2-ultra": BASE / "outputs" / "astra-6.2-ultra",
    "astra-6.3-xhigh": BASE / "outputs" / "astra-6.3-xhigh",
}
BLIND_DIR = BASE / "blind-4way"
SECRET_MAP = BASE / "data" / "secret_mapping_4way.json"


def main():
    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    BLIND_DIR.mkdir(parents=True, exist_ok=True)
    SECRET_MAP.parent.mkdir(parents=True, exist_ok=True)
    rng = random.SystemRandom()

    missing = []
    for t in tasks:
        tid = t["id"]
        for m, d in MODELS.items():
            if not (d / f"{tid}.md").exists():
                missing.append(f"{m}/{tid}.md")
    if missing:
        print("MISSING:", ", ".join(missing))
        raise SystemExit(1)

    mapping = {}
    for t in tasks:
        tid = t["id"]
        order = list(MODELS.keys())
        rng.shuffle(order)
        labels = ["A", "B", "C", "D"]
        m_map = {labels[i]: order[i] for i in range(4)}
        mapping[tid] = m_map

        parts = [
            f"## {tid}: {t['title']}（{t['category']}）\n",
            f"### 题目\n{t['prompt']}\n",
        ]
        for lb in labels:
            txt = (MODELS[m_map[lb]] / f"{tid}.md").read_text(encoding="utf-8").strip()
            parts.append(f"### 方案 {lb}\n{txt}\n")
        parts.append("---\n")
        (BLIND_DIR / f"{tid}.md").write_text("\n".join(parts), encoding="utf-8")

    SECRET_MAP.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: Prepared {len(tasks)} 4-way blind tasks in {BLIND_DIR}")


if __name__ == "__main__":
    main()
