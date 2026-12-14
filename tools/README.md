# 데이터 갱신 도구

비리비리 위키(wiki.biligame.com/wjdlglr)의 공식 설정 덤프로 `data/game_data.json`, `data/tech.json`을 다시 만드는 스크립트예요.
게임 패치 후 수치가 바뀌었을 때 사용해요. 원본 자료는 비리비리 위키 콘텐츠라 사용 시 출처를 밝혀야 해요.

## 순서

```bash
# 1) 원본 받기 (작업 폴더에서)
mkdir -p raw/pages
for i in 1 2 3 4 5 6 7 8; do curl -s -o raw/EnhTreeData$i.js "https://wiki.biligame.com/wjdlglr/index.php?title=MediaWiki:EnhTreeData$i.js&action=raw"; done
python3 tools/extract.py raw raw_all.json                     # JS를 실행하지 않고 JSON만 추출
# 함선 이름 목록(names.txt)과 각 함선 페이지 원문(raw/pages/N.txt, action=raw)을 받아 둡니다.

# 2) 변환
python3 tools/build_game_data.py raw_all.json names.txt raw/pages game_data.json
python3 tools/build_tech.py raw_all.json names.txt raw/pages game_data.json tech.json
python3 tools/build_fx.py raw_all.json game_data.json tech.json   # raw_all.json 옆에 names.txt, raw/pages가 있어야 해요
python3 tools/build_tactics.py raw_all.json data/tech.json data/game_data.json data/ships.json
#   특수 전술 테크(우선 타격·주기 버프·배치 변경·엄호·철수·시스템 공격 등)를 시뮬 효과로.
#   tools/tactics_more.py 가 나머지 문구를 처리하고, 전투와 무관한 항목은 tac='해당 없음'으로 표시해요.
#   뒤의 두 파일을 주면 함선 고유 '엄호 호위정' 능력도 fx로 넣어요.
cp game_data.json tech.json data/

# 3) (선택) 위키 함선에 반영
python3 tools/fill_ships.py data/ships.json game_data.json     # 기존 4척 매핑 갱신
python3 tools/bulk_add.py data/ships.json game_data.json       # 아직 없는 함급만 추가

# 4) 한국어로 옮기기 (여러 번 돌려도 같아요)
python3 tools/translate_ko.py data            # 함선·무기·시스템·테크 이름과 설명
python3 tools/translate_ko.py data --report   # 남은 중국어만 확인
```

## 테크 값 읽는 규칙 (build_tech.py)
- 자리표시자 `{102}`처럼 끝이 02·03이면 원본 값의 뒤 세 자리(1015 → 15%), 01이면 앞자리를 써요.
- 100~9999 사이 퍼센트 값은 100으로 나눠요(500 → 5%). 10만 이상은 다른 표 번호라 효과로 쓰지 않아요.
- 체력 조건·시간·지원·엄호처럼 조건이 붙은 문구는 상시 효과로 넣지 않고 build_tactics가 fx로 만들어요.
- '미사일/어뢰'처럼 무기 종류가 여럿이면 모두 대상으로 넣어요.
- 정점(巅峰) 노드도 넣어요. `peak`는 정점 등급별 강화 가능 레벨, 함선의 `peakHp`는 정점 등급별 추가 내구도예요.

## 한국어 이름
- `ko_names.py`: 게임 함선 ID → 한국 서버 표기. 한국 공식 홈페이지 공지(2022-04-22 시스템 내구도 조정 예고)의 함선 명칭 표와 나무위키 함종 문서를 기준으로 했고, 둘 다에 없는 건 `CHECK`에 이유를 적어 두었어요(위키 화면에 '이름 확인 필요'로 보여요).
- `ko_terms.txt`: 시스템·무기·격납고 용어집. 火炮=캐논, 舰炮=함포, 轨道炮=레일건, 重型=중형처럼 한국 서버 표기를 따랐어요.
- `ko_tech_names.txt`, `ko_sentences.txt`: 테크 이름과 화면에 나오는 테크 설명. 공식 한국어 자료가 없어 뜻을 살려 옮겼어요.
- 무기 이름은 게임 화면처럼 `"브랜드" 모델명`만 남겨요. 원문은 `nameCn`·`nmCn`·`dCn`과 위키 설명(원문: …)에 남아 있어요.

## 파일
- `game_data.json`: 함선 기본값, 무기(록온·명중률·우선순위·출항/귀항), 시스템 체력, 모듈 슬롯, 격납고, 역할·회사·기함 전술, 특수 효과(fx)
- `tech.json`: 함선별 테크 노드(레벨별 효과, 비용, 선행, 시스템별 강화 개수 제한)와 전략 스킬(fx)
