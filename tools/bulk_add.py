"""game_data.json의 함선을 위키(ships.json)에 일괄 추가. 이름은 자동 번역(한국 서버 표기와 다를 수 있음)."""
import json, sys, time, uuid

ships_path, game_path = sys.argv[1:3]
S = json.load(open(ships_path, encoding='utf-8'))
G = json.load(open(game_path, encoding='utf-8'))['ships']

CLS = {'102': 'SC002', '107': '샌드레이크', '108': '불프로그', '109': '스트릭스 A100', '112': '아스트로 트레이서', '113': '하이레딘의 충성', '114': '밸런서 앤더슨 SC020',
 '115': '비타스 A021', '116': '비타스 B010', '117': 'B192 뉴랜드', '118': '스포어 A404', '119': '스팅레이', '120': '잠비야 Aer410', '124': '미스트랄', '125': 'AT021', '126': 'BR050',
 '128': '썬더볼트 V022', '157': '메라크', '171': 'A101 래셔널', '181': 'A101 래셔널', '203': '사일런트 어새신', '204': 'CV-II003', '207': '레드비스트 7-13', '208': '셀룰러 디펜더',
 '209': '네뷸라 체이서', '210': '보이드 엘핀', '211': 'CV-M011', '212': '와일드파이어', '213': 'CV-T800', '214': 'S-레비 9', '215': '헤일밥', '216': '템펠 1', '217': '와일드파이어',
 '221': '섀도 오브 더 솜', '222': '펙다', '223': '스카이랜스', '281': '와일드파이어', '301': 'FG300', '302': '마레 트랑퀼리타티스', '303': '마레 누비움', '304': '제노스팅어', '305': '루비',
 '306': '노마 330', '307': '노마 M470', '308': '칼리라인', '311': '홀리 소울', '312': '마레 세레니타티스', '313': '마레 임브리움', '316': '렐리아트', '317': '트레이더', '318': '이노스트란케비아',
 '319': '지르콘', '323': '알카이드', '336': '노마 330', '371': '레이저', '373': '그림 리퍼', '375': 'XA-8', '377': 'XA-5', '378': 'XT-6', '382': 'XT-8', '383': '레이저', '386': '그림 리퍼',
 '387': '레이저', '401': 'AC721', '402': '에리스 I', '404': '세레스', '405': '타우러스', '406': '툰드라', '407': '툰드라', '408': '윙드 후사르', '410': '가디언', '411': '콰오아', '412': '알다브라',
 '413': '뱅가드', '414': '탈라사 플루오라이트', '415': '헬리오스', '420': '미자르', '471': '헬리오스', '472': '아르고스', '473': '보레아스', '474': 'XT-10', '475': 'XT-11', '482': 'AC721',
 '483': '보레아스', '484': '헬리오스', '488': '아르고스', '489': '보레아스', '491': '보레아스', '501': 'KCCPV2.0', '502': 'CAS066', '503': '이오', '504': '칼리스토', '505': '라이트 콘',
 '506': '키메라', '510': '프레데터', '511': '예거', '512': '코나마라 카오스', '513': '레인저', '514': '그리즐리', '520': '알리오스', '521': '크리테이셔스', '522': 'V055', '571': '스타 스위퍼',
 '572': '크래셔', '573': 'XT-20', '579': 'V055', '582': 'XT-20', '583': '크래셔', '585': '스타 스위퍼', '586': '라이트 콘', '602': '이터널 스톰', '603': 'ST59', '604': '콘스탄티누스 대제',
 '605': '우라노스의 창', '606': '썬더볼트 스타', '607': '플루투스의 방패', '608': '안톤타스 소드베어러', '613': '메그레즈', '682': '인디패티거블', '703': 'FSV830', '704': '가니메데',
 '705': '에디아카라', '801': '솔라 웨일', '802': 'CV3000', '803': '마셜 크럭스', '804': '이터널 헤븐스', '808': '두베', '809': '썬더러스 래디언스', '882': '솔라 웨일'}
WORDS = [('脉冲炮艇', '펄스 포정'), ('航空母舰', '항공모함'), ('战列巡洋舰', '전투순양함'), ('巡洋舰', '순양함'), ('驱逐舰', '구축함'), ('护卫舰', '호위함'), ('战列舰', '전투함'), ('支援舰', '지원함'),
 ('战斗机', '전투기'), ('攻击机', '공격기'), ('轰炸机', '폭격기'), ('侦察机', '정찰기'), ('拦截机', '요격기'), ('护航艇', '호위정'), ('炮艇', '포정'), ('导弹艇', '미사일정'), ('鱼雷艇', '어뢰정'),
 ('飞行坦克', '비행 전차'), ('调查船', '조사선'), ('运输船', '수송선'), ('观光船', '관광선'), ('登陆舰', '상륙함'), ('攻城舰', '공성함'), ('突击舰', '돌격함'), ('袭击舰', '습격함'),
 ('武库舰', '무기고함'), ('指挥舰', '지휘함'), ('未名者', '무명자'), ('区域防空', '구역 방공'), ('离子炮', '이온포'), ('脉冲炮', '펄스포'), ('轨道炮', '레일건'), ('等离子体', '플라즈마'),
 ('实验型', '실험형'), ('多用途', '다목적'), ('无人机', '무인기'), ('大气层', '대기권'), ('综合', '종합'), ('战术', '전술'), ('突击', '돌격'), ('导弹', '미사일'), ('鱼雷', '어뢰'),
 ('脉冲', '펄스'), ('重炮', '중포'), ('火炮', '화포'), ('重型', '중형'), ('轻型', '경형'), ('防空', '방공'), ('载机', '함재기'), ('支援', '지원'), ('防御', '방어'), ('防护', '방호'),
 ('装甲', '장갑'), ('侦察', '정찰'), ('侦查', '정찰'), ('特种', '특수'), ('拦截', '요격'), ('攻坚', '공성'), ('攻城', '공성'), ('两栖', '양서'), ('运载', '운반'), ('机动', '기동'),
 ('高速', '고속'), ('快速', '고속'), ('隐身', '스텔스'), ('集束', '집속'), ('攻击', '공격'), ('通用', '범용'), ('炮击', '포격'), ('维修', '수리'), ('信息', '정보'), ('电子', '전자'),
 ('武装', '무장'), ('战略', '전략'), ('战斗', '전투'), ('联合', '합동'), ('强击', '강습'), ('格斗', '격투'), ('预警', '조기경보'), ('突防', '돌파'), ('标准', '표준'), ('游骑兵级', ''),
 ('民用', '민간'), ('量子', '양자'), ('重型', '중형'), ('防卫', '방위'), ('作战', '작전'), ('护航', '호위'), ('火力', '화력'), ('高速', '고속'), ('试验型', '실험형'), ('脉冲', '펄스')]
WORDS.sort(key=lambda x: -len(x[0]))


def tr(t):
    out, i = [], 0
    while i < len(t):
        for k, v in WORDS:
            if t.startswith(k, i):
                if v: out.append(v)
                i += len(k); break
        else:
            if t[i] in '-·': out.append(' ')
            elif t[i].isascii(): out.append(t[i])
            i += 1
    s = ' '.join(x.strip() for x in out if x.strip())
    return s.replace('T E', 'TE').replace('  ', ' ').strip()


def build_systems(g):
    hp = {s['name']: s['hp'] for s in g['systems']}
    sid2name = {str(s['id']): s['name'] for s in g['systems']}
    wby = {}
    for w in g['weapons']:
        wby.setdefault(str(w['sysId']), []).append(w)
    def sysobj(sid, label, mod, slot, main):
        ws = wby.get(sid, [])
        return {'label': label, 'mod': mod, 'slot': slot, 'sysHp': hp.get(sid2name.get(sid, ''), ''), 'gsys': sid, 'sysName': sid2name.get(sid, ''),
                'sysType': '주무기' if main or any(w['main'] for w in ws) else '무기',
                'weapons': [{'name': w['name'], 'ship': w['ship'], 'aa': w['aa']} for w in ws]}
    L = ['M', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K']
    out = []
    grouped = set()
    if g.get('groups'):
        for gi, opts in enumerate(g['groups']):
            letter = L[gi] if gi < len(L) else f'S{gi}'
            for oi, sid in enumerate(opts):
                grouped.add(sid)
                out.append(sysobj(sid, f'{letter}{oi + 1}', True, letter, gi == 0))
        rest = [sid for sid in wby if sid not in grouped]
        start = len(g['groups'])
    else:
        rest = sorted(wby, key=lambda sid: not any(w['main'] for w in wby[sid]))
        start = 0
    for i, sid in enumerate(rest):
        k = start + i
        out.append(sysobj(sid, L[k] if k < len(L) else f'S{k}', False, '', False))
    return out


def make_def(g):
    d = {'hp': g['hp'], 'armor': g['armor'], 'shield': g['shield'], 'gid': g['id'], 'role': g.get('roleKo', ''), 'fx': g.get('fx', []), 'co': g.get('co', ''), 'flag': g.get('flag', []), 'docks': g.get('docks', []), 'airSize': g.get('airSize', 0),
         'src': f"비리비리 위키 공식 설정 덤프 #{g['id']} {g['name']} (이름 자동 번역)"}
    if g.get('row'): d['row'] = g['row']
    if g.get('icpt'): d['icpt'] = g['icpt']; d['icptScope'] = g['icptScope']
    by = {}
    for s in g['systems']: by.setdefault(s['kind'], s['hp'])
    for k, f in (('armor', 'armorSysHp'), ('power', 'powerSysHp'), ('cmd', 'cmdSysHp'), ('energy', 'energySysHp'), ('hangar', 'hangarSysHp')):
        if k in by: d[f] = by[k]
    return d


have = set()
for sh in S['ships']:
    for o in [sh] + sh.get('variants', []):
        if (o.get('def') or {}).get('gid'): have.add(o['def']['gid'][:3])
classes = {}
for g in G:
    if g['id'][0] == '9': continue
    classes.setdefault(g['id'][:3], []).append(g)
now = int(time.time() * 1000)
added = 0
for ck, gs in sorted(classes.items()):
    if ck in have: continue
    gs.sort(key=lambda x: x['id'])
    base = gs[0]
    cname = CLS.get(ck) or base['name'].split('-')[0]
    def suffix(g):
        segs = [x for x in g['name'].split('-')[1:] if x == 'TE' or (any(ord(c) > 127 for c in x) and not x.endswith(('型', '级', '号')))]
        return tr('-'.join(segs)) if segs else tr(''.join(c for c in g['name'] if ord(c) > 127))
    vlabel = lambda i, g: 'ABCDEFGH'[i] + ' ' + ' '.join(suffix(g).split(' ')[:-1] or suffix(g).split(' '))
    ship = {'id': str(uuid.uuid4()), 'name': f"{cname}{'' if base['kind'] in ('전투기', '호위정') else '급'}-{suffix(base)}", 'kind': base['kind'],
            'squad': '1', 'rating': '', 'desc': '원문: ' + ' / '.join(g['name'] for g in gs), 'systems': build_systems(base), 'def': make_def(base),
            'updatedAt': now}
    if len(gs) > 1:
        ship['vlabel'] = vlabel(0, base)
        ship['variants'] = [{'label': vlabel(i, g), 'systems': build_systems(g), 'def': make_def(g)} for i, g in enumerate(gs) if i > 0]
    S['ships'].append(ship); added += 1
json.dump(S, open(ships_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('added', added, 'total', len(S['ships']))
for s in S['ships'][-8:]: print(s['name'], '|', s.get('vlabel'), [v['label'] for v in s.get('variants', [])])
