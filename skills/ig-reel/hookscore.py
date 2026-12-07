#!/usr/bin/env python3
"""
hookscore.py - score the first line of a Reel on the five things strong hooks
have in common, and rank a batch of them against each other.

What this is:  five local heuristics, computed on your machine from the text
alone. They measure properties that hooks which hold attention tend to share -
a length you can say in under three seconds, a concrete marker, something at stake,
the payload at the front rather than the back, and a viewer to aim it at.

What this is NOT:  a view predictor. It was tested against 74 real short-form
hooks, transcribed from the first three seconds of the top eight and bottom
eight performers on five channels. Separating a real hook from a deliberately
bad one it does well: AUC 0.83, and 9 of 10 written-to-be-bad hooks scored
below the real median. Separating a good creator's hits from that same
creator's misses it barely does at all: AUC 0.56, where 0.50 is a coin flip.

So use it for what it measured well. It catches greetings, preambles, hooks
with nothing concrete in them and hooks that take five seconds to say. It will
not tell you which of two decent hooks will travel, and nothing that reads text
can, because that is decided by your face, your edit, your audio and who
Instagram shows it to. Trust the retention graph over this script.

Each check returns 0 to 100. Higher is better.

Usage
  python3 hookscore.py hooks.txt              # one hook per line, ranked
  python3 hookscore.py --hook "I lost $18,000 on one missing contract."
  pbpaste | python3 hookscore.py -
  python3 hookscore.py hooks.txt --json
  python3 hookscore.py --hook "계약서 조항 하나로 1,800만 원을 날렸습니다."

Korean: a hook with two or more Hangul characters is scored with Korean rules
(see the 한국어 판정 block). English hooks are scored exactly as before.
"""

import argparse
import json
import re
import statistics
import sys

WORD_RE = re.compile(r"[A-Za-z0-9$%'’-]+")
NUMBER_RE = re.compile(
    r"\$\s?\d[\d,]*(?:\.\d+)?"                       # money, whole
    r"|\b\d[\d,]*(?:\.\d+)?\s?"                      # a figure, with or
    r"(?:%|k\b|x\b|hrs?\b|hours?\b|mins?\b|minutes?\b"  # without a unit
    r"|days?\b|weeks?\b|months?\b|years?\b)?",
    re.IGNORECASE)
PROPER_RE = re.compile(r"(?<!^)\b[A-Z][a-z]{2,}\b")
HASHTAG_RE = re.compile(r"(?:^|\s)#\w+")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF☀-➿]")

# Spoken hooks say their numbers out loud. "Zero dollars" and "twenty grand"
# are as concrete as "$0" and "$20,000", and counting only digits missed them.
# "one" and "first" are deliberately absent: they are filler far more often
# than they are a quantity.
SPOKEN_NUMBERS = {
    "zero", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "fifteen", "twenty", "thirty", "forty", "fifty",
    "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "million",
    "billion", "dozen", "half", "twice", "triple",
}
MONEY_WORDS = {
    "dollars", "dollar", "bucks", "grand", "percent", "cents",
    "millionaire", "billionaire", "revenue", "profit", "salary", "rent",
}

# Words that put something on the line. A hook with none of these is a
# statement; a hook with one is a reason to keep watching.
STAKES = {
    "stop", "never", "wrong", "mistake", "mistakes", "lost", "lose", "losing",
    "cost", "costs", "broke", "broken", "failed", "failure", "fail", "nobody",
    "no", "not", "don't", "dont", "doesn't", "didn't", "can't", "won't",
    "quit", "quitting", "fired", "deleted", "delete", "killed", "kills", "kill",
    "replaced", "replaces", "cut", "beat", "free", "paid", "charged", "hired",
    "saved", "first",
    "banned", "illegal", "worst", "hate", "hated", "wasted", "waste", "scam",
    "lie", "lied", "lying", "truth", "secret", "hidden", "stole", "stolen",
    "before", "until", "instead", "but", "except", "unless", "problem",
    "risk", "danger", "warning", "regret", "wish", "should", "shouldn't",
    "still", "already", "only", "without", "versus", "vs", "actually",
}

# Openers that spend the first second saying nothing.
WEAK_OPENERS = [
    "so", "ok", "okay", "hey", "hi", "hello", "guys", "yo", "alright",
    "welcome", "today", "basically", "honestly", "look", "listen", "um",
    "just", "let", "lets", "let's", "i wanted", "i want", "one of",
    "have you", "did you", "do you", "are you", "in this", "in today",
    "the thing", "a lot", "there is", "there are", "this is", "it is",
    "as a", "when it", "if you've", "you know",
]

# Imperatives that earn the front position.
IMPERATIVES = {
    "stop", "steal", "copy", "delete", "try", "watch", "read", "save",
    "use", "build", "make", "write", "send", "take", "start", "quit",
    "never", "always", "don't", "dont", "do", "put", "run", "check",
}

DEALBREAKERS = [
    (re.compile(r"(?i)^\s*(?:stop scrolling|don'?t scroll)"),
     "Opens with \"stop scrolling\". Asking for attention proves you have not earned it."),
    (re.compile(r"(?i)\b(?:in (?:this|today'?s) (?:video|reel)|i'?m going to show you|i'?ll show you how)\b"),
     "Video preamble. Delete it and open on the payoff."),
    (re.compile(r"(?i)^\s*(?:hey |hi |what'?s up |welcome )"),
     "Greeting. Nobody came to the feed to be greeted."),
    (HASHTAG_RE,
     "Hashtag in the hook. Hashtags belong at the bottom of the caption, if anywhere."),
    (EMOJI_RE,
     "Emoji in the hook. On-screen text at hook size has room for words or for an emoji, not both."),
]


def clamp(n):
    return max(0.0, min(100.0, n))


def words(text):
    # "$18,000" is one word when it is spoken, so it is one word here too.
    return WORD_RE.findall(re.sub(r"(?<=\d),(?=\d)", "", text))


def check_length(text):
    """A hook has to land before the thumb moves. Roughly two seconds."""
    w = words(text)
    n = len(w)
    secs = n / 2.75                      # ~165 words per minute, spoken
    chars = len(text.strip())
    if 5 <= n <= 12:
        score = 100.0
    elif n < 5:
        score = clamp(100 - (5 - n) * 20)
    else:
        score = clamp(100 - (n - 12) * 11)
    if chars > 60:                       # two lines of big on-screen text
        score -= 12
    return clamp(score), f"{n} words, {chars} chars, ~{secs:.1f}s spoken (want 5-12 words)"


def check_specificity(text):
    """One concrete thing beats three abstract ones."""
    nums = [n.strip() for n in NUMBER_RE.findall(text) if n.strip()]
    propers = set(PROPER_RE.findall(text))
    low = [w.lower().strip("'’") for w in words(text)]
    spoken = [w for w in low if w in SPOKEN_NUMBERS or w in MONEY_WORDS]
    hits = len(nums) + len(propers) + len(spoken)
    score = 15.0 if hits == 0 else clamp(45 + hits * 30)
    found = ", ".join(nums[:2] + sorted(propers)[:2] + spoken[:2])
    return score, (f"{hits} concrete marker(s)" + (f": {found}" if found else
                   " - no number, no name, nothing checkable"))


def check_stakes(text):
    """Tension, cost, negation. Something the viewer might lose."""
    w = [x.lower().strip("'’") for x in words(text)]
    hits = [x for x in w if x in STAKES]
    markers = sorted(set(hits))
    if re.search(r"\$\s?\d", text):
        markers.append("a price")
    n = len(markers)
    score = {0: 20.0, 1: 70.0}.get(n, 100.0)
    detail = f"{n} tension marker(s)" + (f": {', '.join(markers[:4])}" if markers else
                                         " - nothing is at stake in this line")
    return clamp(score), detail


def check_frontload(text):
    """The interesting word cannot be in position nine."""
    w = words(text)
    if not w:
        return 0.0, "empty"
    low = [x.lower().strip("'’") for x in w]
    opener = " ".join(low[:2])
    penalty = 0
    hit_opener = None
    for weak in WEAK_OPENERS:
        if opener.startswith(weak) or low[0] == weak:
            penalty, hit_opener = 30, weak
            break
    payload = None
    for i, token in enumerate(low):
        if (token in STAKES or token in SPOKEN_NUMBERS or token in MONEY_WORDS
                or NUMBER_RE.match(w[i]) or (i and PROPER_RE.match(w[i]))):
            payload = i
            break
    if payload is None:
        base = 30.0
        where = "no payload word anywhere in the line"
    elif payload <= 3:
        base = 100.0
        where = f"payload at word {payload + 1}"
    elif payload <= 6:
        base = 70.0
        where = f"payload at word {payload + 1}, could move forward"
    else:
        base = 40.0
        where = f"payload at word {payload + 1}, too late"
    detail = where + (f"; weak opener \"{hit_opener}\"" if hit_opener else "")
    return clamp(base - penalty), detail


def check_address(text):
    """Aimed at one viewer, or floating in the air."""
    low = text.lower()
    w = [x.lower().strip("'’") for x in words(text)]
    if re.search(r"\b(you|your|you're|youre|yourself)\b", low):
        return 100.0, "speaks to the viewer"
    if w and w[0] in IMPERATIVES:
        return 90.0, f"imperative opener (\"{w[0]}\")"
    if re.search(r"\b(i|my|me|we|our)\b", low):
        return 70.0, "first person, no viewer named"
    return 35.0, "third person, nobody in the room"


# ---------------------------------------------------------------------------
# 한국어 판정 (2026-12-07 추가)
# 훅에 한글이 2글자 이상 있으면 아래 한국어 기준으로 채점한다. 영어 훅은 위의
# 원래 기준 그대로다. 다섯 가지 항목(길이, 구체성, 긴장, 앞쪽 배치, 시청자
# 지칭)과 합산 방식, STRONG/OK/WEAK 기준은 원본과 같고, 각 항목이 무엇을
# 세는지만 한국어에 맞게 바꿨다.
#
# 길이 기준의 근거: 한국어 문단 낭독 말속도(휴지 포함)는 전체 평균 초당 4.82음절,
# 청년층 5.45음절이다(412명, 4,528개 발화. 「한국어 발화 속도의 지역, 성별,
# 세대에 따른 특징 연구」, 2017). 릴스 화자는 젊은 층이 많다고 보고 청년층
# 값을 썼다(가정). 원본의 이상 구간(5~12단어, 분당 165단어 = 1.8~4.4초)을
# 같은 초로 옮기면 약 10~24음절이다. 화면 글자 상한 36자는 원본 26개 예문을
# 한국어로 옮겼을 때 글자 수가 영어의 약 0.6배였던 것으로 원본 60자를 환산한
# 추정값이다.
# ---------------------------------------------------------------------------

HANGUL_RE = re.compile(r"[가-힣]")
KO_SYL_PER_SEC = 5.45
KO_NUMBER_RE = re.compile(
    r"\d[\d,]*(?:\.\d+)?\s?"
    r"(?:(?:천|만|억){1,2}\s?원?|%|퍼센트|배|원|명|개|장|편|번|건|초|분|시간|일|주|"
    r"개월|달|년|살|위|등|kg|cm)?")
KO_SPOKEN_NUMBERS = ["두 배", "세 배", "절반", "반값", "하루", "이틀", "사흘", "일주일",
                     "한 달", "두 달", "석 달", "일 년", "백만", "천만", "수천", "수백",
                     "두 번", "세 번", "다섯", "여섯", "일곱", "여덟", "아홉", "열 개"]
KO_MONEY_WORDS = ["원", "매출", "수익", "월급", "연봉", "단가", "월세", "견적", "할인",
                  "광고비", "수수료", "적자", "흑자", "순이익"]
KO_NAMES = ["인스타", "유튜브", "틱톡", "스레드", "네이버", "카카오", "캔바", "캡컷",
            "클로드", "챗GPT", "챗지피티", "제미나이", "노션", "쿠팡", "스마트스토어"]

# 무언가 걸려 있다는 신호. 한국어는 어미와 조사가 붙으므로 단어가 아니라
# 글자 덩어리로 찾는다.
KO_STAKES = [
    ("손해", r"손해"), ("날림", r"날렸|날린|날아갔|날려"), ("잃음", r"잃었|잃은|잃고|잃어"),
    ("실수", r"실수"), ("망함", r"망했|망한|망하|망치"), ("실패", r"실패"),
    ("틀림", r"틀렸|틀린|틀리"), ("잘못", r"잘못"), ("아무도", r"아무도|누구도"),
    ("절대", r"절대"), ("하지 마", r"지\s?마(?:세요|요|라|십시오)?(?:[.!,?\s]|$)"),
    ("그만", r"그만"), ("부정", r"(?:^|\s)(?:안|못)\s|않|없"), ("공짜", r"공짜|무료"),
    ("유료", r"유료|돈\s?(?:내|주|들)"), ("버림", r"버렸|버린|낭비|날림"),
    ("후회", r"후회"), ("비밀", r"비밀|숨긴|숨겨|쉬쉬"), ("거짓", r"거짓말|속았"),
    ("위험", r"위험|경고|주의"), ("마감", r"전에|까지|마감|끝나기"),
    ("대신", r"대신|대체|갈아탔"), ("반전", r"하지만|그런데|근데|오히려|사실은"),
    ("문제", r"문제"), ("이미·아직", r"이미|아직"), ("없이", r"없이"),
    ("비교", r"(?:^|\s)vs\.?(?:\s|$)|차이"), ("처음", r"처음|첫\s?\d"), ("해고·삭제", r"잘렸|해고|삭제|지웠"),
    ("최악", r"최악|싫어|싫은|짜증"), ("금지", r"금지|불법"), ("진짜", r"진짜|솔직히"),
]
KO_STAKES_RE = [(name, re.compile(p, re.IGNORECASE)) for name, p in KO_STAKES]

# 첫 1초를 아무 말 없이 쓰는 시작
KO_WEAK_OPENERS = ["안녕하세요", "안녕", "여러분", "오늘은", "오늘", "자,", "자 ", "음", "어 ",
                   "그래서", "일단", "사실", "저는", "제가", "이번 영상", "이번에는", "혹시 여러분",
                   "많은 분들이", "요즘", "아시나요", "알고 계셨나요", "다들 아시겠지만", "그냥"]

KO_DEALBREAKERS = [
    (re.compile(r"^\s*(?:스크롤\s?(?:멈춰|멈추세요|내리지)|넘기지\s?마|잠깐만\s?멈춰)"),
     "\"스크롤 멈추세요\"로 시작합니다. 주의를 달라고 말하는 것 자체가 아직 주의를 못 얻었다는 뜻입니다."),
    (re.compile(r"(?:이번|오늘)\s?영상(?:에서는|에선|은)|알려\s?드릴게요|알려\s?드리겠습니다|"
                r"보여\s?드리겠습니다|소개해\s?드릴게요|소개해\s?드리겠습니다|알아보겠습니다|알아볼게요"),
     "영상 소개 문장입니다. 지우고 결론부터 말하세요."),
    (re.compile(r"^\s*(?:안녕하세요|안녕|여러분\s?안녕|반갑습니다)"),
     "인사로 시작합니다. 피드에서 인사를 들으려고 멈추는 사람은 없습니다."),
    (HASHTAG_RE, "훅에 해시태그가 있습니다. 해시태그는 캡션 맨 아래로 보냅니다."),
    (EMOJI_RE, "훅에 이모지가 있습니다. 훅 크기 글자에는 글자와 이모지를 같이 넣을 자리가 없습니다."),
]


def is_korean(text):
    return len(HANGUL_RE.findall(text)) >= 2


def ko_syllables(text):
    """말할 때의 음절 수 근사: 한글 글자 + 숫자 자릿수 + 영어 단어당 2음절."""
    hangul = len(HANGUL_RE.findall(text))
    digits = len(re.findall(r"\d", text))
    latin = len(re.findall(r"[A-Za-z]+", text))
    return hangul + digits + latin * 2


def ko_eojeol(text):
    return [w for w in re.split(r"\s+", text.strip()) if w]


def ko_stake_hits(text):
    return [name for name, p in KO_STAKES_RE if p.search(text)]


def ko_concrete(text):
    nums = [n.strip() for n in KO_NUMBER_RE.findall(text) if n.strip()]
    no_digits = re.sub(r"\d[\d,.]*\s?(?:천|만|억){0,2}", " ", text)   # 숫자에 붙은 단위는 다시 세지 않음
    spoken = [w for w in KO_SPOKEN_NUMBERS if w in no_digits]
    spoken += [m.group(0) for m in re.finditer(
        r"(?:두|세|네|다섯|여섯|일곱|여덟|아홉|열)\s?(?:가지|개|줄|번|장|명|단계|시간|달|주)", no_digits)
        if m.group(0) not in spoken]
    money = [w for w in KO_MONEY_WORDS if w != "원" and w in text]
    if not nums and re.search(r"[백천만억]\s?원", text):       # "천만 원"처럼 숫자 없이 말한 금액
        money.append("금액")
    names = [w for w in KO_NAMES if w.lower() in text.lower()] + sorted(set(PROPER_RE.findall(text)))
    return nums, spoken, money, names


def ko_check_length(text):
    n = ko_syllables(text)
    secs = n / KO_SYL_PER_SEC
    chars = len(text.strip())
    if 10 <= n <= 24:
        score = 100.0
    elif n < 10:
        score = clamp(100 - (10 - n) * 10)
    else:
        score = clamp(100 - (n - 24) * 5)      # 원본 단어당 11점 ÷ 단어당 약 2.1음절
    if chars > 36:
        score -= 12
    return clamp(score), f"{n}음절, {chars}자, 말하면 약 {secs:.1f}초 (10~24음절 권장)"


def ko_check_specificity(text):
    nums, spoken, money, names = ko_concrete(text)
    hits = len(nums) + len(spoken) + len(money) + len(names)
    score = 15.0 if hits == 0 else clamp(45 + hits * 30)
    found = ", ".join(nums[:2] + spoken[:1] + money[:1] + names[:2])
    return score, (f"구체적인 표시 {hits}개" + (f": {found}" if found else
                   " - 숫자, 이름, 확인할 수 있는 것이 없음"))


def ko_check_stakes(text):
    markers = ko_stake_hits(text)
    if re.search(r"\d\s?(?:천|만|억){0,2}\s?원", text):
        markers.append("금액")
    n = len(markers)
    score = {0: 20.0, 1: 70.0}.get(n, 100.0)
    return clamp(score), (f"긴장 표시 {n}개" + (f": {', '.join(markers[:4])}" if markers else
                                              " - 이 문장에는 걸린 것이 없음"))


def ko_check_frontload(text):
    w = ko_eojeol(text)
    if not w:
        return 0.0, "빈 문장"
    penalty, hit_opener = 0, None
    head = text.strip()
    for weak in KO_WEAK_OPENERS:
        if head.startswith(weak):
            penalty, hit_opener = 30, weak.strip(" ,")
            break
    payload = None
    for i, token in enumerate(w):
        if (ko_stake_hits(f" {token} ") or re.search(r"\d", token)
                or any(s.replace(" ", "") in token for s in KO_SPOKEN_NUMBERS)
                or any(m in token for m in KO_MONEY_WORDS if m != "원")
                or any(nm in token for nm in KO_NAMES)):
            payload = i
            break
    if payload is None:
        base, where = 30.0, "핵심 단어가 문장 어디에도 없음"
    elif payload <= 2:
        base, where = 100.0, f"핵심 단어가 {payload + 1}번째 어절"
    elif payload <= 4:
        base, where = 70.0, f"핵심 단어가 {payload + 1}번째 어절, 더 앞으로"
    else:
        base, where = 40.0, f"핵심 단어가 {payload + 1}번째 어절, 너무 늦음"
    detail = where + (f"; 약한 시작 \"{hit_opener}\"" if hit_opener else "")
    return clamp(base - penalty), detail


def ko_check_address(text):
    if re.search(r"여러분|당신|분들|(?:^|\s)님|세요|시나요|십시오|시면|신다면|으시|계신|하시는", text):
        return 100.0, "보는 사람에게 말함"
    if re.search(r"(?:다면|라면|으면|하면)[,\s]", text):
        return 100.0, "보는 사람의 상황으로 시작"
    if re.search(r"(?:해|봐|마|라|해라|하자)[.!]?\s*$", text):
        return 90.0, "명령으로 끝남"
    if re.search(r"(?:^|\s)(?:저|제|저희|나|내|우리)(?:는|가|의|도|를|)?(?:\s|$)", text):
        return 70.0, "1인칭, 보는 사람은 없음"
    # 한국어는 주어를 자주 뺀다. "날렸습니다"처럼 말하는 사람의 경험담으로 끝나면 1인칭으로 본다.
    m = re.search(r"([가-힣])(?:습니다|어요|다|죠|는데요?)[.!]?\s*$", text)
    if m and (ord(m.group(1)) - 0xAC00) % 28 == 20:   # 받침 ㅆ = 과거형 (날렸, 했, 봤 ...)
        return 70.0, "주어를 뺀 1인칭 경험담, 보는 사람은 없음"
    # 존댓말 어미(-니다, -요)는 듣는 사람을 전제한다. 명사로 끝나는 제목형보다는 낫다.
    if re.search(r"(?:니다|요|까|죠)[.!?\"”']*\s*$", text):
        return 60.0, "존댓말로 말을 걸지만 대상이 없음"
    return 35.0, "3인칭, 화면 앞에 아무도 없음"


def run_ko(text):
    results = {
        "LENGTH": ko_check_length(text),
        "SPECIFICITY": ko_check_specificity(text),
        "STAKES": ko_check_stakes(text),
        "FRONTLOAD": ko_check_frontload(text),
        "ADDRESS": ko_check_address(text),
    }
    flags = [msg for pattern, msg in KO_DEALBREAKERS if pattern.search(text)]
    return results, flags


CHECKS = ["LENGTH", "SPECIFICITY", "STAKES", "FRONTLOAD", "ADDRESS"]


def run(text):
    if is_korean(text):
        results, flags = run_ko(text)
        scores = [results[c][0] for c in CHECKS]
        overall = clamp(statistics.mean(scores) * 0.6 + min(scores) * 0.4 - len(flags) * 15)
        verdict = "STRONG" if overall >= 70 and min(scores) >= 55 and not flags else (
            "OK" if overall >= 50 else "WEAK")
        return results, overall, verdict, flags
    results = {
        "LENGTH": check_length(text),
        "SPECIFICITY": check_specificity(text),
        "STAKES": check_stakes(text),
        "FRONTLOAD": check_frontload(text),
        "ADDRESS": check_address(text),
    }
    flags = [msg for pattern, msg in DEALBREAKERS if pattern.search(text)]
    scores = [results[c][0] for c in CHECKS]
    # The weakest property caps the hook, same logic as detect.py: one bad
    # property is enough for the thumb to keep moving.
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4 - len(flags) * 15
    overall = clamp(overall)
    verdict = "STRONG" if overall >= 70 and min(scores) >= 55 and not flags else (
        "OK" if overall >= 50 else "WEAK")
    return results, overall, verdict, flags


def bar(score, width=24):
    filled = round(score / 100 * width)
    return "#" * filled + "." * (width - filled)


def render_one(text, results, overall, verdict, flags, out=sys.stdout):
    print("\nHOOK SCORE", file=out)
    print("=" * 62, file=out)
    print(f"  \"{text.strip()}\"\n", file=out)
    for name in CHECKS:
        score, detail = results[name]
        print(f"  {name:<13} {bar(score)} {score:5.1f}", file=out)
        print(f"  {'':<13} {detail}", file=out)
    print("-" * 62, file=out)
    print(f"  {'HOOK SCORE':<13} {bar(overall)} {overall:5.1f}   {verdict}", file=out)
    for f in flags:
        print(f"\n  DEALBREAKER  {f}", file=out)
    if verdict != "STRONG":
        weakest = min(CHECKS, key=lambda c: results[c][0])
        if is_korean(text):
            print(f"\n  가장 약한 항목: {weakest}. 이것부터 고치고 다시 돌리세요.", file=out)
        else:
            print(f"\n  Weakest property: {weakest}. Fix that one and re-run.", file=out)
    print("", file=out)


def render_table(rows, out=sys.stdout):
    print("\nHOOK RANKING\n" + "=" * 78, file=out)
    for i, r in enumerate(rows, 1):
        mark = "->" if i == 1 else "  "
        hook = r["hook"] if len(r["hook"]) <= 62 else r["hook"][:59] + "..."
        print(f"{mark} {r['score']:5.1f} {r['verdict']:<7} {hook}", file=out)
        print(f"        weakest: {r['weakest']} ({r['checks'][r['weakest']]['score']:.0f})", file=out)
        for f in r["flags"]:
            print(f"        dealbreaker: {f}", file=out)
    print("\nShoot the top one. If the top one is under 50, none of these are the hook.\n",
          file=out)


def main():
    ap = argparse.ArgumentParser(description="Score a Reel hook on five properties.")
    ap.add_argument("input", nargs="?", default="-", help="file with one hook per line, or -")
    ap.add_argument("--hook", help="score a single hook given on the command line")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.hook:
        lines = [args.hook]
    else:
        raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        lines = [l.strip() for l in raw.splitlines() if l.strip()]
    if not lines:
        print("nothing to score", file=sys.stderr)
        sys.exit(2)

    payload = []
    for line in lines:
        results, overall, verdict, flags = run(line)
        payload.append({
            "hook": line,
            "checks": {k: {"score": round(v[0], 1), "detail": v[1]} for k, v in results.items()},
            "weakest": min(CHECKS, key=lambda c: results[c][0]),
            "flags": flags,
            "score": round(overall, 1),
            "verdict": verdict,
        })

    if args.json:
        print(json.dumps(payload if len(payload) > 1 else payload[0], indent=2, ensure_ascii=False))
        return

    if len(payload) == 1:
        results, overall, verdict, flags = run(lines[0])
        render_one(lines[0], results, overall, verdict, flags)
    else:
        render_table(sorted(payload, key=lambda r: -r["score"]))

    sys.exit(0 if max(p["score"] for p in payload) >= 70 else 1)


if __name__ == "__main__":
    main()
