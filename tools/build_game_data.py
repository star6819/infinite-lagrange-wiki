"""raw_all.json(비리비리 위키 공식 설정 덤프) + 함선 페이지 원문 → 사이트용 game_data.json"""
import json, re, sys, os

raw_path, names_path, pages_dir, out_path = sys.argv[1:5]
D = json.load(open(raw_path, encoding='utf-8'))
names = open(names_path, encoding='utf-8').read().split('\n')
page_of = {}
for i, n in enumerate(names, 1):
    p = os.path.join(pages_dir, f'{i}.txt')
    if os.path.exists(p):
        page_of[n] = open(p, encoding='utf-8').read()

KIND_BY_PREFIX = {'1': '전투기', '2': '호위정', '3': '호위함', '4': '구축함', '5': '순양함',
                  '6': '전투순양함', '7': '지원함', '8': '항공모함', '9': '기타'}
CLS = {'战机': '전투기', '护航艇': '호위정', '无人机': '무인기', '护卫舰': '호위함', '驱逐舰': '구축함',
       '巡洋舰': '순양함', '战列巡洋舰': '전투순양함', '支援舰': '지원함', '战列舰': '전투함', '航空母舰': '항공모함'}
ROW = {'前排': '전열', '中排': '중열', '后排': '후열'}
HITKEY = {'호위함': 'hitS', '구축함': 'hitS', '순양함': 'hitM', '전투순양함': 'hitL', '항공모함': 'hitL',
          '전투함': 'hitL', '지원함': 'hitL', '전투기': 'hitF', '호위정': 'hitC'}


def kind_of(sid, name):
    if '战列舰' in name and '巡洋' not in name:
        return '전투함'
    return KIND_BY_PREFIX.get(sid[0], '기타')


def wkind(w):
    t, nm = w.get('typ'), w.get('mod') or ''
    if w.get('act') == 4:
        return '수리 무인기'
    if t == 8:
        return '플라즈마 폭탄' if '等离子' in nm else '무인기'
    return {1: '캐논', 2: '레일건', 3: '이온 캐논', 4: '펄스 캐논', 5: '미사일', 6: '어뢰'}.get(t, '')


def sys_kind(name):
    if re.search('装甲|防护', name): return 'armor'
    if '动力' in name: return 'power'
    if '指挥' in name: return 'cmd'
    if re.search('能源|能量', name) and '武器' not in name and '攻击' not in name: return 'energy'
    if re.search('机库|舰载机|战机|搭载', name): return 'hangar'
    return 'weapon'


def near(text, key, span=900):
    i = text.find(key)
    return text[i:i + span] if i >= 0 else ''


def sec(ms):
    return None if ms is None else round(ms / 1000, 3)


out = []
for sid, v in D.items():
    sh = v['ship']; b = sh['base']; name = sh['name']
    kind = kind_of(sid, name)
    page = page_of.get(name, '')
    m = re.search(r'\|舰船站位=([^\s|]+)', page)
    row = ROW.get(m.group(1), '') if m else ''
    systems = []
    sysmap = {}
    for s in v.get('systems', []):
        e = {'id': s['id'], 'name': s['name'], 'hp': s.get('hp'), 'kind': sys_kind(s['name'])}
        systems.append(e); sysmap[int(s['id'])] = e
    affix = v.get('affix') or {}
    weps = []
    for wid, w in (v.get('weps') or {}).items():
        act = w.get('act')
        if act not in (1, 2, 4):
            continue  # 교란·관측 등 대미지가 없는 장비
        tiers = {}
        hits = {}
        for t, cn, h in w.get('hits') or []:
            k = CLS.get(cn)
            if not k: continue
            hits[k] = h
            if t < 9: tiers.setdefault(t, []).append(k)
        prio = ' > '.join(','.join(dict.fromkeys(tiers[t])) for t in sorted(tiers))
        hk = {}
        for k, h in hits.items():
            f = HITKEY.get(k)
            if f and f not in hk: hk[f] = h
        aff = affix.get(wid, [])
        aa_bonus = sum(a.get('p', 0) for a in aff if a['n'] == '防空特种弹药') - sum(a.get('p', 0) for a in aff if a['n'] == '防空轻量弹药')
        aa_cd = sum(a.get('p', 0) for a in aff if a['n'] == '防空高效循环')
        aa_du = sum(a.get('p', 0) for a in aff if a['n'] == '防空高速打击')
        crit = next((a.get('p') for a in aff if a['n'] == '暴击'), None)
        sysatk = [a.get('p') for a in aff if a['n'] == '攻击系统' and a.get('p')]
        icpt = [a.get('p') for a in aff if a['n'] == '拦截效果']
        wt = near(page, w.get('mod') or '@@')
        le = re.search(r'锁定效率：(\d+)%', wt)
        co = re.search(r'防空协同效率[^：]*：(\d+)%', wt)
        atk = float(w['atk']) if w.get('atk') not in (None, '') else 0
        base = {
            'type': 'energy' if act == 1 else 'physical',
            'damage': atk, 'weapons': w.get('n') or 1, 'attacks': w.get('rep') or 1,
            'cooldown': sec(w.get('cd')) or 0, 'duration': sec(w.get('dur')) or 0,
            'roundtrip': 0, 'coop': 100,
            'wk': wkind(w), 'lock': sec(w.get('lock')), 'prio': prio, **hk,
        }
        if w.get('fa') or w.get('fb'):
            base['out'] = sec(w.get('fa')); base['inb'] = sec(w.get('fb'))
        melt = next((a for a in aff if a['n'] == '装甲熔化'), None)
        if melt:
            mm = re.search(r'降低目标抵抗伤害(\d+)点，持续(\d+)秒，最多叠加(\d+)层', melt.get('d', ''))
            if mm: base['shred'], base['shredDur'], base['shredMax'] = int(mm.group(1)), int(mm.group(2)), int(mm.group(3))
        if crit:
            base['crit'] = crit // 1000; base['critDmg'] = crit % 1000
        if sysatk:
            probs = [p // 1000 % 1000 for p in sysatk]; coefs = [p % 1000 for p in sysatk]
            base['sysEff'] = max(probs)
            base['sysCoef'] = round(sum(a * c for a, c in zip(probs, coefs)) / max(1, sum(probs)) / 100, 3)
        ship_mode = aa_mode = None
        if act == 4:
            ship_mode = dict(base)
        else:
            ship_hit = any(k in hits for k in ('호위함', '구축함', '순양함', '전투순양함'))
            if (w.get('ship') or 0) > 0 or (not (w.get('aa') or 0) and ship_hit):
                ship_mode = dict(base)
            if (w.get('aa') or 0) > 0:
                aa_mode = dict(base)
                aa_mode['damage'] = atk + aa_bonus
                aa_mode['cooldown'] = round(base['cooldown'] * (1 - aa_cd / 100), 3)
                aa_mode['duration'] = round(base['duration'] * (1 - aa_du / 100), 3)
                aa_mode['coop'] = int(co.group(1)) if co else 100
                if le: aa_mode['lockEff'] = int(le.group(1))
        sysd = sysmap.get(int(w.get('sys') or 0))
        weps.append({'id': wid, 'name': w.get('mod'), 'sys': sysd['name'] if sysd else '', 'sysId': w.get('sys'),
                     'main': bool(w.get('mainSys')), 'ship': ship_mode, 'aa': aa_mode,
                     'raw': {'typ': w.get('typ'), 'act': act, 'at': w.get('at'), 'coef': w.get('coef'),
                             'icpt': icpt or None, 'affix': [a['n'] for a in aff] or None}})
    groups = [[str(o['id']) for o in v['groups'][k]] for k in sorted(v.get('groups') or {})]
    docks = []
    for dk, dv in sorted((v.get('docks') or {}).items()):
        for md in dv.get('mods') or [dv]:
            docks.append({'sys': str(int(sid) * 100 + int(dk)), 't': md.get('t'), 'l': md.get('l'), 'c': md.get('c'), 'm': md.get('m')})
    air_size = 0
    if kind == '전투기':
        mm = re.search(r'(轻型|中型|大型)战机用[^"]{0,8}矢量引擎', json.dumps(v, ensure_ascii=False))
        air_size = {'轻型': 1, '中型': 2, '大型': 3}[mm.group(1)] if mm else 2
        # 사용자 확인: 대형 전투기 (불프로그, 비타스 B010, 스팅레이, BR050 전 형)
        if sid in ('10801', '11601', '11901', '12601', '12602', '12603'): air_size = 3
    out.append({'id': sid, 'name': name, 'kind': kind, 'row': row,
                'hp': b.get('hp'), 'armor': b.get('resist'), 'shield': b.get('shield'),
                'energyResist': b.get('resist_energy'), 'systems': systems, 'weapons': weps, 'groups': groups, 'docks': docks, 'airSize': air_size})

meta = {'source': 'https://wiki.biligame.com/wjdlglr/ (MediaWiki:EnhTreeData1~8.js 공식 설정 덤프 + 함선 페이지)',
        'license': '비리비리 위키 콘텐츠. 사용 시 출처 표기 필요',
        'note': '기본값(강화·조정·정점 보너스 없음). 시간 단위 초. hit*=기본 명중률(%). '
                'sysEff/sysCoef는 공격시스템 코드에서 추정한 값. icpt는 원본 코드(해독 전).'}
json.dump({'meta': meta, 'ships': out}, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(out), 'ships', os.path.getsize(out_path), 'bytes')
