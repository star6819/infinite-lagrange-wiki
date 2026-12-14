"""고유 능력·지원 장비·전략 스킬 문구 → 시뮬레이터 특수 효과(fx)
game_data.json 함선에 fx, tech.json 노드에 fx를 추가"""
import json, re, sys

raw_path, game_path, tech_path = sys.argv[1:4]
D = json.load(open(raw_path, encoding='utf-8'))
G = json.load(open(game_path, encoding='utf-8'))
T = json.load(open(tech_path, encoding='utf-8'))

CO = [('安东尼奥斯', '안토니오스 재단'), ('诺玛', '노마 운송'), ('木星工业', '주피터 공업'), ('未央', '다운 조약'), ('盘古', '판게아 개발'), ('雷火', '썬더볼트 그룹'),
      ('神圣群星', '신성 성군 제국'), ('独立技术', '독립 기술'), ('海雷丁', '하이렛딘 가문'), ('流放者', '유배자'), ('旧帝国', '구 제국')]
def co_of(t):
    for k, v in CO:
        if k in (t or ''): return v
    return ''
KIND = {'护卫舰': '호위함', '驱逐舰': '구축함', '巡洋舰': '순양함', '战列巡洋舰': '전투순양함', '战机': '전투기', '护航艇': '호위정',
        '航空母舰': '항공모함', '支援舰': '지원함', '战列舰': '전투함'}
WK = [('脉冲', '펄스 캐논'), ('离子', '이온 캐논'), ('轨道炮', '레일건'), ('火炮', '캐논'), ('鱼雷', '어뢰'), ('导弹', '미사일'), ('等离子', '플라즈마 폭탄')]
UNSUP = re.compile(r'目标类型|攻击时|受到(对方|敌方)?(战机|攻击|舰载机)|目标结构|消灭目标|每运行|每经过|轮次|轮攻击|每\d+轮|损失舰船|封锁|撤退|伪装|识别|返回母舰|优先(攻击|打击|选择)|额外对|额外打击|无法按照|生产|隐蔽|战略打击|作业|开采')


def fill(desc, p1, p2, sk):
    def val(m):
        key = m.group(1)
        if key in ('P', 'T', 'C', 'L', 'LT'):
            return str((sk or {}).get(key, '?'))
        if not key.isdigit() or len(key) != 3:
            return '?'
        idx, part = int(key[0]), key[1:]
        p = {1: p1, 2: p2}.get(idx)
        if p is None: return '?'
        p = int(p)
        if part == '01': return str(p // 1000 if p >= 1000 else p)
        if part == '02': return str(p % 1000)
        if part == '03': return str(p % 1000)
        return '?'
    return re.sub(r'\{([A-Z0-9]+)\}', val, desc or '')


def parse(text):
    """채워진 문구 → fx dict 또는 None"""
    if not text or '?' in text or UNSUP.search(text):
        return None
    fx = {'who': 'self', 'eff': []}
    m = re.search(r'为本公司(\d+)个([^，,提]+?)提供引导', text)
    if m:
        fx['who'] = 'ally'; fx['count'] = int(m.group(1))
        fx['cls'] = [v for k, v in KIND.items() if k in m.group(2) and not (k == '巡洋舰' and '战列巡洋舰' in m.group(2))]
    if fx['who'] == 'ally' and '本公司' in text: fx['sameCo'] = True
    if fx['who'] == 'ally':
        pass
    elif re.search(r'舰队内后排舰船', text):
        fx['who'] = 'ally'; fx['row'] = '후열'
    elif re.search(r'舰队内.*舰船', text):
        fx['who'] = 'ally'
        c = co_of(text)
        if c: fx['co'] = c
    elif re.search(r'搭载的.*舰载机|舰船搭载舰载机|搭载舰载机', text):
        fx['who'] = 'ally'; fx['air'] = True
        c = co_of(text)
        if c: fx['co'] = c
    m = re.search(r'每(\d+)秒', text)
    if m: fx['period'] = int(m.group(1))
    m = re.search(r'战斗开始后(\d+)秒内|战斗前(\d+)秒', text)
    if m: fx['start'] = 0; fx['dur'] = int(m.group(1) or m.group(2))
    m = re.search(r'持续(\d+)秒', text)
    if m: fx['dur'] = int(m.group(1))
    m = re.search(r'结构(?:值|比例)(?:首次)?(?:降至|下降至|低于)(\d+)%', text)
    if m:
        fx['hp'] = int(m.group(1))
        fx['once'] = bool(re.search(r'只触发一次|仅触发一次|首次|一次战斗', text)) or fx['who'] == 'ally'
    main = bool(re.search(r'主武器|主炮', text))
    wk = [v for k, v in WK if k in text]
    energy = '能量武器' in text
    E = fx['eff']
    def add(s, v, **kw):
        e = {'s': s, 'v': v}
        if main and s in ('hit', 'dmg', 'cd', 'dur', 'crit'): e['main'] = True
        if wk and s in ('hit', 'dmg', 'cd', 'dur'): e['wk'] = wk
        if energy and s == 'dmg': e['dtype'] = 'energy'
        e.update(kw); E.append(e)
    for m in re.finditer(r'遭受(导弹|鱼雷|火炮|舰载机|能量武器|实弹类武器|脉冲炮)攻击的(命中率|伤害)下降：?(\d+)%', text):
        what, kind, v = m.group(1), m.group(2), int(m.group(3))
        s = {'导弹': 'evM', '鱼雷': 'evT', '火炮': 'evD', '脉冲炮': 'evD', '舰载机': 'evAir'}.get(what)
        if kind == '伤害': s = 'dmgTE' if what == '能量武器' else 'dmgTP'
        if s: add(s, v)
    m = re.search(r'受(导弹|鱼雷|脉冲炮)攻击命中率下降：?(\d+)%', text)
    if m: add({'导弹': 'evM', '鱼雷': 'evT', '脉冲炮': 'evD'}[m.group(1)], int(m.group(2)))
    m = re.search(r'被舰船命中的几率额外减少(\d+)%，被舰载机命中的几率额外减少(\d+)%', text)
    if m: add('evade', int(m.group(1))); add('evAir', int(m.group(2)) - int(m.group(1)))
    else:
        m = re.search(r'被舰船和舰载机命中的几率额外减少(\d+)%', text)
        if m: add('evade', int(m.group(1)))
    m = re.search(r'(?:被战机命中率|舰载机的攻击对自身的命中率额外|敌方对自身的攻击命中率额外)下降?降低?(\d+)%', text)
    if m: add('evAir' if '战机' in text or '舰载机' in text else 'evade', int(m.group(1)))
    for m in re.finditer(r'闪避率(?:提升|提高)：?(\d+)%', text):
        add('evade', int(m.group(1)))
    m = re.search(r'降低战舰闪避率：(\d+)%', text)
    if m: add('evade', -int(m.group(1)))
    m = re.search(r'对(战机|护航艇|护卫舰|驱逐舰)命中(?:率)?(?:提高|提升)：?(\d+)%', text)
    if m: add('hit', int(m.group(2)), vs=[KIND[m.group(1)]])
    elif re.search(r'命中(?:率)?(?:提升|提高)', text):
        m = re.search(r'命中(?:率)?(?:提升|提高)：?(\d+)%|额外附加(\d+)%的命中率', text)
        if m: add('hit', int(m.group(1) or m.group(2)))
    else:
        m = re.search(r'额外附加(\d+)%的命中率', text)
        if m: add('hit', int(m.group(1)))
    if not any(e['s'] == 'hit' for e in E):
        m = re.search(r'提[高升][^：，。]*?命中率：(\d+)%', text)
        if m and '对战机' not in text and '对护航艇' not in text: add('hit', int(m.group(1)))
    m = re.search(r'降低舰船主武器命中率：(\d+)%', text)
    if m: add('hit', -int(m.group(1)))
    m = re.search(r'缩短系统(?:内无人机)?主武器(\d+)%的攻击(?:持续时间)?和(\d+)%冷却时间', text)
    if m: add('dur', int(m.group(1))); add('cd', int(m.group(2)))
    else:
        m = re.search(r'冷却(?:时间)?(?:下降|缩短|减少|降低)(\d+)%', text)
        if m: add('cd', int(m.group(1)))
        m = re.search(r'(?:打击|攻击)(?:持续)?时间(?:缩短|降低)(\d+)%', text)
        if m: add('dur', int(m.group(1)))
    m = re.search(r'(?:伤害|主武器伤害)(?:提升|提高)：?(\d+)%', text) or re.search(r'提[升高][^，。：]*?伤害：(\d+)%', text)
    if m and '系统伤害' not in text and '暴击' not in text and '攻城' not in text: add('dmg', int(m.group(1)), **({'vsAir': True} if '空中目标' in text else {}))
    m = re.search(r'对舰船有(\d+)%概率额外造成(\d+)%暴击伤害，对舰载机有(\d+)%概率额外造成(\d+)%暴击伤害', text)
    if m:
        add('crit', int(m.group(1)), d=int(m.group(2)), vsShip=True); add('crit', int(m.group(3)), d=int(m.group(4)), vsAir=True)
    else:
        m = re.search(r'(\d+)%的?概率额外造成(\d+)%暴击伤害', text)
        if m: add('crit', int(m.group(1)), d=int(m.group(2)))
    m = re.search(r'锁定效率(?:提升|提高)?(\d+)%', text)
    if m: add('lockEff', int(m.group(1)))
    m = re.search(r'能量抵抗减少(\d+)%', text)
    if m: add('shield', -int(m.group(1)))
    m = re.search(r'(?:降低)?舰船(?:主武器)?(?:所有)?系统受到的暴击伤害：(\d+)%|降低舰船主武器系统受到的暴击伤害：(\d+)%', text)
    if m: add('sysCritTaken', int(m.group(1) or m.group(2)))
    else:
        m = re.search(r'(?:降低舰船受到的暴击伤害|遭受暴击伤害下降)：(\d+)%', text)
        if m: add('critTaken', int(m.group(1)))
    m = re.search(r'被拦截概率下降：(\d+)%', text)
    if m: add('antiIcpt', int(m.group(1)))
    m = re.search(r'每(\d+)秒，舰船内武器伤害提升(\d+)%，直到战斗结束', text)
    if m: fx['ramp'] = True
    if not E: return None
    if fx['who'] == 'ally' and fx.get('hp') and 'dur' not in fx: fx['dur'] = 60
    return fx


SKIP_INNATE = {'系统有限维修', '系统损坏', '系统自维修', '巡航加速', '舰队集火'}
gid_fx = {}
stats = {'ok': 0, 'skip': 0}
import os
names = open(os.path.join(os.path.dirname(raw_path), 'names.txt'), encoding='utf-8').read().split('\n')
pages_dir = os.path.join(os.path.dirname(raw_path), 'raw', 'pages')
co_by_name = {}
for i, nm in enumerate(names, 1):
    pp = os.path.join(pages_dir, f'{i}.txt')
    if os.path.exists(pp):
        m = re.search(r'\|所属=([^|\n<]*)', open(pp, encoding='utf-8').read())
        if m: co_by_name[nm] = co_of(m.group(1))
for s in G['ships']:
    raw = D[s['id']]
    s['co'] = co_by_name.get(s['name'], '')
    fxs = []
    for sy in raw['systems']:
        for i in sy.get('innates', []):
            if i['nm'] in SKIP_INNATE: continue
            d = i.get('d') or i.get('tx') or ''
            f = parse(fill(d, i.get('p'), None, None))
            if f:
                f.update({'n': i['nm'], 'src': '고유 능력', 'txt': d[:160], 'gsys': str(sy['id'])}); fxs.append(f); stats['ok'] += 1
            else: stats['skip'] += 1
    for w in raw['weps'].values():
        nm = w.get('mod') or ''
        n, cd, du = w.get('n') or 1, (w.get('cd') or 0) / 1000, (w.get('dur') or 0) / 1000
        if w.get('act') == 6 and '校射' in nm:
            fxs.append({'gsys': str(w.get('sys')), 'n': nm, 'src': '지원 장비', 'who': 'ally', 'count': n, 'start': 0, 'period': cd + du, 'dur': du, 'est': True,
                        'eff': [{'s': 'hit', 'v': 20}], 'txt': '교정 사격 무인기: 아군 명중률 +20% (커뮤니티 측정값 기준 추정)'})
        elif w.get('act') == 7 and '干扰' in nm:
            air = any(h[1] in ('战机', '护航艇') and h[0] == 1 for h in w.get('hits') or [])
            fxs.append({'gsys': str(w.get('sys')), 'n': nm, 'src': '교란 장비', 'who': 'enemy', 'count': n, 'start': 0, 'period': cd + du, 'dur': du, 'est': True, 'air': air,
                        'eff': [{'s': 'hit', 'v': -15}], 'txt': '정보 교란: 적 명중률 −15% (추정값, 실제 수치 미공개)'})
    s['fx'] = fxs
for sid, t in T['ships'].items():
    raw = D[sid]
    for n in t['nodes']:
        r = raw['ingr'].get(n['k'], {})
        if r.get('seSK') or re.search(r'每\{P\}秒|战斗开始后\{T\}秒', r.get('seD') or ''):
            txt = fill(r.get('seD'), r.get('seP'), r.get('p2'), r.get('seSK'))
            f = parse(txt)
            if f:
                f.update({'n': n['nm'], 'src': '전략 스킬', 'txt': txt[:160]}); n['fx'] = f
                n['d'] = txt
json.dump(G, open(game_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(T, open(tech_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(stats, 'tech skills', sum(1 for t in T['ships'].values() for n in t['nodes'] if n.get('fx')))
