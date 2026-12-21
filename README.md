# Daily Phrase 문장 은행

Daily Phrase 어플이 매일 내려받는 문장 모음입니다. API를 쓰지 않고, 여기에 쌓아 둔 문장에서 사용자의 난이도에 맞는 것을 골라 보여줍니다.

## 구조

```
bank/index.json        언어·난이도별 문장 수 (도구가 자동으로 씀)
bank/EN/B1.json        영어 B1 문장들
inbox/                 추가할 때 쓴 원본 줄 파일 (기록용)
tools/bank.py          추가·검사 도구
```

어플은 `<주소>/bank/<언어>/<난이도>.json`을 받습니다. 저장소를 GitHub에 공개로 올리면 주소는
`https://raw.githubusercontent.com/<계정>/<저장소>/main/bank` 이고, 이 값을 어플 프로젝트 `gradle.properties`의 `bankUrl`에 넣습니다.

어플은 아직 받은 적 없는 문장을 **파일에 적힌 순서대로** 가져갑니다. 그래서 문장은 항상 끝에 추가하고, 이미 올린 문장은 지우거나 순서를 바꾸지 않습니다(오타 수정은 괜찮습니다).

## 문장 추가하기

1. `inbox/날짜-언어.txt` 파일을 만듭니다. 첫 줄은 `@언어코드`, 그다음 한 줄에 한 문장:

   ```
   난이도|주제|문장|한국어 뜻|읽는 법|쓰는 상황|단어=뜻;단어*=뜻
   ```

   - 난이도: A1 A2 B1 B2 C1 C2
   - 주제: daily work travel food feelings social shopping health plans opinions manners home phone hobbies study news
   - 읽는 법: 일본어는 `ひらがな (romaji)`, 중국어는 병음, 라틴 문자 언어는 비워 둠
   - 단어 뒤 `*`: 시험에 나오는 어려운 단어. 하나라도 있으면 그 문장에 "시험 단어" 표시가 붙음

2. `python tools/bank.py add inbox/파일.txt` — 겹치는 문장은 건너뛰고, id를 붙이고, 검사한 뒤 `index.json`을 다시 씁니다.
3. `python tools/bank.py status` 로 남은 분량을 확인하고 커밋·푸시합니다.

## 문장 기준

- 원어민이 실제로 자주 쓰는 자연스러운 문장. 교과서식 예문은 피합니다.
- 난이도에 맞는 길이와 어휘. A1은 아주 짧은 기본 표현, C2는 관용구와 격식 표현.
- 난이도마다 네 문장 중 한 문장쯤은 시험 단어(`*`)를 넣습니다. A1은 넣지 않아도 됩니다.
- 한 번에 올리는 묶음 안에서 주제를 고르게 섞습니다.

## 매일 자동으로 채울 때의 순서

1. `python tools/bank.py status`로 분량이 가장 적은 언어·난이도를 확인합니다.
2. 적은 곳부터 난이도마다 3~6문장씩 새로 씁니다. 그 언어의 기존 파일을 읽어 겹치지 않게 합니다.
3. `add`로 넣고, 검사가 통과하면 커밋·푸시합니다.
