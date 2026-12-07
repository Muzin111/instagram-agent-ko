#!/usr/bin/env python3
"""
beats.py - turn a Reel script into a timed beat sheet before you record it.

Estimates how long each line takes to say, stacks them into timecodes, and
flags the four things that kill a Reel in the edit: a hook that runs past the
three-second mark, a beat long enough for the viewer to leave, a run of lines
with nothing concrete in them, and a total length that does not match what you
said you were making.

The timings are an estimate from word count at a words-per-minute rate. They
are close enough to plan an edit and not a substitute for recording it. Set
your own rate with --wpm once you have timed yourself reading a script out
loud: most people land between 150 and 200, and the default here is 165.

Korean: a script with Hangul in it is timed in syllables at 5.45 per second
(about 327 a minute, the young-adult paragraph-reading rate in a 412-speaker
Korean corpus study, 2017). Change it with --sps once you have timed yourself.
Notes come out in Korean for a Korean script.

Usage
  python3 beats.py script.txt
  python3 beats.py script.txt --target 30
  python3 beats.py script.txt --wpm 185 --target 45
  pbpaste | python3 beats.py -
  python3 beats.py script.txt --json
"""

import argparse
import json
import re
import sys

WORD_RE = re.compile(r"[A-Za-z0-9$%'’-]+")
SENT_RE = re.compile(r"[^.!?]+[.!?]*")
CONCRETE_RE = re.compile(r"\$\s?\d|\b\d[\d,.]*\b|(?<!^)\b[A-Z][a-z]{2,}\b", re.MULTILINE)
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on", "for",
    "with", "that", "this", "it", "is", "are", "was", "were", "be", "been",
    "you", "your", "i", "my", "me", "we", "our", "they", "them", "he", "she",
    "so", "just", "not", "no", "do", "did", "does", "have", "has", "had",
    "will", "can", "at", "as", "by", "from", "out", "up", "off", "one", "all",
}

HANGUL_RE = re.compile(r"[가-힣]")
KO_SPS = 5.45            # 초당 음절. 한국어 문단 낭독 말속도 청년층 평균(2017 연구).
KO_NAMES = ("인스타", "유튜브", "틱톡", "스레드", "네이버", "카카오", "캔바", "캡컷",
            "클로드", "챗GPT", "제미나이", "노션", "쿠팡", "스마트스토어")
KO_CONCRETE_RE = re.compile(r"\d|" + "|".join(KO_NAMES) + r"|(?<!^)\b[A-Z][a-z]{2,}\b")
KO_PARTICLE_RE = re.compile(r"(?:입니다|이에요|예요|이죠|에서|으로|이랑|까지|부터|은|는|이|가|을|를|의|에|로|도|만|과|와|랑|요)$")
KO_STOP = {"그리고", "그래서", "그런데", "근데", "이거", "이건", "그거", "제가", "저는", "여러분",
           "정말", "진짜", "그냥", "오늘", "지금", "이제", "하나", "있습니다", "합니다", "됩니다"}
KO = False               # main()에서 대본에 한글이 있으면 True로 바꾼다.

HOOK_WINDOW = 3.0        # seconds. Past this, the thumb has already decided.
MAX_BEAT = 4.0           # seconds on one idea with no change on screen.
ABSTRACT_RUN = 3         # beats in a row with nothing checkable in them.


def words(text):
    # "$18,000" is one word when it is spoken, so it is one word here too.
    if KO:
        # 한국어는 단어 대신 말할 때의 음절을 센다: 한글 글자 + 숫자 자릿수 + 영어 단어당 2음절.
        units = HANGUL_RE.findall(text) + re.findall(r"\d", text)
        units += [w for w in re.findall(r"[A-Za-z]+", text) for _ in range(2)]
        return units
    return WORD_RE.findall(re.sub(r"(?<=\d),(?=\d)", "", text))


def ko_terms(text):
    """끝말잇기(루프) 비교용: 어절에서 조사를 떼고 두 글자 이상만 남긴다."""
    out = set()
    for w in re.split(r"\s+", re.sub(r"[^\w\s]", " ", text)):
        w = KO_PARTICLE_RE.sub("", w)
        if len(w) >= 2 and w not in KO_STOP:
            out.add(w)
    return out


def pretty(token):
    """Put the thousands separator back for display."""
    return re.sub(r"(\d)(?=(\d{3})+$)", r"\1,", token)


def tc(seconds):
    m, s = divmod(seconds, 60)
    return f"{int(m)}:{s:04.1f}"


def split_beats(raw, wps):
    """One line is one beat, unless a line is too long to be one."""
    beats = []
    for line in [l.strip() for l in raw.splitlines()]:
        if not line:
            continue
        if len(words(line)) / wps <= MAX_BEAT * 1.5:
            beats.append(line)
            continue
        # Long paragraph: break it at sentence ends so the timings mean
        # something, and let the report say it was split.
        parts = [p.strip() for p in SENT_RE.findall(line) if p.strip()]
        buf = ""
        for part in parts:
            candidate = (buf + " " + part).strip()
            if buf and len(words(candidate)) / wps > MAX_BEAT:
                beats.append(buf)
                buf = part
            else:
                buf = candidate
        if buf:
            beats.append(buf)
    return beats


def analyse(raw, wpm=165, target=None):
    wps = wpm / 60.0
    beats = split_beats(raw, wps)
    if not beats:
        return None

    rows, clock = [], 0.0
    for i, text in enumerate(beats):
        n = len(words(text))
        dur = n / wps
        rows.append({
            "n": i + 1,
            "start": round(clock, 2),
            "dur": round(dur, 2),
            "words": n,
            "text": text,
            "concrete": len((KO_CONCRETE_RE if KO else CONCRETE_RE).findall(text)),
            "label": "",
            "flags": [],
        })
        clock += dur
    total = clock

    # Label the structural positions a Reel is actually built around.
    for r in rows:
        if r["n"] == 1 or r["start"] + r["dur"] <= HOOK_WINDOW:
            r["label"] = "HOOK"
    rows[-1]["label"] = "CTA" if rows[-1]["label"] != "HOOK" else "HOOK/CTA"
    half = total / 2
    for r in rows:
        if not r["label"] and r["start"] <= half < r["start"] + r["dur"]:
            r["label"] = "MID"

    notes = []
    if KO:
        return ko_finish(rows, total, wps, wpm, target)
    if rows[0]["dur"] > HOOK_WINDOW:
        rows[0]["flags"].append(f"hook runs {rows[0]['dur']:.1f}s, past the {HOOK_WINDOW:.0f}s mark")
        notes.append(f"Beat 1 takes {rows[0]['dur']:.1f}s to say. Cut it to "
                     f"{int(HOOK_WINDOW * wps)} words or fewer, or the hook lands after "
                     "the decision has been made.")
    if rows[0]["concrete"] == 0:
        notes.append("Beat 1 has no number and no name in it. Hooks without something "
                     "checkable are the ones that get scrolled.")

    for r in rows:
        if r["dur"] > MAX_BEAT:
            r["flags"].append(f"{r['dur']:.1f}s on one beat")
    long_beats = [r["n"] for r in rows if r["dur"] > MAX_BEAT]
    if long_beats:
        notes.append(f"Beat(s) {', '.join(map(str, long_beats))} run past {MAX_BEAT:.0f}s. "
                     "Either split the line or change what is on screen inside it. "
                     "A static frame is where people leave.")

    run, start = 0, None
    for r in rows:
        if r["concrete"] == 0:
            run += 1
            start = start if start is not None else r["n"]
            if run == ABSTRACT_RUN:
                notes.append(f"Beats {start}-{r['n']} have nothing concrete in them. "
                             "Put a number, a name or a price in one of them.")
        else:
            run, start = 0, None

    # Does the last line hand you back to the first one?
    first = {w.lower() for w in words(rows[0]["text"]) if w.lower() not in STOPWORDS}
    last = {w.lower() for w in words(rows[-1]["text"]) if w.lower() not in STOPWORDS}
    loop = sorted(pretty(w) for w in first & last)
    if loop:
        notes.append(f"Loops: the last beat repeats \"{', '.join(loop[:3])}\" from the hook. "
                     "Second watches are free reach.")
    else:
        notes.append("No loop. The last beat shares no word with the hook, so the video "
                     "ends flat. Echoing one word from beat 1 is the cheapest replay you get.")

    if target:
        delta = total - target
        if abs(delta) <= target * 0.1:
            notes.append(f"Length is on target ({total:.1f}s against {target}s).")
        elif delta > 0:
            notes.append(f"{delta:.1f}s over target. Cut about {int(delta * wps)} words.")
        else:
            notes.append(f"{-delta:.1f}s under target. Either add {int(-delta * wps)} words "
                         "or shoot it short. Short is usually right.")

    return {
        "wpm": wpm, "target": target,
        "total_seconds": round(total, 2),
        "total_words": sum(r["words"] for r in rows),
        "beats": rows,
        "notes": notes,
    }


def ko_finish(rows, total, wps, rate, target):
    """한국어 대본용 점검 메모. 기준(3초 훅, 한 장면 4초, 구체성 없는 3연속, 루프, 목표 길이)은 원본과 같다."""
    notes = []
    if rows[0]["dur"] > HOOK_WINDOW:
        rows[0]["flags"].append(f"훅이 {rows[0]['dur']:.1f}초, {HOOK_WINDOW:.0f}초를 넘김")
        notes.append(f"1번 장면을 말하는 데 {rows[0]['dur']:.1f}초가 걸립니다. "
                     f"{int(HOOK_WINDOW * wps)}음절 이하로 줄이세요. 아니면 넘길지 말지 이미 정한 뒤에 훅이 나옵니다.")
    if rows[0]["concrete"] == 0:
        notes.append("1번 장면에 숫자도 이름도 없습니다. 확인할 수 있는 것이 없는 훅이 넘겨집니다.")
    for r in rows:
        if r["dur"] > MAX_BEAT:
            r["flags"].append(f"한 장면에 {r['dur']:.1f}초")
    long_beats = [r["n"] for r in rows if r["dur"] > MAX_BEAT]
    if long_beats:
        notes.append(f"{', '.join(map(str, long_beats))}번 장면이 {MAX_BEAT:.0f}초를 넘습니다. "
                     "문장을 나누거나 그 안에서 화면을 바꾸세요. 멈춘 화면에서 사람들이 나갑니다.")
    run, start = 0, None
    for r in rows:
        if r["concrete"] == 0:
            run += 1
            start = start if start is not None else r["n"]
            if run == ABSTRACT_RUN:
                notes.append(f"{start}~{r['n']}번 장면에 구체적인 것이 없습니다. 숫자, 이름, 가격 중 하나를 넣으세요.")
        else:
            run, start = 0, None
    loop = sorted(ko_terms(rows[0]["text"]) & ko_terms(rows[-1]["text"]))
    if loop:
        notes.append(f"루프: 마지막 장면이 훅의 \"{', '.join(loop[:3])}\"를 다시 말합니다. 두 번째 시청은 공짜 도달입니다.")
    else:
        notes.append("루프 없음. 마지막 장면이 훅과 겹치는 말이 없어 밋밋하게 끝납니다. "
                     "1번 장면의 단어 하나를 다시 말하는 게 가장 싼 재시청입니다.")
    if target:
        delta = total - target
        if abs(delta) <= target * 0.1:
            notes.append(f"길이가 목표에 맞습니다 ({total:.1f}초 / 목표 {target:.0f}초).")
        elif delta > 0:
            notes.append(f"목표보다 {delta:.1f}초 깁니다. 약 {int(delta * wps)}음절을 줄이세요.")
        else:
            notes.append(f"목표보다 {-delta:.1f}초 짧습니다. {int(-delta * wps)}음절을 더하거나 짧게 찍으세요. 보통은 짧은 쪽이 맞습니다.")
    return {
        "lang": "ko", "syllables_per_second": round(wps, 2), "target": target,
        "total_seconds": round(total, 2),
        "total_words": sum(r["words"] for r in rows),
        "beats": rows,
        "notes": notes,
        "wpm": rate,
    }


def render(a, out=sys.stdout):
    if a.get("lang") == "ko":
        head = (f"장면 시간표  ·  {a['total_words']}음절  ·  약 {a['total_seconds']:.1f}초 "
                f"(초당 {a['syllables_per_second']}음절)" + (f"  ·  목표 {a['target']:.0f}초" if a["target"] else ""))
    else:
        head = (f"BEAT SHEET  ·  {a['total_words']} words  ·  ~{a['total_seconds']:.1f}s "
                f"at {a['wpm']} wpm" + (f"  ·  target {a['target']}s" if a["target"] else ""))
    print("\n" + head, file=out)
    print("=" * max(len(head), 72), file=out)
    for r in a["beats"]:
        label = f"{r['label']:<8}" if r["label"] else " " * 8
        print(f"  {tc(r['start'])}  {r['dur']:4.1f}s  {label}{r['text']}", file=out)
        for f in r["flags"]:
            print(f"  {'':>6}  {'':>5}  {'':<8}^ {f}", file=out)
    print("-" * max(len(head), 72), file=out)
    for n in a["notes"]:
        print(f"  - {n}", file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="Time a Reel script into a beat sheet.")
    ap.add_argument("input", nargs="?", default="-", help="script file, or - for stdin")
    ap.add_argument("--wpm", type=float, default=165, help="speaking rate (default 165)")
    ap.add_argument("--sps", type=float, default=KO_SPS,
                    help="한국어 대본의 초당 음절 수 (기본 5.45)")
    ap.add_argument("--target", type=float, help="target length in seconds")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    global KO
    KO = len(HANGUL_RE.findall(raw)) >= 2
    rate = args.sps * 60 if KO else args.wpm      # 음절/분을 같은 자리로 넘긴다
    a = analyse(raw, wpm=rate, target=args.target)
    if not a:
        print("empty script", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a)
    sys.exit(0)


if __name__ == "__main__":
    main()
