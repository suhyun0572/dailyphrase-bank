#!/usr/bin/env python3
"""문장 은행 도구.

  python tools/bank.py add inbox/2026-12-21-EN.txt   # 줄 형식 파일을 은행에 추가
  python tools/bank.py check                          # 은행 전체 검사 + index.json 다시 쓰기
  python tools/bank.py status                         # 언어·난이도별 남은 분량

줄 형식 (한 줄에 한 문장, '|'로 구분, '#'으로 시작하면 주석):
  난이도|주제|문장|한국어 뜻|읽는 법|쓰는 상황|단어=뜻;단어*=뜻
  - 단어 뒤 '*'는 시험에 나오는 어려운 단어. 하나라도 있으면 그 문장은 '시험 단어' 문장.
  - 읽는 법은 라틴 문자 언어면 비워 둔다.
파일 첫 줄은 '@언어코드' (예: @EN).
"""
import json, sys, datetime, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
BANK = ROOT / "bank"
LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
LANGS = ["EN", "JA", "ZH", "ES", "FR", "DE", "IT", "PT", "RU", "VI", "ID", "NL", "KO"]
TOPICS = {"daily", "work", "travel", "food", "feelings", "social", "shopping", "health",
          "plans", "opinions", "manners", "home", "phone", "hobbies", "study", "news"}


def norm(text):
    return re.sub(r"[\W_]+", "", text.lower())


def load(lang, level):
    p = BANK / lang / f"{level}.json"
    if not p.exists():
        return {"language": lang, "level": level, "sentences": []}
    return json.loads(p.read_text(encoding="utf-8"))


def save(data):
    p = BANK / data["language"] / f"{data['level']}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def parse_line(line, n):
    parts = [x.strip() for x in line.split("|")]
    if len(parts) != 7:
        raise ValueError(f"{n}번째 줄: 칸이 7개여야 하는데 {len(parts)}개예요")
    level, topic, text, translation, pron, situation, words_raw = parts
    if level not in LEVELS:
        raise ValueError(f"{n}번째 줄: 난이도 '{level}'")
    if topic not in TOPICS:
        raise ValueError(f"{n}번째 줄: 주제 '{topic}' (가능: {sorted(TOPICS)})")
    if not text or not translation or not situation:
        raise ValueError(f"{n}번째 줄: 문장·뜻·상황은 비울 수 없어요")
    words = []
    for w in filter(None, (x.strip() for x in words_raw.split(";"))):
        if "=" not in w:
            raise ValueError(f"{n}번째 줄: 단어는 '단어=뜻' 꼴이어야 해요: {w}")
        word, meaning = (x.strip() for x in w.split("=", 1))
        exam = word.endswith("*")
        words.append({"word": word.rstrip("*").strip(), "meaning": meaning, "exam": exam})
    if not words:
        raise ValueError(f"{n}번째 줄: 단어가 하나는 있어야 해요")
    return level, {
        "text": text, "translation": translation, "pronunciation": pron, "situation": situation,
        "topic": topic, "words": words, "challenge": any(w["exam"] for w in words),
    }


def add(path):
    lines = pathlib.Path(path).read_text(encoding="utf-8").splitlines()
    lang = None
    parsed = []
    for n, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            lang = line[1:].strip()
            if lang not in LANGS:
                raise ValueError(f"언어 코드 '{lang}'")
            continue
        if lang is None:
            raise ValueError("첫 줄에 '@언어코드'가 필요해요")
        parsed.append((lang,) + parse_line(line, n))
    today = datetime.date.today().isoformat()
    files, seen, added, skipped = {}, {}, 0, 0
    for lang, level, s in parsed:
        if lang not in seen:  # 같은 언어 안에서는 난이도가 달라도 겹치지 않게
            seen[lang] = {norm(x["text"]) for lv in LEVELS for x in load(lang, lv)["sentences"]}
        if norm(s["text"]) in seen[lang]:
            skipped += 1
            print(f"  겹쳐서 건너뜀: {s['text']}")
            continue
        seen[lang].add(norm(s["text"]))
        data = files.setdefault((lang, level), load(lang, level))
        num = max([int(x["id"].rsplit("-", 1)[1]) for x in data["sentences"]] or [0]) + 1
        data["sentences"].append({"id": f"{lang}-{level}-{num:04d}", **s, "added": today})
        added += 1
    for data in files.values():
        save(data)
    print(f"{added}문장 추가, {skipped}문장 건너뜀")
    check()


def check():
    index, problems = {}, []
    for lang_dir in sorted(p for p in BANK.iterdir() if p.is_dir()) if BANK.exists() else []:
        texts = set()
        for level in LEVELS:
            p = lang_dir / f"{level}.json"
            if not p.exists():
                continue
            data = json.loads(p.read_text(encoding="utf-8"))
            ids = set()
            for s in data["sentences"]:
                for key in ("id", "text", "translation", "situation", "topic", "words", "challenge", "added"):
                    if key not in s:
                        problems.append(f"{p.name} {s.get('id')}: '{key}' 없음")
                if s["id"] in ids:
                    problems.append(f"{p}: id 중복 {s['id']}")
                ids.add(s["id"])
                if norm(s["text"]) in texts:
                    problems.append(f"{lang_dir.name}: 문장 중복 {s['text']}")
                texts.add(norm(s["text"]))
            index[f"{lang_dir.name}/{level}"] = {
                "count": len(data["sentences"]),
                "challenge": sum(1 for s in data["sentences"] if s["challenge"]),
            }
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    out = {"version": 1, "updated": datetime.date.today().isoformat(), "files": index}
    (BANK / "index.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"검사 통과: 파일 {len(index)}개, 문장 {sum(v['count'] for v in index.values())}개")


def status():
    idx = json.loads((BANK / "index.json").read_text(encoding="utf-8"))["files"]
    for key in sorted(idx):
        v = idx[key]
        print(f"{key}: {v['count']}문장 (시험 단어 {v['challenge']}) — 하루 3문장이면 {v['count'] // 3}일치")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if cmd == "add":
            add(sys.argv[2])
        elif cmd == "check":
            check()
        elif cmd == "status":
            status()
        else:
            print(__doc__)
    except ValueError as e:
        print("오류:", e)
        sys.exit(1)
