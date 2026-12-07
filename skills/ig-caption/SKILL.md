---
name: ig-caption
description: >-
  Write the Instagram caption - the line that survives the "... more" cut, the
  body, the single ask, the search terms and the three hashtags - and lint it
  before it goes out. Use when the user says "write the caption", "caption this",
  "what do I put in the description", has a reel or a carousel ready and needs
  the text, or asks about hashtags.
  Korean requests too: 캡션 써 줘, 캡션 점검, 게시물 문구, 더 보기 앞 첫 줄.
---

# ig-caption


## 한국어로 쓸 때 (ACTS29 한국어 패치)

- 사용자가 한국어로 요청하면 결과물(훅, 대본, 화면 자막, 캡션, 카드 문구, 댓글, DM)은 모두 한국어로 씁니다. 말투는 `voice.md`를 따르고, 없으면 존댓말로 씁니다. 아래 본문의 영어 예문은 구조만 참고하고 그대로 번역하지 않습니다.
- 본문의 영어 단어 수 기준은 한국어에서 이렇게 바꿔 씁니다. 원본 기준을 한국어 글자 수로 환산한 값이라 절대 기준은 아닙니다.
  - 화면 자막·표지 "6단어 이하" → 12자 이하
  - 카드 제목 "3~7단어" → 15자 이하, 카드 본문 "25단어 이하" → 40자 이하
  - 말하는 시간은 초당 5.45음절로 계산합니다(`beats.py`가 한국어 대본을 자동으로 이렇게 잽니다).
- 금액은 원(만 원) 단위로, 예시는 한국의 서비스 업종(코칭, 컨설팅, 강의, 디자인 등)으로 듭니다.
- 이 묶음의 스크립트 중 `hookscore.py`, `beats.py`, `swipe.py`, `caption.py`는 한국어를 판단합니다. `ig-human`의 `detect.py`, `humanize.py`는 영어 기준이라 한국어 글에는 점수를 근거로 쓰지 않습니다.
- 조회수, 팔로워, 매출 같은 숫자는 지어내지 않습니다. 모르면 빈칸으로 두고 물어봅니다.
- 피드에서 "... 더 보기" 전에 보이는 글자 수(원본 125자)는 영어 기준 추정입니다. 한국어에서 몇 자까지 보이는지는 확인하지 못했습니다. 첫 줄은 30자 안에서 끝내는 쪽을 권합니다.
- `caption.py`는 한글 해시태그, 한국어 행동 요청("댓글에 '자료' 남겨 주세요", "저장해 두세요" 등), 한국어 흔한 태그(#소통, #맞팔 등)를 알아봅니다. 결과 표의 영어 항목 이름은 한국어로 풀어서 설명합니다.

One tool lives in this folder and it runs:

```bash
python3 caption.py caption.txt
python3 caption.py caption.txt --keywords "client proposals,agency pricing"
```

It prints the caption the way the feed prints it: the first 125 characters in a
box, everything else behind the tap. Read that box before you read anything
else you wrote.

## First, decide which job this caption has

This is the decision that ruins captions when it is skipped.

**Job A: the video already hooked them.** A Reel carries its own hook in the
first two seconds, spoken and on screen. The caption is not a second hook and
competing with the video is how you lose both. Its job is the ask, the context
that makes the ask make sense, and the words people search.

**Job B: the caption is the content.** A photo, a single image, a carousel
cover that opens a loop. Here line one is the hook and it works exactly like a
Reel hook: concrete, short, and cut off at a cliff rather than mid-clause.

Ask which one you are writing. If the user has a Reel with a strong hook,
write A and say why.

## The shape

```
Line 1      125 characters of visible space. Job A: the ask, plainly.
            Job B: the hook.
            Never a greeting, never a hashtag, never an emoji as the first
            character.
Body        short paragraphs, one line of white space between each. Two to six
            of them. This is where the search terms live.
The ask     one. Comment a keyword, save it, or DM. One.
Hashtags    up to five, on their own line at the bottom, or none.
```

Limit is 2,200 characters and almost nothing needs 2,200. A caption that earns
the tap and then delivers 600 characters beats one that delivers 1,800.

## Hashtags, honestly

Hashtags are not a reach lever any more, and the platform has now said so with
a product change. **Instagram capped hashtags at five per post on 18 December
2025**, down from thirty, telling creators that "using fewer (up to 5) more
targeted hashtags, rather than many generic ones" performs better. Adam Mosseri
had already said in February 2025 that hashtags do not work to increase reach
and are a label, not a distribution lever.

So: up to five, specific, as topic labels. If the user has a block of twenty
saved in their notes app, that block is now dead weight and the linter will
fail it.

`#viral`, `#fyp`, `#explorepage`, `#foryou` describe nothing. Cut them.

## Search terms matter more than hashtags now

Instagram search reads the caption text. So the phrase the user wants to be
found for goes in the caption as a phrase a human would type, in a sentence
that reads normally. "Client proposals" as words in line three, not
"#clientproposals" in a block at the bottom.

Ask for two or three of those terms, then pass them to the linter:

```bash
python3 caption.py draft.txt --keywords "client proposals,agency pricing"
```

## Rules

- **No link in the caption.** Captions are not clickable. A URL in the body is
  dead text that says "I do not use this platform". Bio or DM.
- **One ask.** Two asks is the same as none. `caption.py` counts them.
- **The keyword ask needs a keyword people can type.** One word, no spaces, no
  emoji, and say it out loud in the video too. `Comment CONTRACT` works.
  `Comment "the contract guide"` does not.
- **Write the first comment separately** if there is a link. Say so in the
  receipt.
- **Emoji as punctuation, not decoration.** The linter flags anything over
  4 per 100 characters.
- **Alt text is worth 20 seconds.** For carousels and photos, write it. It is
  read by screen readers and by Instagram.

## The loop

1. Decide Job A or Job B and say which.
2. Draft it.
3. Run `/ig-human` on it. Captions are short, so slop is louder here than
   anywhere else in the pack.
4. Run `caption.py` with the user's search terms. Fix every FAIL. Decide on
   every WARN out loud rather than silently.
5. Print the copy-ready block, then the receipt:

```
CAPTION READY
job:        A - the reel carries the hook
visible:    118 of 125 characters used before the cut
ask:        one, comment CONTRACT
hashtags:   3
search:     "client proposals" in line 3, "agency pricing" in line 5
linter:     READY
```

Nothing is posted. The user pastes it.
