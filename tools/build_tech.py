"""raw_all.json → data/tech.json (함선별 테크 노드와 시뮬레이터용 효과) + game_data.json에 역할 추가"""
import json, re, sys, os

raw_path, names_path, pages_dir, game_path, out_path = sys.argv[1:6]
D = json.load(open(raw_path, encoding='utf-8'))
names = open(names_path, encoding='utf-8').read().split('\n')
pages = {}
for i, n in enumerate(names, 1):
    p = os.path.join(pages_dir, f'{i}.txt')
    if os.path.exists(p):
        pages[n] = open(p, encoding='utf-8').read()

CLS = {1: '전투기', 2: '호위정', 3: '호위함', 4: '구축함', 5: '순양함', 6: '전투순양함', 7: '지원함', 8: '전투함', 9: '항공모함'}
WK = [('火炮', ['캐논']), ('导弹/鱼雷', ['미사일', '어뢰']), ('导弹/火炮', ['미사일', '캐논']), ('导弹', ['미사일']), ('鱼雷', ['어뢰']),
      ('脉冲', ['펄스 캐논']), ('离子', ['이온 캐논']), ('轨道炮', ['레일건']), ('等离子', ['플라즈마 폭탄']), ('载机/无人机', ['무인기', '함재기 무기']),
      ('无人机', ['무인기'])]


def wk_filter(text):
    if '所有武器' in text or '系统内武器' in text and not any(k in text for k, _ in WK):
        return None
    for k, v in WK:
        if '/' in k and k in text:
            return v
    out = []
    for k, v in WK:
        if '/' not in k and k in text and not any(x in out for x in v):
            if k == '无人机' and '载机/无人机' in text:
                continue
            out += v
    return out or None


def levels(n, val_at_max, mx):
    """레벨별 값 (1..max)"""
    if n.get('pct'):
        return [round(x / 100, 3) for x in n['pct']][:mx]
    if n.get('res'):
        return n['res'][:mx]
    pl = None
    for r in n.get('fxRows', []):
        if r.get('pl'): pl = r['pl']; break
    if pl and max(float(x) for x in pl.values()) < 10000:
        return [round(float(pl[str(i)]), 3) for i in range(1, mx + 1) if str(i) in pl]
    return [round(val_at_max * (i + 1) / mx, 3) for i in range(mx)]


def pval(n, t):
    """문구의 첫 자리표시자({101}, {102} …)에 맞춰 seP를 풀어요. 1015 + {102} → 15"""
    p = n.get('seP') or 0
    m = re.search(r'\{1(0[123])\}', t)
    if m and p >= 1000:
        return p // 1000 if m.group(1) == '01' else p % 1000
    return p


COND = re.compile(r'(结构值|结构比例)(低于|降至|高于)|每\d+秒|每\{P\}秒|战斗开始后|持续\d+秒|单场战斗|一场战斗|对目标进行支援时|对目标进行干扰时|居于劣势|掩护|特种维修|每工作|每运行|连续命中|多支舰队|每存在')


def effects(n):
    t = n.get('seD') or ''
    mx = n.get('max') or 1
    p = pval(n, t)
    if p >= 100000:
        return []  # 다른 표를 가리키는 번호라 수치가 아니에요
    if 100 < p < 10000 and not re.search(r'抵抗|结构值提升', t):
        p = p / 100  # 500 → 5%
    if COND.search(t):
        return []  # 조건·시간 효과는 build_fx / build_tactics 가 fx로 만들어요
    rows = n.get('fxRows') or []
    E = []
    def add(tp, vmax, **kw):
        E.append({'t': tp, 'v': levels(n, vmax, mx), **kw})
    if re.search(r'舰船结构值提升', t): add('hp', p / 100 if not n.get('pct') else 0)
    elif re.search(r'系统结构值提[升高]', t): add('syshpMain' if '主系统' in t else 'syshp', p)
    elif '物理伤害抵抗提高' in t: add('armor', p)
    elif '能量伤害抵抗提高' in t: add('shield', p)
    elif '舰船闪避率提升' in t: add('evade', p)
    elif re.search(r'降低被导弹命中率|被导弹命中率下降', t):
        for r in rows:
            c, v = divmod(r['p'], 1000)
            E.append({'t': 'evM' if c == 5 else 'evT', 'v': [round(v * (i + 1) / mx, 3) for i in range(mx)]})
        if not rows: add('evM', p)
    elif '鱼雷命中率下降' in t: add('evT', p)
    elif '被直射武器命中率下降' in t: add('evD', p)
    elif '被制导武器命中率下降' in t: add('evM', p)
    elif re.search(r'暴击伤害提高', t) and '概率' not in t: add('critDmg', p)
    elif '概率额外造成' in t and '暴击' in t:
        r, d = divmod(p, 1000)
        E.append({'t': 'crit', 'v': [round(r * (i + 1) / mx, 3) for i in range(mx)], 'd': d})
    elif re.search(r'拦截率', t) and re.search(r'获得|提升', t) and '被拦截' not in t:
        c, v = divmod(p, 1000)
        E.append({'t': 'icpt', 'v': [round(v * (i + 1) / mx, 3) for i in range(mx)]})
    elif '被拦截率下降' in t: add('antiIcpt', p, f=wk_filter(t))
    elif re.search(r'系统受到暴击伤害下降', t): add('sysCritTaken', p)
    elif '受到暴击伤害下降' in t: add('critTaken', p)
    elif '提升对方武器锁定时间' in t: add('lockSlow', p)
    elif '锁定效率' in t: add('lockEff', p)
    elif re.search(r'选择目标时间下降|锁定目标速度加快', t): add('lockT', p, f=wk_filter(t))
    elif '命中' in t and ('提升' in t or '提高' in t):
        cls = []
        for r in rows:
            c, v = divmod(r['p'], 1000)
            if c in CLS and r['p'] >= 1000: cls.append(CLS[c])
        if cls:
            v = p % 1000 if p >= 1000 else p
            E.append({'t': 'hit', 'v': [round(v * (i + 1) / mx, 3) for i in range(mx)], 'cls': sorted(set(cls))})
        else:
            add('hit', p, f=wk_filter(t))
    elif re.search(r'伤害提[升高]', t) and '攻城' not in t and '维修' not in t:
        add('dmg', p, f=wk_filter(t))
    elif re.search(r'冷却时间(下降|减少)', t) and '每' not in t:
        add('cd', p, f=wk_filter(t))
        if '飞行时间' in t: add('rt', p, f=wk_filter(t))
    elif re.search(r'飞行时间(下降|减少)', t): add('rt', p, f=wk_filter(t))
    elif '打击间隔缩短' in t or re.search(r'持续时间(下降|减少|缩短)', t): add('dur', p, f=wk_filter(t))
    elif re.search(r'维修效果提升|维修效率', t): add('repair', p)
    return E


ROLEX = re.compile(r'\|职业=([^|\n<]*)')
TAGX = re.compile(r'\|TAG=([^|\n]*)')
out = {}
role = {}
for sid, s in D.items():
    nm = s['ship']['name']
    pg = pages.get(nm, '')
    m = ROLEX.search(pg); tg = TAGX.search(pg)
    role[sid] = {'role': re.sub(r'\{\{[^}]*\}\}|&nbsp;', ' ', m.group(1)).strip() if m else '', 'tags': tg.group(1).strip() if tg else ''}
    systems = []
    for sy in s['systems']:
        systems.append({'id': sy['id'], 'name': sy['name'], 'lim': sy.get('lim'), 'hp': sy.get('hp')})
    nodes = []
    for k, n in s['ingr'].items():
        if n.get('innate') or n['kind'] == 'tune': continue
        gate = s.get('pkGate', {}).get(k)
        if n.get('peak') and not gate: continue
        e = effects(n)
        if '机库' in (n.get('seD') or '') or '舰载机' in (n.get('seD') or ''):
            for x in e: x['hangar'] = True; x.pop('f', None)
        desc = re.sub(r'\{[^}]*\}', '□', n.get('seD') or '')
        nodes.append({'k': k, 'sys': str(n['sys']), 'kind': n['kind'], 'max': n.get('max') or 1,
                      'cost': n.get('cost') or [], 'par': [str(x) for x in (next((nd['par'] for sy in s['systems'] for nd in sy.get('nodes', []) if str(nd['k']) == k), []))],
                      'nm': next((nd['nm'] for sy in s['systems'] for nd in (sy.get('nodes', []) + sy.get('unlocks', [])) if str(nd['k']) == k), ''),
                      'd': desc, 'e': e})
        if gate:
            nodes[-1]['peak'] = {str(lv): g for lv, g in gate.items()}
            if not nodes[-1]['nm']:
                nodes[-1]['nm'] = '정점 강화'
    out[sid] = {'systems': systems, 'nodes': nodes}
    if s.get('pkAdds'):
        out[sid]['peakHp'] = [s['pkAdds'][str(i)].get('hp', 0) for i in range(1, len(s['pkAdds']) + 1)]

json.dump({'meta': {'source': 'wiki.biligame.com/wjdlglr MediaWiki:EnhTreeData1~8.js', 'note': '조정(调校) 제외. peak = 정점 등급별 강화 가능 레벨. e=시뮬레이터가 읽는 효과, v=레벨별 값'}, 'ships': out},
          open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
G = json.load(open(game_path, encoding='utf-8'))
RK=[('主力','주력'),('输出','딜러'),('主攻','주공'),('主C','메인딜'),('副C','서브딜'),('承伤','탱커'),('坦克','탱커'),('防御','방어'),('主T','메인탱'),('副T','서브탱'),
    ('火力支援','화력 지원'),('维修续航','수리·유지'),('护盾支援','실드 지원'),('支援','지원'),('辅助','보조'),('后勤','후방 지원'),('特种','특수'),('视野侦查','정찰'),('控制作业','제어 작업'),('情报','정보'),('防空','방공'),('侦察','정찰'),('；',' / ')]
def ko(x):
    for a,b in RK: x=x.replace(a,b)
    return x
for s in G['ships']:
    r=role.get(s['id'], {});s['role']=r.get('role','');s['roleKo']=ko(s['role']);s['tags']=re.sub(r'<!--.*?-->','',r.get('tags','')).strip()
    raw=D[s['id']]
    inn=[]
    for sy in raw['systems']:
        for i in sy.get('innates',[]):
            if i['nm'] in ('系统有限维修','系统损坏','系统自维修','巡航加速','舰队集火'):continue
            inn.append({'n':i['nm'],'d':(i.get('d') or i.get('tx') or '')[:200],'sys':sy['name']})
    s['innates']=inn
    pg=pages.get(s['name'],'')
    mm=re.search(r'\|旗舰=([^|\n<]*)',pg)
    s['flag']=[x.strip() for x in re.split(r'[,，、]',mm.group(1)) if x.strip()] if mm else []
    best=0
    for w in s['weapons']:
        for c in (w['raw'].get('icpt') or []):
            if c//1000==5: best=max(best,c%1000)
    s['icpt']=best
    names=' '.join(i['n'] for i in inn)
    s['icptScope']=('동일 열' if '区域防空' in names else '자신') if best else ''
json.dump(G, open(game_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
tot = sum(len(v['nodes']) for v in out.values()); mapped = sum(1 for v in out.values() for n in v['nodes'] if n['e'])
print('nodes', tot, 'with effects', mapped, 'size', os.path.getsize(out_path))
print('roles filled', sum(1 for r in role.values() if r['role']))
