---
name: ig-plan
description: >-
  Build the week on Instagram - what to post, which format, when, and who to
  engage with. Use when the user says "plan my week", "what should I post",
  "content calendar", "I have nothing to post about", or wants a posting
  schedule and an engagement list.
  Korean requests too: 주간 업로드 계획, 콘텐츠 달력, 이번 주 뭐 올릴지.
---

# ig-plan


## 한국어로 쓸 때 (ACTS29 한국어 패치)

- 사용자가 한국어로 요청하면 결과물(훅, 대본, 화면 자막, 캡션, 카드 문구, 댓글, DM)은 모두 한국어로 씁니다. 말투는 `voice.md`를 따르고, 없으면 존댓말로 씁니다. 아래 본문의 영어 예문은 구조만 참고하고 그대로 번역하지 않습니다.
- 본문의 영어 단어 수 기준은 한국어에서 이렇게 바꿔 씁니다. 원본 기준을 한국어 글자 수로 환산한 값이라 절대 기준은 아닙니다.
  - 화면 자막·표지 "6단어 이하" → 12자 이하
  - 카드 제목 "3~7단어" → 15자 이하, 카드 본문 "25단어 이하" → 40자 이하
  - 말하는 시간은 초당 5.45음절로 계산합니다(`beats.py`가 한국어 대본을 자동으로 이렇게 잽니다).
- 금액은 원(만 원) 단위로, 예시는 한국의 서비스 업종(코칭, 컨설팅, 강의, 디자인 등)으로 듭니다.
- 이 묶음의 스크립트 중 `hookscore.py`, `beats.py`, `swipe.py`, `caption.py`는 한국어를 판단합니다. `ig-human`의 `detect.py`, `humanize.py`는 영어 기준이라 한국어 글에는 점수를 근거로 쓰지 않습니다.
- 조회수, 팔로워, 매출 같은 숫자는 지어내지 않습니다. 모르면 빈칸으로 두고 물어봅니다.

The control room. Everything else in this pack executes; this decides what gets
executed. Run it once a week, on the same day.

## Input

If `~/.claude/instagram/voice.md`, `swipe.md` and `log.md` exist, read them.
The swipe file is the user's own evidence from `/ig-viral` about which formulas
are landing in their niche right now, and it outranks anything in this file.
The log stops the plan repeating a theme from the last fortnight.

If they do not exist, ask for four things and write them down:

1. What the user sells, and to whom.
2. The three or four themes they want to be known for.
3. What actually happened this week: a client call, a number, a mistake, a
   thing they built, an argument they had. This is where posts come from.
4. Ten accounts worth being visible to.

## What to post

Four to five posts a week, and at least three of them Reels. Reels are the only
format on Instagram that reliably reaches people who do not follow the account.
Carousels go deep with the people who already do. Stories are daily and are
planned separately.

Mix across the week, never two of the same type back to back:

| type | share | job |
| --- | --- | --- |
| **Proof** | 1 per week | something that happened, with a number. Reel. |
| **Teach** | 1 to 2 per week | one thing the viewer can do today. Reel or carousel. |
| **Opinion** | 1 per week | a position that could lose you followers. Reel. |
| **Story** | 1 per fortnight | a scene with a cost. Reel. |
| **Offer** | 1 per fortnight | what you sell, said plainly, no apology. Carousel or stories. |

For each slot give: the theme, the specific angle from what actually happened
this week, the format, and the hook formula number from `ig-reel/hooks.json`.
Not a topic, an angle. "AI" is not a plan. "The proposal we lost because the
draft had an em dash in it" is a Reel.

## When to post

Post when the user's audience is awake and not at work. For most consumer
audiences that is early evening local time; for a business audience, early
morning.

But say this plainly: **the hour matters far less than the first two seconds.**
Instagram will keep showing a Reel for days if it performs, and will bury a
well-timed one that does not. If the user is optimising posting times before
their hooks work, they are polishing the wrong thing, and you should say so.

Anchor times to the audience's timezone, not the user's, if those differ.

## The engagement round, which is not optional

20 minutes a day, before posting, not after. Build a list of 10:

- **5 reach** - accounts with an audience the user wants, where a good comment
  gets seen. Comment early, before the thread is 200 deep.
- **3 peers** - same size, same field. This is the group that reciprocates.
- **2 buyers** - people who could actually buy. Comment for weeks before any
  DM, and never pitch in a comment.

Hand the list to `/ig-comment`.

## Output

```
WEEK OF SEP 15

MON  engage only  (20 min, list below)
TUE  7:30pm  REEL      PROOF    #5  Time Collapse   - 5hr proposal to 20 min
WED  stories only + engage
THU  7:00pm  CAROUSEL  TEACH    Job B caption       - the 4-slide clause breakdown
FRI  7:30pm  REEL      OPINION  #2  Negative Command - stop doing discovery calls
SAT  -
SUN  6:00pm  REEL      STORY    #21 Mid-Sentence    - the refund email

STORIES  every day, 3 to 5 frames, question box on Thursday.

ENGAGE  (5 reach / 3 peers / 2 buyers)
  ...

Say "write Tuesday" and I will draft it.
```

Write the plan to `~/.claude/instagram/plan.md` so the other skills can read
it. Nothing is scheduled or posted anywhere. This is a plan and the user runs
it.
