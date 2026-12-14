"""ships.json의 기존 함선에 game_data.json의 전투 스탯·시뮬레이터 필드를 채움 (기존 대미지 등은 건드리지 않음)"""
import json, re, sys, time

ships_path, game_path = sys.argv[1:3]
S = json.load(open(ships_path, encoding='utf-8'))
G = {s['id']: s for s in json.load(open(game_path, encoding='utf-8'))['ships']}
SRC = '비리비리 위키 공식 설정 덤프 (wiki.biligame.com/wjdlglr) #{}'
# 사이트 함선 이름 → [기본형 id, 변형1 id, ...] (변형 순서는 ships.json 순서)
MAP = {
    '콘스탄티누스 대제급-종합 전투순양함': ['60401'],
    '제노스팅어급-전술 호위함': ['30401', '30402'],
    '지르콘급-돌격 호위함': ['31901', '31902'],
    'FG300': ['30101', '30102', '30103'],
}
SIMK = ['shred', 'shredDur', 'shredMax', 'wk', 'lock', 'prio', 'hitS', 'hitM', 'hitL', 'hitF', 'hitC', 'out', 'inb', 'crit', 'critDmg', 'sysEff', 'sysCoef', 'lockEff']


def codes(name):
    return set(c.upper() for c in re.findall(r'[A-Za-z]{1,5}[0-9]*-[0-9A-Za-z\-x/]+|[A-Za-z]+[0-9]{2,}', name or ''))


def num(x):
    try: return float(x)
    except Exception: return None


def match(uw, gws):
    uc = codes(uw.get('name'))
    best, bs = None, 0
    for gw in gws:
        sc = len(uc & codes(gw['name'])) * 10
        for m in ('ship', 'aa'):
            a, b = uw.get(m), gw.get(m)
            if a and b and num(a.get('damage')) == num(b.get('damage')) and num(a.get('cooldown')) == num(b.get('cooldown')):
                sc += 3
        if sc > bs: best, bs = gw, sc
    return best if bs > 0 else None


def fill(target, g):
    sysbykind = {}
    for s in g['systems']:
        sysbykind.setdefault(s['kind'], s['hp'])
    d = target.setdefault('def', {})
    d.update({'hp': g['hp'], 'armor': g['armor'], 'shield': g['shield'], 'src': SRC.format(g['id']) + ' ' + g['name']})
    if g['row']: d['row'] = g['row']
    d['gid'] = g['id']; d['role'] = g.get('roleKo', ''); d['fx'] = g.get('fx', []); d['co'] = g.get('co', ''); d['flag'] = g.get('flag', []); d['docks'] = g.get('docks', []); d['airSize'] = g.get('airSize', 0)
    if g.get('icpt'): d['icpt'] = g['icpt']; d['icptScope'] = g['icptScope']
    for k, f in (('armor', 'armorSysHp'), ('power', 'powerSysHp'), ('cmd', 'cmdSysHp'), ('energy', 'energySysHp'), ('hangar', 'hangarSysHp')):
        if k in sysbykind: d[f] = sysbykind[k]
    sys_hp = {s['name']: s['hp'] for s in g['systems']}
    report = []
    for sy in target['systems']:
        for uw in sy.get('weapons', []):
            gw = match(uw, g['weapons'])
            if not gw and sy['label'].startswith('M'):
                gw = next((x for x in g['weapons'] if x['main']), None)
            if not gw:
                report.append(f"  - {sy['label']} {uw.get('name')}: 짝 없음"); continue
            sy['sysHp'] = sys_hp.get(gw['sys'], sy.get('sysHp')); sy['gsys'] = str(gw['sysId'])
            sy['sysType'] = '주무기' if gw['main'] else '무기'
            for m in ('ship', 'aa'):
                if uw.get(m) and gw.get(m):
                    for k in SIMK:
                        if gw[m].get(k) not in (None, ''):
                            uw[m][k] = gw[m][k]
            report.append(f"  - {sy['label']} {uw.get('name')} ↔ {gw['name']}")
    return report


now = int(time.time() * 1000)
for sh in S['ships']:
    ids = MAP.get(sh['name'])
    if not ids: continue
    print(sh['name'])
    print('\n'.join(fill(sh, G[ids[0]])))
    for v, gid in zip(sh.get('variants', []), ids[1:]):
        print(' 변형', v['label'], '→', G[gid]['name'])
        print('\n'.join(fill(v, G[gid])))
    sh['updatedAt'] = now
json.dump(S, open(ships_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
