"""특수 전술 테크(효과 수치가 없는 강화 옵션) → 시뮬레이터 효과.

python3 tools/build_tactics.py raw_all.json data/tech.json

build_fx.py 다음, translate_ko.py 전에 돌려요. 여러 번 돌려도 결과가 같아요.
- 노드에 fx(시간·조건 효과 목록), e(상시 효과), dk(수치를 채운 한국어 설명), tac(반영 방식) 을 붙여요.
- tac: '반영' = 문구 그대로, '근사' = 시뮬레이터 구조상 비슷하게 바꿔 반영
새 효과 종류(sim.js가 읽어요)
  prio  : 목표 우선순위 맨 앞에 cls(함종)를 넣어요. 그 함종이 적에 있을 때만 의미가 있어요.
  follow: 모든 무기가 주무기 목표를 같이 쳐요.
  mute  : 주무기 외 무기를 멈춰요.
  rep   : 1회 공격당 타격 횟수 +v
  row   : 배치 열 변경(e.v=['전열'] 등)
  fleetFocus: 함대 집중 공격(기함 전술 '함대 집중 공격'과 같은 규칙)을 켜요.
"""
import json, os
import re, sys
sys_path_dir = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, sys_path_dir)
from tactics_more import handle_more  # noqa: E402
raw_path, tech_path = sys.argv[1:3]
extra = sys.argv[3:]  # (선택) game_data.json ships.json: 함선 고유 '엄호' 능력을 fx로 넣어요
R = json.load(open(raw_path, encoding='utf-8'))
T = json.load(open(tech_path, encoding='utf-8'))

SUPER = ['전투순양함', '항공모함', '전투함', '지원함']
CLS_TXT = [('小型主力舰', ['호위함', '구축함']), ('超主力舰', SUPER), ('战列巡洋舰及巡洋舰', ['전투순양함', '순양함']), ('重型舰船', ['순양함'] + SUPER),
           ('战斗机和拦截机', ['전투기']), ('航空母舰', ['항공모함']), ('战列巡洋舰', ['전투순양함']), ('护航艇', ['호위정']), ('巡洋舰', ['순양함'])]
WK = [('脉冲', '펄스 캐논'), ('离子', '이온 캐논'), ('轨道炮', '레일건'), ('火炮', '캐논'), ('鱼雷', '어뢰'), ('导弹', '미사일')]


def cls_of(t):
    for k, v in CLS_TXT:
        if k in t:
            return v
    return None


def res_levels(g):
    """레벨별 수치가 다른 표(resolved)에 있으면 그 목록"""
    for r in g.get('fxRows') or []:
        pl, rs = r.get('pl'), r.get('resolved')
        if pl and rs:
            out = []
            for i in range(1, (g.get('max') or 1) + 1):
                x = rs.get(str(int(pl.get(str(i), 0))))
                if isinstance(x, list):
                    x = x[0] if x else None
                if not isinstance(x, dict):
                    return None
                out.append(x.get('p'))
            return out
    return None


def fill(g):
    P = {1: g.get('seP')}
    rows = g.get('fxRows') or []
    for i in range(2, 9):
        P[i] = g.get(f'p{i}')
        if P[i] is None and len(rows) >= i and rows[i - 1].get('p') is not None and '{%d' % i in (g.get('seD') or ''):
            P[i] = rows[i - 1]['p']
    rl = res_levels(g)
    if not P[1] and rl:
        P[1] = rl[-1]
    sk = g.get('seSK') or {}

    def val(m):
        key = m.group(1)
        if key in ('P', 'T', 'C', 'L', 'LT'):
            return str(sk.get(key, '?'))
        if not (key.isdigit() and len(key) == 3):
            return '?'
        p = P.get(int(key[0]))
        if p is None:
            return '?'
        p = int(p)
        part = key[1:]
        if part == '01':
            return str(p // 1000 if p >= 1000 else p)
        return str(p % 1000)
    return re.sub(r'\{([A-Z0-9]+)\}', val, g.get('seD') or '')


def nums(t):
    return [float(x) for x in re.findall(r'(\d+(?:\.\d+)?)', t)]


def lv(v, mx):
    return [round(v * (i + 1) / mx, 3) for i in range(mx)] if mx > 1 else [v]


def handle(t, mx, RL=None):
    """채운 문구 → (fx 목록, e 목록, 한국어 설명, 반영 방식) 또는 None"""
    F, E = [], []
    if '?' in t:
        return None
    # ── 목표 우선순위
    m = re.match(r'^敌方包含(超主力舰|护航艇)时，优先派出舰载机/无人机对其进行攻击，并缩短舰载机/无人机主武器的攻击持续时间(\d+)%。$', t)
    if m:
        c = cls_of(m.group(1)); v = int(m.group(2))
        F.append({'who': 'ally', 'ownAir': True, 'eff': [{'s': 'prio', 'cls': c}, {'s': 'dur', 'v': v, 'main': True, 'vs': c}]})
        F.append({'who': 'self', 'eff': [{'s': 'prio', 'cls': c, 'wk': ['무인기']}, {'s': 'dur', 'v': v, 'wk': ['무인기'], 'vs': c}]})
        return F, E, f'적에 {"·".join(c)}이 있으면 이 함선의 함재기·무인기가 먼저 노리고, 그 목표를 칠 때 주무기 공격 시간 {v}% 감소', '반영'
    m = re.match(r'^(?:本舰船|舰船)?主武器优先打击(.+?)目标。?$', t) or re.match(r'^优先打击(重型舰船|战斗机和拦截机|航空母舰)(?:目标)?$', t)
    if m:
        c = cls_of(m.group(1))
        if c:
            main = '主武器' in t
            F.append({'who': 'self', 'eff': [dict({'s': 'prio', 'cls': c}, **({'main': True} if main else {}))]})
            return F, E, f'{"주무기가 " if main else ""}{"·".join(c)}을(를) 우선 타격', '반영'
    m = re.match(r'^对方包含(航空母舰|战列巡洋舰)时，优先对其(?:进行)?打击(?:，并提高(\d+)%伤害)?。$', t)
    if m:
        c = cls_of(m.group(1)); eff = [{'s': 'prio', 'cls': c}]
        if m.group(2):
            eff.append({'s': 'dmg', 'v': int(m.group(2)), 'vs': c})
        F.append({'who': 'self', 'eff': eff})
        return F, E, f'적에 {"·".join(c)}이 있으면 우선 타격' + (f', 그 목표 대미지 {m.group(2)}% 증가' if m.group(2) else ''), '반영'
    m = re.match(r'^优先对敌方护航艇进行攻击，并提升主武器伤害(\d+)%。$', t)
    if m:
        F.append({'who': 'self', 'eff': [{'s': 'prio', 'cls': ['호위정']}, {'s': 'dmg', 'v': int(m.group(1)), 'main': True, 'vs': ['호위정']}]})
        return F, E, f'호위정을 우선 공격, 호위정 대상 주무기 대미지 {m.group(1)}% 증가', '반영'
    # ── 주기 효과
    m = re.match(r'^每(\d+)秒时，缩短系统(?:内无人机)?主武器(\d+)%的(?:攻击持续时间|攻击)和(\d+)%冷却时间，持续(\d+)秒(?:，冷却(\d+)秒)?。$', t)
    if m:
        P, a, c, d = map(int, m.group(1, 2, 3, 4))
        dr = '무인기' if '无人机' in t else None
        e1 = {'s': 'dur', 'v': a, 'main': True}; e2 = {'s': 'cd', 'v': c, 'main': True}
        if dr:
            e1 = {'s': 'dur', 'v': a, 'wk': ['무인기']}; e2 = {'s': 'cd', 'v': c, 'wk': ['무인기']}
        F.append({'who': 'self', 'period': P, 'dur': d, 'eff': [e1, e2]})
        return F, E, f'{P}초마다 {d}초 동안 {"무인기 " if dr else ""}주무기 공격 시간 {a}%·쿨타임 {c}% 감소', '반영'
    m = re.match(r'^每(\d+)秒时，缩短系统主武器(\d+)%的冷却时间，同时关闭系统其他武器，持续(\d+)秒(?:，冷却(\d+)秒)?。$', t)
    if m:
        P, c, d = map(int, m.group(1, 2, 3))
        F.append({'who': 'self', 'period': P, 'dur': d, 'eff': [{'s': 'cd', 'v': c, 'main': True}, {'s': 'mute', 'v': 1}]})
        return F, E, f'{P}초마다 {d}초 동안 주무기 쿨타임 {c}% 감소, 다른 무기는 멈춤', '반영'
    m = re.match(r'^每(\d+)秒令(?:系统内|舰船内)所有(?:(火炮|鱼雷))?武器(?:跟随(?:主武器|本系统(?:主)?武器))?(?:集中单一目标)?打击，(?:所有)?武器冷却时间下降(\d+)%，持续(\d+)秒。$', t)
    if m:
        P = int(m.group(1)); c = int(m.group(3)); d = int(m.group(4))
        eff = [{'s': 'follow', 'v': 1}, {'s': 'cd', 'v': c}]
        if m.group(2):
            w = dict(WK)[m.group(2)]
            eff = [{'s': 'follow', 'v': 1, 'wk': [w]}, {'s': 'cd', 'v': c, 'wk': [w]}]
        F.append({'who': 'self', 'period': P, 'dur': d, 'eff': eff})
        return F, E, f'{P}초마다 {d}초 동안 {"모든 " + dict(WK)[m.group(2)] if m.group(2) else "모든 무기"}가 주무기 목표를 같이 치고 쿨타임 {c}% 감소', '반영'
    m = re.match(r'^每(\d+)秒令舰船搭载的舰载机跟随本系统武器攻击，武器冷却时间下降(\d+)%，持续(\d+)秒。$', t)
    if m:
        P, c, d = map(int, m.group(1, 2, 3))
        F.append({'who': 'ally', 'ownAir': True, 'period': P, 'dur': d, 'eff': [{'s': 'cd', 'v': c}]})
        return F, E, f'{P}초마다 {d}초 동안 탑재 함재기 쿨타임 {c}% 감소(같은 목표 공격은 미반영)', '근사'
    m = re.match(r'^每(\d+)秒(?:时，)?令所有武器锁定临近排范围内对方战机并进行攻击，武器冷却降低(\d+)%，持续(\d+)秒。$', t)
    if m:
        P, c, d = map(int, m.group(1, 2, 3))
        F.append({'who': 'self', 'period': P, 'dur': d, 'eff': [{'s': 'prio', 'cls': ['전투기', '호위정']}, {'s': 'cd', 'v': c}]})
        return F, E, f'{P}초마다 {d}초 동안 적 함재기를 우선 공격하고 쿨타임 {c}% 감소', '반영'
    m = re.match(r'^每(\d+)秒启动干扰系统，闪避率提升(\d+)%，持续(\d+)秒。$', t)
    if m:
        P, v, d = map(int, m.group(1, 2, 3))
        F.append({'who': 'self', 'period': P, 'dur': d, 'eff': [{'s': 'evade', 'v': v}]})
        return F, E, f'{P}초마다 {d}초 동안 회피율 {v}% 증가', '반영'
    m = re.match(r'^战斗开始后，敌方对自身的攻击命中率额外下降(\d+)%，持续(\d+)秒。$', t)
    if m:
        v, d = map(int, m.group(1, 2))
        F.append({'who': 'self', 'start': 0, 'dur': d, 'eff': [{'s': 'evade', 'v': v}]})
        return F, E, f'전투 시작 후 {d}초 동안 적의 자신 대상 명중률 {v}% 감소', '반영'
    m = re.match(r'^战斗开始后(\d+)秒内，(?:自身)?闪避率提升(\d+)%$', t)
    if m:
        d, v = map(int, m.group(1, 2))
        F.append({'who': 'self', 'start': 0, 'dur': d, 'eff': [{'s': 'evade', 'v': v}]})
        return F, E, f'전투 시작 후 {d}초 동안 회피율 {v}% 증가', '반영'
    m = re.match(r'^受到攻击时，闪避率提升(\d+)%，持续(\d+)秒，冷却(\d+)秒。$', t)
    if m:
        v, d, c = map(int, m.group(1, 2, 3))
        F.append({'who': 'self', 'start': 0, 'period': d + c, 'dur': d, 'eff': [{'s': 'evade', 'v': v}]})
        return F, E, f'피격 시 {d}초 동안 회피율 {v}% 증가(쿨타임 {c}초, 시작부터 반복으로 근사)', '근사'
    m = re.match(r'^自身结构值低于(\d+)%时[,，](?:闪避率增加(\d+)%|系统内武器冷却时间缩短(\d+)%。)$', t)
    if m:
        h = int(m.group(1))
        eff = [{'s': 'evade', 'v': int(m.group(2))}] if m.group(2) else [{'s': 'cd', 'v': int(m.group(3))}]
        F.append({'who': 'self', 'hp': h, 'eff': eff})
        return F, E, f'내구도 {h}% 미만이면 ' + (f'회피율 {m.group(2)}% 증가' if m.group(2) else f'무기 쿨타임 {m.group(3)}% 감소'), '반영'
    m = re.match(r'^自身结构值下降至(\d+)%以下时，系统内武器冷却时间缩短(\d+)%，持续(\d+)秒，一次战斗仅触发一次。$', t)
    if m:
        h, c, d = map(int, m.group(1, 2, 3))
        F.append({'who': 'self', 'hp': h, 'once': True, 'dur': d, 'eff': [{'s': 'cd', 'v': c}]})
        return F, E, f'내구도 {h}% 아래로 떨어지면 {d}초 동안 무기 쿨타임 {c}% 감소(전투당 1회)', '반영'
    # ── 함대 전술
    if t.startswith('作战时，对全舰队武器进行统一调度'):
        F.append({'who': 'self', 'eff': [{'s': 'fleetFocus', 'v': 1}]})
        return F, E, '함대 전체가 집중 공격 규칙으로 목표를 나눠 쳐요(기함 전술 "함대 집중 공격"과 같은 규칙)', '반영'
    m = re.match(r'^战斗开始时，指挥舰队中(\d+)个(对舰火力最高的舰载机|同排巡洋舰|安东尼奥斯公司舰船)主武器，对指挥舰的当前目标进行1轮额外的攻击，之后每隔(\d+)轮进行1轮额外打击。$', t)
    if m:
        n, who, k = int(m.group(1)), m.group(2), int(m.group(3))
        v = round(100 / (k + 1))
        f = {'who': 'ally', 'count': n, 'eff': [{'s': 'dmg', 'v': v, 'main': True}], 'est': True}
        if '舰载机' in who:
            f['air'] = True; tx = f'함대 함재기 {n}기'
        elif '巡洋舰' in who:
            f['cls'] = ['순양함']; f['sameRow'] = True; tx = f'같은 열 순양함 {n}척'
        else:
            f['co'] = '안토니오스 재단'; tx = f'안토니오스 재단 함선 {n}척'
        F.append(f)
        return F, E, f'{tx}의 주무기가 {k}회마다 1회 추가 공격 → 주무기 대미지 +{v}%로 근사(지휘함 목표 공유는 미반영)', '근사'
    # ── 배치
    m = re.match(r'^(?:舰船站位调整为|站位改为)(前排|中排|后排)(?:，战斗开始后本系统武器进入超载，冷却时间降低(\d+)%。)?$', t)
    if m:
        row = {'前排': '전열', '中排': '중열', '后排': '후열'}[m.group(1)]
        E.append({'t': 'row', 'v': [row]})
        if m.group(2):
            E.append({'t': 'cd', 'v': [int(m.group(2))]})
        return F, E, f'배치를 {row}로 바꿔요' + (f', 무기 쿨타임 {m.group(2)}% 감소' if m.group(2) else ''), '반영'
    # ── 상시 수치
    m = re.match(r'^本系统机库内载机(/无人机)?对导弹(/鱼雷)?闪避提高(\d+)%$', t)
    if m:
        v = int(m.group(3))
        E.append({'t': 'evM', 'v': lv(v, mx), 'hangar': True})
        if m.group(2):
            E.append({'t': 'evT', 'v': lv(v, mx), 'hangar': True})
        return F, E, f'격납고 함재기의 미사일{"·어뢰" if m.group(2) else ""} 회피 +{v}%(최대)', '반영'
    m = re.match(r'^本舰船机库内的无人机闪避率提高(\d+)%$', t)
    if m:
        return F, [{'t': 'evade', 'v': lv(int(m.group(1)), mx), 'hangar': True}], f'격납고 함재기 회피율 +{m.group(1)}%(최대)', '근사'
    m = re.match(r'^(舰队内(后排|中排)舰船)?被(慢速|投射)武器命中率下降(\d+)%$', t)
    if m:
        v = int(m.group(4))
        if m.group(1):
            row = {'后排': '후열', '中排': '중열'}[m.group(2)]
            F.append({'who': 'ally', 'row': row, 'eff': [{'s': 'evM', 'v': v}, {'s': 'evT', 'v': v}]})
            return F, E, f'함대 {row} 함선의 미사일·어뢰 피격률 {v}% 감소', '근사' if m.group(3) == '慢速' else '반영'
        return F, [{'t': 'evM', 'v': lv(v, mx)}, {'t': 'evT', 'v': lv(v, mx)}], f'미사일·어뢰 피격률 {v}% 감소(최대)', '근사'
    m = re.match(r'^系统武器输出时间降低(\d+)%$', t)
    if m:
        return F, [{'t': 'dur', 'v': lv(int(m.group(1)), mx)}], f'시스템 무기 공격 시간 {m.group(1)}% 감소(최대)', '반영'
    m = re.match(r'^(主系统(离子炮|脉冲炮)|系统武器)持续时间(?:延长|提升)(\d+)%，(?:单轮打击增加|攻击次数\+)(\d+)(?:次伤害)?$', t)
    if m:
        w = dict(WK).get(m.group(2)[:2]) if m.group(2) else None
        d, r = int(m.group(3)), int(m.group(4))
        kw = {'f': [w]} if w else {}
        E += [dict({'t': 'dur', 'v': lv(-d, mx)}, **kw), dict({'t': 'rep', 'v': lv(r, mx)}, **kw)]
        return F, E, f'{w + " " if w else "무기 "}공격 시간 {d}% 증가, 1회 공격당 타격 +{r}', '반영'
    m = re.match(r'^通过额外充电，提高轨道炮伤害(\d+)%，冷却时间提高(\d+)%$', t)
    if m:
        a, c = int(m.group(1)), int(m.group(2))
        return F, [{'t': 'dmg', 'v': [a], 'f': ['레일건']}, {'t': 'cd', 'v': [-c], 'f': ['레일건']}], f'레일건 대미지 {a}% 증가, 쿨타임 {c}% 증가', '반영'
    m = re.match(r'^系统内武器的攻击次数x2，但装填冷却时间延长(\d+)%。$', t)
    if m:
        c = int(m.group(1))
        return F, [{'t': 'dmg', 'v': [100]}, {'t': 'cd', 'v': [-c]}], f'공격 횟수 ×2(대미지 +100%로 반영), 쿨타임 {c}% 증가', '근사'
    m = re.match(r'^伤害降低(\d+)%，打击时间降低(\d+)%，冷却时间降低(\d+)%。$', t)
    if m:
        a, b, c = map(int, m.group(1, 2, 3))
        return F, [{'t': 'dmg', 'v': lv(-a, mx)}, {'t': 'dur', 'v': lv(b, mx)}, {'t': 'cd', 'v': lv(c, mx)}], f'대미지 {a}% 감소, 공격 시간 {b}% 감소, 쿨타임 {c}% 감소(최대)', '반영'
    m = re.match(r'^全舰(轨道炮|鱼雷|导弹)(.*)$', t)
    if m:
        w = dict(WK)[m.group(1)]; rest = m.group(2)
        mm = re.match(r'^命中目标时有(\d+)%概率暴击造成(\d+)%额外伤害$', rest)
        if mm:
            F.append({'who': 'self', 'eff': [{'s': 'crit', 'v': int(mm.group(1)), 'd': int(mm.group(2)), 'wk': [w]}]})
            return F, E, f'함선 전체 {w} 치명타 {mm.group(1)}%(피해 {mm.group(2)}%)', '반영'
        mm = re.match(r'^命中目标时额外造成(\d+)%的能量伤害$', rest)
        if mm:
            F.append({'who': 'self', 'eff': [{'s': 'dmg', 'v': int(mm.group(1)), 'wk': [w]}]})
            return F, E, f'함선 전체 {w} 대미지 +{mm.group(1)}%(에너지 추가 피해로 근사)', '근사'
        mm = re.match(r'^攻击目标数\+1，额外攻击目标伤害降低(\d+)%$', rest)
        if mm:
            v = 100 - int(mm.group(1))
            F.append({'who': 'self', 'eff': [{'s': 'dmg', 'v': v, 'wk': [w]}]})
            return F, E, f'함선 전체 {w} 목표 +1(추가 목표는 {v}% 대미지) → 대미지 +{v}%로 근사', '근사'
    m = re.match(r'^每隔1轮，系统内武器下1轮攻击有(\d+)%概率造成额外(\d+)%的暴击伤害$', t)
    if m:
        p, d = int(m.group(1)), int(m.group(2))
        F.append({'who': 'self', 'eff': [{'s': 'crit', 'v': p / 2, 'd': d}]})
        return F, E, f'2회에 1번 {p}% 확률로 {d}% 치명타 → 치명타율 {p / 2:g}%로 근사', '근사'

    # ── 엄호
    m = re.match(r'^掩护时间延长(\d+)秒$', t)
    if m:
        v = int(m.group(1)); return [{'who': 'self', 'eff': [{'s': 'coverDur', 'v': v}]}], E, f'엄호 시간 {v}초 연장', '반영'
    m = re.match(r'^本次战斗掩护目标数上限增加(\d+)$', t)
    if m:
        v = int(m.group(1)); return [{'who': 'self', 'eff': [{'s': 'coverMax', 'v': v}]}], E, f'엄호 대상 수 상한 +{v}', '반영'
    m = re.match(r'^为被掩护的目标，维修(\d+)%的结构值$', t)
    if m:
        v = int(m.group(1)); return [{'who': 'self', 'eff': [{'s': 'coverRep', 'v': v}]}], E, f'엄호할 때 대상 내구도 {v}% 수리', '반영'
    m = re.match(r'^被掩护的护航艇，在被掩护期间伤害提升(\d+)%$', t)
    if m:
        v = (RL or [int(m.group(1))])[-1]; return [{'who': 'self', 'eff': [{'s': 'coveredDmg', 'v': v}]}], E, f'엄호받는 호위정 대미지 +{v}%(최대 레벨 기준)', '반영'
    m = re.match(r'^每掩护一个目标，掩护期间本舰船(装甲防御效果|投射武器单发|投射武器伤害)提升(\d+)(点|%)$', t)
    if m:
        v = (RL or [int(m.group(2))])[-1]; k = {'装甲防御效果': 'coverArm', '投射武器单发': 'coverFlat', '投射武器伤害': 'coverDmg'}[m.group(1)]
        lab = {'coverArm': '장갑', 'coverFlat': '발사형 무기 1발 대미지', 'coverDmg': '발사형 무기 대미지'}[k]
        return [{'who': 'self', 'eff': [{'s': k, 'v': v}]}], E, f'엄호 중인 대상 1개당 {lab} +{v}{"%" if k == "coverDmg" else ""}(최대 레벨 기준)', '반영'
    m = re.match(r'^舰队护航艇结构值低于(\d+)%时，为其提供(\d+)秒掩护效果，使锁定该护航艇的火力转移向自身；单场战斗最多提供(\d+)次掩护$', t)
    if m:
        h, d, c = map(int, m.group(1, 2, 3))
        return [{'who': 'self', 'eff': [{'s': 'cover', 'hp': h, 'dur': d, 'max': c, 'cls': ['호위정']}]}], E, f'아군 호위정 내구도가 {h}% 미만이면 {d}초 엄호(전투당 {c}회)', '반영'
    if t.startswith('战斗开始后，本舰船掩护所有前排舰船，最多持续30秒'):
        return [{'who': 'self', 'eff': [{'s': 'cover', 'row': '전열', 'dur': 30, 'max': 99}]}], E, '전투 시작 후 30초 동안 전열 함선 전체를 엄호(배치가 바뀌면 해제)', '반영'
    # ── 받는 시스템 피해
    m = re.match(r'^受到系统伤害降低(\d+)$', t)
    if m:
        v = int(m.group(1)); return F, [{'t': 'sysTaken', 'v': lv(v, mx)}], f'받는 시스템 피해 {v}% 감소(최대, 단위는 %로 가정)', '근사'
    # ── 무인기 자기 수리
    m = re.match(r'^自身结构比例降至(\d+)%时，(?:令所携带无人机对自身进行维修，)?(?:自身)?维修效果提高(\d+)%，持续(\d+秒|一轮|2轮)，一场战斗只触发一次。$', t)
    if m:
        h, v = int(m.group(1)), int(m.group(2)); d = m.group(3)
        dur = int(d[:-1]) if d.endswith('秒') else (20 if d == '一轮' else 40)
        return [{'who': 'self', 'hp': h, 'once': True, 'dur': dur, 'eff': [{'s': 'selfRep', 'v': v}]}], E, f'내구도 {h}% 이하가 되면 {dur}초 동안 탑재 수리 무인기가 자신을 수리하고 수리 효과 +{v}%(전투당 1회)', '반영' if d.endswith('秒') else '근사'
    if t == '优先对自身进行维修':
        return [{'who': 'self', 'eff': [{'s': 'selfRep', 'v': 0}]}], E, '수리 무인기가 자신을 먼저 수리', '반영'
    # ── 목표 체력 조건
    m = re.match(r'^目标结构比例低于(\d+)%时，单轮打击增加(\d+)次打击，打击间隔下降(\d+)%。$', t)
    if m:
        h, n_, _ = map(int, m.group(1, 2, 3))
        return [{'who': 'self', 'eff': [{'s': 'execRep', 'v': n_, 'hp': h}]}], E, f'목표 내구도 {h}% 미만이면 1회 공격당 타격 +{n_}', '반영'
    m = re.match(r'^目标结构值低于(\d+)%时，系统武器对其暴击率提高(\d+)%。$', t)
    if m:
        h, v = int(m.group(1)), int(m.group(2))
        return [{'who': 'self', 'eff': [{'s': 'execCrit', 'v': v, 'hp': h, 'd': 100}]}], E, f'목표 내구도 {h}% 미만이면 치명타율 +{v}%(치명타 피해는 100%로 가정)', '근사'
    m = re.match(r'^目标结构值每降低(\d+)%时，系统武器对其暴击率提高(\d+)%。$', t)
    if m:
        st, v = int(m.group(1)), int(m.group(2))
        return [{'who': 'self', 'eff': [{'s': 'stepCrit', 'v': v, 'per': st, 'd': 100}]}], E, f'목표 내구도가 {st}% 줄 때마다 치명타율 +{v}%(치명타 피해는 100%로 가정)', '근사'
    # ── 함재기 대상 치명타 피해
    m = re.match(r'^系统内武器的攻击舰载机目标时将额外提升(\d+)%暴击伤害$', t)
    if m:
        v = int(m.group(1)); return F, [{'t': 'critDmgAir', 'v': lv(v, mx)}], f'함재기를 칠 때 치명타 피해 +{v}%(최대)', '반영'
    # ── 철수·록온 해제
    m = re.match(r'^自身结构比例降至(\d+)%时，舰船(?:可提前)?撤退至中排位置(并摆脱敌对武器的锁定)?，一场战斗只触发一次。(撤退至中排后，如果自身结构比例降至(\d+)%，依然可以触发紧急躲避，继续撤退至后排。)?$', t)
    if m:
        h = int(m.group(1))
        F = [{'who': 'self', 'hp': h, 'once': True, 'eff': [{'s': 'retreat', 'row': '중열', 'free': True}]}]
        tx = f'내구도 {h}% 이하가 되면 중열로 물러나고 적 록온에서 벗어나요(전투당 1회)'
        if m.group(3):
            h2 = int(m.group(4)); F.append({'who': 'self', 'hp': h2, 'once': True, 'eff': [{'s': 'retreat', 'row': '후열', 'free': True}]}); tx += f', {h2}% 이하면 후열로'
        return F, E, tx, '반영'
    m = re.match(r'^自身结构值首次下降至(\d+)%和(\d+)%时,立即进行一次机动，摆脱敌对武器的锁定，并提升自身(\d+)%的闪避。$', t)
    if m:
        a, b, v = map(int, m.group(1, 2, 3))
        F = [{'who': 'self', 'hp': h, 'once': True, 'eff': [{'s': 'shake', 'p': 100}, {'s': 'evade', 'v': v}]} for h in (a, b)]
        return F, E, f'내구도가 처음 {a}%·{b}%가 될 때 적 록온에서 벗어나고 회피 +{v}%', '반영'
    m = re.match(r'^自身结构值首次下降至(\d+)%/(\d+)%/(\d+)%时,立即进行一次范围干扰，有(\d+)%/(\d+)%/(\d+)%的概率摆脱敌对武器的锁定。$', t)
    if m:
        hs, ps = list(map(int, m.group(1, 2, 3))), list(map(int, m.group(4, 5, 6)))
        F = [{'who': 'self', 'hp': h, 'once': True, 'eff': [{'s': 'shake', 'p': p_}]} for h, p_ in zip(hs, ps)]
        return F, E, f'내구도가 처음 {hs[0]}%/{hs[1]}%/{hs[2]}%가 될 때 {ps[0]}%/{ps[1]}%/{ps[2]}% 확률로 적 록온에서 벗어나요', '반영'
    return None


stats = {'ok': 0}
LEFT = []
for sid, t in T['ships'].items():
    raw = R.get(sid, {}).get('ingr', {})
    for n in t['nodes']:
        for k in ('dk', 'tac'):
            n.pop(k, None)
        if isinstance(n.get('fx'), dict) and n['fx'].get('tac'):
            n.pop('fx')
        if isinstance(n.get('fx'), list):
            keep = [f for f in n['fx'] if not f.get('tac')]
            n['fx'] = keep[0] if len(keep) == 1 else keep
            if not keep:
                n.pop('fx')
        n['e'] = [e for e in n['e'] if not e.get('tac')]
        if n['e'] or n.get('fx'):
            continue
        g = raw.get(n['k'])
        if not g or not g.get('seD'):
            continue
        r = handle(fill(g).strip(), n['max'], res_levels(g)) or handle_more(fill(g).strip())
        if not r:
            LEFT.append(fill(g).strip())
            continue
        F, E, dk, how = r
        for f in F:
            f['tac'] = True; f.setdefault('n', n['nm']); f.setdefault('src', '특수 전술')
        for e in E:
            e['tac'] = True
        if F:
            n['fx'] = F[0] if len(F) == 1 else F
        n['e'] += E
        n['dk'] = dk
        n['tac'] = how
        stats['ok'] += 1
json.dump(T, open(tech_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(stats)
if os.environ.get('TAC_LEFT'):
    from collections import Counter
    open(os.environ['TAC_LEFT'], 'w').write('\n'.join(f'{c}\t{x}' for x, c in Counter(LEFT).most_common()))

# 함선 고유 '엄호 호위정' 능력 → fx
COV = re.compile(r'舰队护航艇结构值低于(\d+)%时，为其提供(\d+)秒掩护效果.*?单场战斗最多为(\d+)个护航艇提供掩护')
if len(extra) == 2:
    gp, sp = extra
    G = json.load(open(gp, encoding='utf-8')); S = json.load(open(sp, encoding='utf-8'))
    add = {}
    for sid, s in R.items():
        for sy in s['systems']:
            for i in sy.get('innates', []):
                d = i.get('d') or i.get('tx') or ''
                m = COV.search(d)
                if not m:
                    continue
                e = {'s': 'cover', 'hp': int(m.group(1)), 'dur': int(m.group(2)), 'max': int(m.group(3)), 'cls': ['호위정']}
                eff = [e]
                mm = re.search(r'维修掩护的护航艇(\d+)%', d)
                if mm: eff.append({'s': 'coverRep', 'v': int(mm.group(1))})
                mm = re.search(r'自身装甲抵抗效果提升(\d+)', d)
                if mm: eff.append({'s': 'coverArm', 'v': int(mm.group(1))})
                mm = re.search(r'投射武器伤害提升(\d+)', d)
                if mm: eff.append({'s': 'coverDmg', 'v': int(mm.group(1))})
                txt = f"아군 호위정 내구도가 {e['hp']}% 미만이면 {e['dur']}초 엄호(최대 {e['max']}척, 1척당 1회)"
                add.setdefault(sid, []).append({'who': 'self', 'eff': eff, 'gsys': str(sy['id']), 'n': '엄호 호위정', 'src': '고유 능력', 'txt': txt, 'tac': True})
    def put(fx, sid):
        fx = [f for f in (fx or []) if not f.get('tac')]
        return fx + add.get(sid, [])
    for g in G['ships']:
        g['fx'] = put(g.get('fx'), g['id'])
    for sh in S['ships']:
        for o in [sh] + sh.get('variants', []):
            df = o.get('def') or {}
            if df.get('gid') in add or any(f.get('tac') for f in df.get('fx') or []):
                df['fx'] = put(df.get('fx'), df.get('gid'))
    json.dump(G, open(gp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(S, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('cover innates', {k: len(v) for k, v in add.items()})
