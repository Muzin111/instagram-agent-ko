# 한국어 패치 안내

이 폴더는 Jake Schincariol의 instagram-agent-skill(MIT, https://github.com/Jakeschincariol/instagram-agent-skill, 2026-12-07 받은 판)을 한국어로 쓸 수 있게 고친 것입니다. 원본 라이선스(LICENSE)는 그대로 둡니다.

## 바꾼 파일

| 파일 | 바꾼 내용 |
|---|---|
| skills/ig-reel/hooks.json | 26개 공식마다 한국어 이름(`name_ko`)과 한국어 판별 패턴(`match_ko`) 추가 |
| skills/ig-reel/hookscore.py | 한글이 2자 이상인 훅은 한국어 기준으로 채점 |
| skills/ig-reel/beats.py | 한국어 대본은 음절 수와 초당 5.45음절로 시간 계산, 메모도 한국어 |
| skills/ig-viral/swipe.py | `match_ko`로 한국어 훅 분류, 길이는 어절 수로 셈 |
| skills/ig-caption/caption.py | 한글 해시태그, 한국어 행동 요청, 한국어 흔한 태그, "6장"처럼 한글이 붙은 숫자를 알아봄 |
| skills/*/SKILL.md (13개) | 한국어 요청 시 지킬 기준과 한국어 호출 표현 추가 |
| templates/voice.ko.md | 한국어 말투 파일 양식 |

영어 글은 모든 스크립트에서 고치기 전과 결과가 같습니다(영어 예문으로 확인).

## 근거와 한계

- 말속도 5.45음절/초: 한국어 문단 낭독 말속도 청년층 평균(412명, 4,528개 발화, 「한국어 발화 속도의 지역, 성별, 세대에 따른 특징 연구」, 2017). 릴스 화자는 젊은 층이 많다는 가정으로 고른 값입니다.
- 한국어 훅 패턴과 점수는 Claude가 쓴 예문으로만 시험했습니다. 실제 한국어 릴스에서의 정확도는 아직 확인하지 못했습니다.
- `ig-human`의 점수(detect.py, humanize.py)는 영어 기준 그대로입니다. 한국어 글은 SKILL.md의 한국어 AI 티 목록으로 검토합니다.
- 피드에서 "... 더 보기" 전에 보이는 한국어 글자 수는 확인하지 못했습니다.
