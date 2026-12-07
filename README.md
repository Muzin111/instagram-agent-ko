# instagram-agent-ko: 인스타그램 스킬 13개 한국어 패치판

ACTS29 「AI로 SNS 콘텐츠 효율화」 수강생용입니다. 원본은 Jake Schincariol의 instagram-agent-skill(MIT)이고, 한국어 릴스·카드뉴스에 바로 쓸 수 있게 고쳤습니다. 무엇을 고쳤는지는 `NOTICE-KO.md`에, 원본 영어 설명은 `README.original.md`에 있습니다.

- 가입, API 키, 인스타그램 계정 연결이 없습니다. 초안만 쓰고, 게시는 내가 직접 합니다.
- Claude 데스크톱 앱의 **Code 탭**에서 씁니다(Claude Pro 이상 요금제).
- 스크립트는 Python 기본 기능만 써서 따로 설치할 패키지가 없습니다. PC에 Python이 없으면 Claude가 설치할지 먼저 묻습니다.

## 설치

### A. 말로 설치 (권장)

1. https://github.com/Muzin111/instagram-agent-ko 에서 Code → Download ZIP으로 zip 파일을 내려받아 작업 폴더(예: `콘텐츠작업`)에 넣습니다. 압축은 풀지 않아도 됩니다.
2. 데스크톱 앱 → Code 탭 → 그 작업 폴더를 엽니다.
3. 아래 문장을 붙여 넣습니다. 권한 창이 뜨면 무엇을 하는지 읽고 허용합니다.

```
작업 폴더에 있는 instagram-agent-ko zip 파일(이름이 instagram-agent-ko-main.zip일 수 있음)을 풀어서 skills 폴더 안의 ig-로 시작하는 폴더 13개를 내 스킬 폴더(~/.claude/skills/)에 복사해 줘.
templates/voice.ko.md는 ~/.claude/instagram/voice.md로 복사해 줘. 이미 있으면 덮어쓰지 말고 물어봐.
다 되면 "면접 첫 답 30초 공식"으로 한국어 훅 3개를 쓰고 hookscore.py로 점수를 매겨서 설치가 됐는지 보여 줘.
```

4. 스킬 목록에 안 보이면 새 대화를 엽니다.

### B. 플러그인 명령

Code 탭 입력창에 두 줄을 차례로 입력합니다.

```
/plugin marketplace add Muzin111/instagram-agent-ko
/plugin install instagram-agent-ko
```

말로 설치해도 됩니다.

```
https://github.com/Muzin111/instagram-agent-ko
이 스킬을 설치하고 /ig-reel이 작동하는지 한국어 훅 3개로 확인해 줘.
```

### C. 직접 복사

zip을 풀고 `skills/ig-*` 폴더 13개를 `C:\Users\내이름\.claude\skills\`(Mac은 `~/.claude/skills/`)에 복사합니다. 이 작업 폴더에서만 쓰려면 작업 폴더 안 `.claude/skills/`에 복사합니다.

## 처음 할 일: 내 말투 파일

모든 스킬이 작업 전에 `voice.md`를 읽습니다. 10분이면 됩니다.

```
아래 글은 내가 직접 쓴 캡션과 대본이야. 문장 길이, 자주 쓰는 표현, 존댓말 여부를 분석해서 ~/.claude/instagram/voice.md를 채워 줘. 결과물은 한국어로 쓴다고 맨 위에 적어 줘.
[내 글 세 개 붙여넣기]
```

## 이렇게 씁니다

슬래시 명령을 몰라도 "릴스 대본 써 줘"처럼 말하면 Claude가 맞는 스킬을 고릅니다.

| 하고 싶은 일 | 이렇게 말하기 |
|---|---|
| 릴스 대본 | `/ig-reel 면접 첫 답 30초 공식, 45초 분량. 첫 3초는 숫자로 시작.` |
| 훅 점수만 | `이 훅 세 개 hookscore.py로 점수 매겨 줘.` + 훅 붙여넣기 |
| 대본 시간표 | `이 대본 beats.py로 장면별 시간표 만들어 줘. 목표 45초.` |
| 카드뉴스 | `/ig-carousel 면접 첫 답 공식으로 카드뉴스 6장 문구 써 줘.` |
| 캡션 점검 | `/ig-caption 이 캡션 점검해 줘. 마지막 줄은 질문으로.` + 캡션 |
| AI 티 빼기 | `/ig-human 이 캡션 자연스럽게 고쳐 줘.` + 캡션 |
| 잘 된 릴스 분석 | `/ig-viral 분야: 면접 코칭. 비교할 계정은 먼저 제안하고 내 승인을 받아.` |
| 하나로 여러 개 | `/ig-repurpose 아래 글로 릴스 2개, 카드뉴스 1개 소재 뽑아 줘.` + 글 |

13개 전체: ig-reel(릴스 대본), ig-viral(잘 된 릴스 분석), ig-carousel(카드뉴스), ig-caption(캡션), ig-human(AI 티 빼기), ig-repurpose(재활용), ig-profile(프로필 점검), ig-plan(주간 계획), ig-story(스토리), ig-reply(내 게시물 댓글 답장), ig-comment(다른 계정에 남길 댓글), ig-dm(DM 초안), ig-audit(지난 게시물 성과 분석, 인사이트 캡처 첨부)

## 알아 둘 것

- **점수는 참고용입니다.** 훅 점수는 약한 훅(인사로 시작, 숫자 없음, 너무 김)을 거르는 데는 쓸 만하지만 어떤 훅이 조회수가 잘 나올지는 맞히지 못합니다. 원본 개발자도 그렇게 밝혔습니다. 올린 뒤 내 인사이트 숫자를 믿습니다.
- **한국어 기준은 아직 실제 한국어 릴스로 검증하지 않았습니다.** 말속도 기준(초당 5.45음절)은 한국어 발화 연구의 청년층 평균입니다. 내 말속도를 재서 `voice.md`에 적으면 그 값으로 계산합니다.
- **AI 티 빼기(ig-human)의 점수 도구는 영어 기준입니다.** 한국어 글은 점수 대신 SKILL.md의 한국어 목록으로 고칩니다.
- **실행 명령은 읽고 승인합니다.** Code 탭을 Manual 모드로 두면 Claude가 무엇을 실행하는지 매번 보여 줍니다.
- **숫자는 지어내지 않습니다.** 조회수·매출을 모르면 빈칸으로 두라고 스킬에 적혀 있습니다.
- **모르는 사람이 만든 스킬은** 설치 전에 "SKILL.md와 스크립트가 무엇을 실행하는지 먼저 읽어 줘"라고 요청하는 습관을 들입니다. 이 패치판도 마찬가지입니다.
