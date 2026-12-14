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
cp game_data.json tech.json data/

# 3) (선택) 위키 함선에 반영
python3 tools/fill_ships.py data/ships.json game_data.json     # 기존 4척 매핑 갱신
python3 tools/bulk_add.py data/ships.json game_data.json       # 아직 없는 함급만 추가
```

## 파일
- `game_data.json`: 함선 기본값, 무기(록온·명중률·우선순위·출항/귀항), 시스템 체력, 모듈 슬롯, 격납고, 역할·회사·기함 전술, 특수 효과(fx)
- `tech.json`: 함선별 테크 노드(레벨별 효과, 비용, 선행, 시스템별 강화 개수 제한)와 전략 스킬(fx)
