"""build_tactics.py가 못 다룬 나머지 특수 전술.
handle_more(문구) → (fx 목록, e 목록, 한국어 설명, '반영'|'근사'|'해당 없음') 또는 None"""
import re

SUPER = ['전투순양함', '항공모함', '전투함', '지원함']
SYS = {'主武器': '주무기', '动力': '동력', '指挥': '지휘', '武器': '무기'}
NA_KEYS = ['移动速度', '巡航速度', '攻城', '仓储', '开采', '支援舰', '作业', '战略打击', '预制模组', '吉米', '指挥值', '撤退',
           '建筑', '城防', '资源点', '巡游', '任务', '策略值', '视野', '多支舰队', '登陆', '增援', '引导目标数', '精准打击距离',
           '打击协助', '初始航行速度', '盘古舰船类型', '分基地']


def pc(x):
    """게임 퍼센트 표기 보정(810 → 8.1)"""
    x = float(x)
    return x / 100 if x >= 100 else x


def S(**k):
    return k


def handle_more(t):
    F, E = [], []
    me = lambda *eff, **k: [dict({'who': 'self', 'eff': list(eff)}, **k)]
    if t.startswith('开放本系统调校能力'):
        return F, E, '이 시스템의 조정(튜닝) 기능 해금 — 전투 수치는 바뀌지 않아요', '해당 없음'
    if '?' in t or '{' in t:
        return F, E, '원문 수치가 비어 있어 시뮬레이터에 넣지 못했어요', '해당 없음'
    if any(k in t for k in NA_KEYS):
        return F, E, '전투 밖 효과(이동·채집·생산·전략·여러 함대 교전 등)라 1회 전투 시뮬레이터에는 해당 없음', '해当 없음'.replace('当', '당')
    if '溶解' in t or '熔解' in t or '子母弹' in t or '干扰弹' in t or '特种维修' in t:
        return F, E, '용해·자탄·방해탄·특수 정비처럼 시뮬레이터에 아직 없는 탄종/상태에 붙는 효과라 해당 없음', '해당 없음'
    if '较低概率' in t or '在合适时机进行一次额外的反击' in t:
        return F, E, '발동 확률·조건 수치가 공개 자료에 없어 시뮬레이터에 넣지 못했어요', '해당 없음'
    if '提前锁定' in t:
        return F, E, '방공 무기의 선제 록온은 시뮬레이터에 없는 요소라 해당 없음', '해당 없음'
    if re.match(r'^系统内(对舰载机的维修|舰载机触发紧急维修)', t) or '一次性维修装甲增加' in t:
        return F, E, '함재기 정비·수리 장갑 개수의 기본값 자료가 없어 시뮬레이터에는 해당 없음', '해당 없음'
    if re.search(r'(提升|增加|加|\+|延长|缩短)0(%|秒|。|$)', t):
        return F, E, '원문 수치가 0이라 효과 없음', '해당 없음'

    # ── 조건부(체력·시간) 효과 — 예전엔 상시 효과로 잘못 들어가던 것
    SHIPS = ['호위함', '구축함', '순양함', '전투순양함', '항공모함', '전투함', '지원함']
    m = re.match(r'^自身结构值低于(\d+)%时，降低(\d+)%命中，并提升自身(\d+)%闪避，持续(\d+)秒。单场战斗只生效一次。$', t)
    if m:
        h, a, b, d = map(int, m.group(1, 2, 3, 4))
        return [{'who': 'self', 'hp': h, 'once': True, 'dur': d, 'eff': [S(s='hit', v=-a), S(s='evade', v=b)]}], E, f'내구도 {h}% 미만이 되면 {d}초 동안 자신의 명중 -{a}%, 회피 +{b}%(전투당 1회)', '반영'
    m = re.match(r'^战斗开始后，前(\d+)轮攻击的锁定时间延长(\d+)%，主武器命中率提升(\d+)%。$', t)
    if m:
        n, _, v = map(int, m.group(1, 2, 3)); return me(S(s='firstN', n=n, main=True, hit=v)), E, f'주무기 첫 {n}라운드 명중 +{v}%(록온 시간 증가는 생략)', '근사'
    m = re.match(r'^战斗开始后，系统内武器前(\d+)轮攻击的持续时间缩短(\d+)%，冷却时间延长(\d+)%。$', t)
    if m:
        n, a, c = map(int, m.group(1, 2, 3)); return me(S(s='firstN', n=n, dur=a, cd=-c)), E, f'첫 {n}라운드 공격 시간 -{a}%, 쿨타임 +{c}%', '반영'
    m = re.match(r'^战斗开始后(\d+)秒内，系统内鱼雷发射器换装快速鱼雷，打击被拦截概率降低(\d+)%，命中系统时，对系统伤害提升(\d+)%$', t)
    if m:
        d, a, b = map(int, m.group(1, 2, 3)); return me(S(s='antiIcpt', v=a, wk=['어뢰']), S(s='sysDmg', v=b, wk=['어뢰']), dur=d), E, f'전투 시작 {d}초 동안 어뢰 피요격 -{a}%, 시스템 피해 +{b}%', '반영'
    m = re.match(r'^战斗开始后(\d+)秒内，模块工作期间，为目标的防空武器额外提升(\d+)%命中率$', t)
    if m:
        d, v = int(m.group(1)), int(m.group(2)); return [{'who': 'ally', 'dur': d, 'eff': [S(s='hit', v=v, vsAir=True)]}], E, f'전투 시작 {d}초 동안 아군 방공 명중 +{v}%(지원 대상 수 제한은 생략)', '근사'
    m = re.match(r'^战斗开始后(\d+)秒内，优先攻击主力舰，且对系统造成的伤害提升(\d+)%。$', t)
    if m:
        d, v = int(m.group(1)), int(m.group(2)); return me(S(s='prio', cls=SHIPS), S(s='sysDmg', v=v), dur=d), E, f'전투 시작 {d}초 동안 함선 우선, 시스템 피해 +{v}%', '반영'
    m = re.match(r'^战斗开始后(\d+)秒内，令所有武器锁定临近排范围内的护航艇进行攻击，并提升对护航艇命中率(\d+)%。$', t)
    if m:
        d, v = int(m.group(1)), int(m.group(2)); return me(S(s='prio', cls=['호위정']), S(s='hit', v=v, vs=['호위정']), dur=d), E, f'전투 시작 {d}초 동안 호위정 우선, 호위정 명중 +{v}%(인접 열 제한은 생략)', '근사'
    m = re.match(r'^护卫舰结构值低于(\d+)%时，无人机伤害提升(\d+)%；护卫舰结构值低于(\d+)%时，无人机伤害提升为(\d+)%；护卫舰结构值低于(\d+)%后，无人机伤害提升为(\d+)%，同时冷却时间减少(\d+)%$', t)
    if m:
        h1, v1, h2, v2, h3, v3, c = map(int, m.group(*range(1, 8))); wk = ['무인기']
        F = [{'who': 'self', 'hp': h1, 'once': True, 'eff': [S(s='dmg', v=v1, wk=wk)]}, {'who': 'self', 'hp': h2, 'once': True, 'eff': [S(s='dmg', v=v2 - v1, wk=wk)]},
             {'who': 'self', 'hp': h3, 'once': True, 'eff': [S(s='dmg', v=v3 - v2, wk=wk), S(s='cd', v=c, wk=wk)]}]
        return F, E, f'내구도 {h1}%/{h2}%/{h3}% 미만에서 무인기 대미지 +{v1}/{v2}/{v3}%, 마지막 구간 쿨타임 -{c}%', '반영'
    m = re.match(r'^护卫舰结构值低于(\d+)%时，命中系统时，对系统伤害提升(\d+)%；护卫舰结构值低于(\d+)%时，命中系统时，对系统伤害提升(\d+)%', t)
    if m:
        h1, v1, h2, v2 = map(int, m.group(1, 2, 3, 4))
        return [{'who': 'self', 'hp': h1, 'once': True, 'eff': [S(s='sysDmg', v=v1)]}, {'who': 'self', 'hp': h2, 'once': True, 'eff': [S(s='sysDmg', v=v2 - v1)]}], E, f'내구도 {h1}%/{h2}% 미만에서 시스템 피해 +{v1}/{v2}%(격침 시 자폭은 생략)', '근사'
    m = re.match(r'^自身结构值低于(\d+)%时，(能量|物理)伤害抵抗提高(\d+)%?；结构值低于(\d+)%时，\2伤害抵抗提高(\d+)%?；结构值低于(\d+)%后，\2伤害抵抗提高(\d+)%?。$', t)
    if m:
        st = 'shield' if m.group(2) == '能量' else 'armor'
        h1, v1, h2, v2, h3, v3 = map(int, (m.group(1), m.group(3), m.group(4), m.group(5), m.group(6), m.group(7)))
        F = [{'who': 'self', 'hp': h1, 'once': True, 'eff': [S(s=st, v=v1)]}, {'who': 'self', 'hp': h2, 'once': True, 'eff': [S(s=st, v=v2 - v1)]}, {'who': 'self', 'hp': h3, 'once': True, 'eff': [S(s=st, v=v3 - v2)]}]
        lab = '실드' if st == 'shield' else '장갑'
        return F, E, f'내구도 {h1}%/{h2}%/{h3}% 미만에서 {lab} +{v1}/{v2}/{v3}', '반영'
    m = re.match(r'^系统内导弹每运行(\d+)轮，发动(\d+)轮精确打击，提升(\d+)%命中率，并优先选择1个结构值低于35%的中后排目标进行打击。$', t)
    if m:
        n, k, v = map(int, m.group(1, 2, 3)); return me(S(s='nth', n=n, wk=['미사일'], hit=v, extra=1)), E, f'미사일 {n}라운드마다 명중 +{v}%, 추가 목표 1개 타격(정밀 타격 {k}라운드를 근사)', '근사'
    m = re.match(r'^战斗开始后，系统内主武器每运行(\d+)轮，下一轮系统内武器命中率提升(\d+)%。$', t)
    if m:
        n, v = int(m.group(1)), int(m.group(2)); return me(S(s='nth', n=n, main=True, hit=v)), E, f'주무기 {n}라운드마다 다음 라운드 명중 +{v}%', '반영'
    m = re.match(r'^系统内武器攻击结构值低于(\d+)%的舰载机目标时，将有(\d+)%概率额外造成(\d+)%的暴击伤害$', t)
    if m:
        h, p_, d = map(int, m.group(1, 2, 3)); return me(S(s='execCrit', v=p_, hp=h, d=d, air=True)), E, f'내구도 {h}% 미만 함재기에 치명타율 +{p_}%(피해 {d}%)', '반영'
    m = re.match(r'^目标结构值低于(\d+)%时，系统武器命中时造成的暴击伤害提高(\d+)%。$', t)
    if m:
        h, v = int(m.group(1)), int(m.group(2)); return me(S(s='execCritDmg', v=v, hp=h)), E, f'목표 내구도 {h}% 미만이면 치명타 피해 +{v}%', '반영'
    m = re.match(r'^目标结构值高于(\d+)%时，系统内武器命中率提高(\d+)%。$', t)
    if m:
        h, v = int(m.group(1)), int(m.group(2)); return me(S(s='execHit', v=v, hp=h, above=True)), E, f'목표 내구도 {h}% 초과면 명중 +{v}%', '반영'
    m = re.match(r'^战斗开始后(\d+)秒，本机库内舰载机引导主系统武器攻击目标。在攻击时武器防空范围扩大为整个舰队，同时提升(\d+)%防空武器锁定效率，有(\d+)%几率造成额外(\d+)%伤害。$', t)
    if m:
        d, le, p_, v = map(int, m.group(1, 2, 3, 4)); x = round(p_ * v / 100)
        return me(S(s='lockEff', v=le), S(s='dmg', v=x, vsAir=True), start=d, dur=99999), E, f'전투 시작 {d}초 후 방공 록온 효율 +{le}%, 함재기 대상 대미지 +{x}%(확률 평균, 방공 범위 확대는 생략)', '근사'

    m = re.match(r'^每(\d+)秒时，(系统内|系统内所有|舰船所有|系统内主)武器锁定战舰临近排范围内对方战机(?:并)?进行攻击，并提高对战机命中率(\d+)%，持续(\d+)秒。$', t)
    if m:
        P, v, d = int(m.group(1)), int(m.group(3)), int(m.group(4)); main = m.group(2) == '系统内主'
        e1 = S(s='prio', cls=['전투기', '호위정']); e2 = S(s='hit', v=v, vsAir=True)
        if main: e1['main'] = True; e2['main'] = True
        return me(e1, e2, period=P, dur=d, start=0), E, f'{P}초마다 {d}초 동안 {"주무기가 " if main else ""}함재기 우선, 함재기 명중 +{v}%(인접 열 제한은 생략)', '근사'
    m = re.match(r'^系统内主武器每运行一轮后，其下一轮攻击对系统造成的伤害提升(\d+)%。$', t)
    if m:
        v = int(m.group(1)); return me(S(s='nth', n=1, main=True, sysDmg=v)), E, f'주무기 격라운드마다 시스템 피해 +{v}%', '반영'
    m = re.match(r'^每(\d+)秒时，关闭其他所有武器，每轮攻击增加(\d+)次伤害，延长.*?连续射击时间(\d+)%，命中率提升(\d+)%，持续(\d+)秒，冷却(\d+)秒。$', t)
    if m:
        P, r, l, h, d, _ = map(int, m.group(1, 2, 3, 4, 5, 6))
        return me(S(s='mute'), S(s='rep', v=r, main=True), S(s='dur', v=-l, main=True), S(s='hit', v=h, main=True), period=P, dur=d, start=0), E, f'{P}초마다 {d}초 동안 다른 무기 정지, 주무기 타격 +{r}·공격 시간 +{l}%·명중 +{h}%', '반영'
    m = re.match(r'^每(\d+)秒时，主炮每轮攻击增加(\d+)次伤害，命中率提升(\d+)%，期间能量抵抗减少(\d+)%，持续(\d+)秒，冷却(\d+)秒。$', t)
    if m:
        P, r, h, sh, d, _ = map(int, m.group(1, 2, 3, 4, 5, 6))
        return me(S(s='rep', v=r, main=True), S(s='hit', v=h, main=True), S(s='shield', v=-sh), period=P, dur=d, start=0), E, f'{P}초마다 {d}초 동안 주무기 타격 +{r}·명중 +{h}%, 실드 -{sh}%', '반영'
    m = re.match(r'^每(\d+)秒，提升维修效率，系统内维修无人机下一轮维修持续时间缩短(\d+)%$', t)
    if m:
        P, v = int(m.group(1)), int(m.group(2)); return me(S(s='dur', v=v, wk=['수리 무인기']), period=P, start=P, dur=P / 2), E, f'{P}초마다 수리 무인기 다음 라운드 지속시간 -{v}%(적용 구간 {P//2}초로 가정)', '근사'
    m = re.match(r'^每(\d+)秒令系统内武器优先对护卫舰和驱逐舰进行打击，同时开启机动姿态，提高对其命中率(\d+)%，舰船闪避率提高(\d+)%，持续(\d+)秒。$', t)
    if m:
        P, h, e_, d = map(int, m.group(1, 2, 3, 4)); c = ['호위함', '구축함']
        return me(S(s='prio', cls=c), S(s='hit', v=h, vs=c), S(s='evade', v=e_), period=P, dur=d, start=0), E, f'{P}초마다 {d}초 동안 호위함·구축함 우선, 그 대상 명중 +{h}%, 회피 +{e_}%', '반영'
    m = re.match(r'^当舰队舰载机力量居于劣势时，舰队内具备防空能力的武器优先攻击舰载机目标，且命中率提升(\d+)%$', t)
    if m:
        v = int(m.group(1)); return [{'who': 'ally', 'eff': [S(s='hit', v=v, vsAir=True)]}], E, f'아군 방공 무기의 함재기 명중 +{v}%(함재기 열세 조건과 우선 공격은 생략)', '근사'
    m = re.match(r'^全舰离子和脉冲炮连续命中同一目标时下一次攻击伤害提高(\d+)%，最多提高(\d+)%$', t)
    if m:
        v, c = int(m.group(1)), int(m.group(2)); return me(S(s='streak', n=1, v=v, cap=c, wk=['이온 캐논', '펄스 캐논'])), E, f'이온·펄스 캐논이 같은 목표를 연속으로 칠 때 대미지 +{v}%씩(최대 {c}%)', '반영'
    m = re.match(r'^本系统机库内舰载机每工作1轮，下一轮攻击引导主系统武器攻击目标，并为主武器提升(\d+)%命中率$', t)
    if m:
        v = int(m.group(1)); return me(S(s='hit', v=v // 2, main=True)), E, f'주무기 명중 +{v//2}%(격라운드 +{v}%를 평균으로 환산)', '근사'
    m = re.match(r'^机库内无人机每工作1轮，下一轮进行范围校射支援，命中率提升效果额外影响(\d+)个目标', t)
    if m:
        v = int(m.group(1)); return me(S(s='fxCount', who='ally', v=v)), E, f'명중 지원 대상 +{v}(격라운드 조건은 생략)', '근사'

    m = re.match(r'^舰船站位调整为中排，战斗开始后逐渐进入弱点攻击状态，对敌方的攻击可能造成暴击，暴击后造成额外(\d+)%伤害，每经过(\d+)秒，系统内武器命中时造成暴击的概率增加(\d+)%，共生效(\d+)次。系统内武器伤害提升(\d+)%。$', t)
    if m:
        d, P, v, n, dm = map(int, m.group(1, 2, 3, 4, 5))
        F = [{'who': 'self', 'start': P * (i + 1), 'dur': 99999, 'eff': [S(s='crit', v=v, d=d)]} for i in range(n)]
        return F, [{'t': 'row', 'v': ['중열']}, {'t': 'dmg', 'v': [dm]}], f'중열로 이동, {P}초마다 치명타율 +{v}%(피해 {d}%, 최대 {n}회), 대미지 +{dm}%', '반영'

    m = re.match(r'^主武器优先锁定超主力舰，武器打击时间降低(\d+)%，武器冷却时间降低(\d+)%。$', t)
    if m:
        a, c = int(m.group(1)), int(m.group(2)); return me(S(s='prio', cls=SUPER, main=True), S(s='dur', v=a, main=True), S(s='cd', v=c, main=True)), E, f'주무기가 초주력함 우선, 공격 시간 -{a}%·쿨타임 -{c}%', '반영'
    # ── 받는 수리
    m = re.match(r'^每点抵挡伤害提供的受维修效果提高(\d+)%$', t)
    if m:
        v = int(m.group(1)); return me(S(s='repTaken', v=v)), E, f'받는 수리 효과 +{v}%(막아 낸 피해량 조건은 생략)', '근사'
    # ── 지원·방해 효과 강화
    m = re.match(r'^(干扰|防护|护盾)效果持续时间提升(\d+)%$', t)
    if m:
        w = 'enemy' if m.group(1) == '干扰' else 'ally'; v = int(m.group(2))
        return me(S(s='fxDur', who=w, v=v)), E, f'{"방해" if w == "enemy" else "아군 지원"} 효과 지속시간 +{v}%', '반영'
    m = re.match(r'^对目标进行干扰时，(?:降低)?目标(命中率|闪避率)(?:额外下降)?(\d+)%$', t)
    if m:
        s = 'hit' if m.group(1) == '命中率' else 'evade'; v = pc(m.group(2))
        return me(S(s='fxBoost', who='enemy', st=s, v=-v)), E, f'방해할 때 목표 {"명중률" if s == "hit" else "회피율"} 추가 -{v:g}%', '반영'
    m = re.match(r'^(?:持续作战|集中突破)施加(?:的)?命中率降低效果时，额外降低目标(\d+)%的命中率$', t)
    if m:
        v = pc(m.group(1)); return me(S(s='fxBoost', who='enemy', st='hit', v=-v)), E, f'명중률 감소 효과를 걸 때 추가 -{v:g}%', '반영'
    m = re.match(r'^对目标进行支援时，目标(暴击伤害额外提升|对离子炮、脉冲炮、等离子武器的闪避率提高)(\d+)%$', t)
    if m:
        v = pc(m.group(2)); s = 'critDmg' if '暴击' in m.group(1) else 'evD'
        return me(S(s='fxGive', who='ally', st=s, v=v)), E, ('지원할 때 대상 치명타 피해 +' if s == 'critDmg' else '지원할 때 대상 직사 무기 회피 +') + f'{v:g}%', '근사'
    m = re.match(r'^对目标进行支援时，目标(命中率|防空武器锁定效率)额外提升(\d+)%$', t)
    if m:
        st = 'hit' if m.group(1) == '命中率' else 'lockEff'; v = pc(m.group(2))
        return me(S(s='fxGive', who='ally', st=st, v=v)), E, ('지원할 때 대상 명중 +' if st == 'hit' else '지원할 때 대상 방공 록온 효율 +') + f'{v:g}%', '반영'
    if t == '干扰更多的目标':
        return me(S(s='fxCount', who='enemy', v=1)), E, '방해 대상 +1', '반영'
    m = re.match(r'^优先搜寻战场中火力最高且未被施加效果的舰载机目标。对目标进行干扰时，每个无人机额外干扰(\d+)个目标', t)
    if m:
        v = int(m.group(1)); return me(S(s='fxCount', who='enemy', v=v)), E, f'방해 대상 +{v}(추가 쿨타임 방해는 생략)', '근사'
    m = re.match(r'^优先搜寻战场中火力最高且未被施加效果的舰载机目标。机库内无人机进行超载运行。对目标进行干扰时，有(\d+)%的概率额外干扰1个目标，并使目标的命中率额外降低(\d+)%', t)
    if m:
        v = int(m.group(2)); return me(S(s='fxCount', who='enemy', v=1), S(s='fxBoost', who='enemy', st='hit', v=-v)), E, f'방해 대상 +1(확률 생략), 명중률 추가 -{v}%', '근사'
    m = re.match(r'^当己方舰队包含(巡洋舰|战列巡洋舰)时，优先对其进行支援，支援时间提高(\d+)%。$', t)
    if m:
        c = ['순양함'] if m.group(1) == '巡洋舰' else ['전투순양함']; v = int(m.group(2))
        return me(S(s='fxPrio', cls=c), S(s='fxDur', who='ally', v=v)), E, f'{c[0]}을 먼저 지원하고 지원 시간 +{v}%', '반영'
    m = re.match(r'^无人机的前(\d+)轮，对目标进行支援时，护盾效果额外增加(\d+)%$', t)
    if m:
        v = int(m.group(2)); return me(S(s='fxBoost', who='ally', st='shield', mul=v)), E, f'무인기 지원 실드 효과 +{v}%(앞 {m.group(1)}라운드 제한은 생략)', '근사'
    m = re.match(r'^战斗开始后(\d+)秒内，优先对前排目标进行支援并额外影响(\d+)个目标，额外提升目标对能量武器的闪避率(\d+)%，并对支援目标额外提供(\d+)%的护盾值$', t)
    if m:
        d, n, ev, sh = map(int, m.group(1, 2, 3, 4))
        return me(S(s='fxCount', who='ally', v=n), S(s='fxGive', who='ally', st='evD', v=ev), S(s='fxGive', who='ally', st='shield', v=sh), dur=d), E, f'전투 시작 {d}초 동안 지원 대상 +{n}, 대상 에너지 무기 회피 +{ev}%·실드 +{sh}%', '근사'
    if t == '优先选择未被干扰的目标':
        return me(S(s='fxFresh')), E, '아직 방해받지 않은 목표를 먼저 방해', '반영'
    m = re.match(r'^干扰失败时', t)
    if m:
        return F, E, '시뮬레이터는 방해가 항상 성공하는 것으로 계산해 추가 효과 없음', '해당 없음'
    # ── 시스템 공격
    m = re.match(r'^本船所有包含攻击系统的武器，优先打击(主武器|动力|指挥)系统，攻击效率为(中|高)$', t)
    if m:
        s = SYS[m.group(1)]; return me(S(s='sysPrio', type=s)), E, f'시스템 피해를 {s} 시스템에 먼저 줌(공격 효율 {"중" if m.group(2) == "中" else "고"})', '반영'
    m = re.match(r'^每(\d+)秒，优先打击超主力舰，并提升附带对目标单位的系统的伤害(\d+)%，持续(\d+)秒。$', t)
    if m:
        P, v, d = map(int, m.group(1, 2, 3))
        return me(S(s='prio', cls=SUPER), S(s='sysDmg', v=v), period=P, dur=d, start=0), E, f'{P}초마다 {d}초 동안 초주력함 우선, 시스템 피해 +{v}%', '반영'
    m = re.match(r'^每(\d+)秒，优先攻击超主力舰，攻击次数提高(\d+)，攻击持续时间延长(\d+)%，攻击冷却时间延长(\d+)%，持续(\d+)秒。$', t)
    if m:
        P, r, a, c, d = map(int, m.group(1, 2, 3, 4, 5))
        return me(S(s='prio', cls=SUPER), S(s='rep', v=r), S(s='dur', v=-a), S(s='cd', v=-c), period=P, dur=d, start=0), E, f'{P}초마다 {d}초 동안 초주력함 우선, 타격 +{r}, 공격 시간·쿨타임 +{a}%', '반영'
    m = re.match(r'^战斗开始后(\d+)秒内，(优先攻击超主力舰，且)?对系统造成伤害时，有(\d+)%概率对系统攻击序列中的另(一|2)个系统也同时造成伤害。$', t)
    if m:
        d, p = int(m.group(1)), int(m.group(3)); n = 1 if m.group(4) == '一' else 2
        eff = ([S(s='prio', cls=SUPER)] if m.group(2) else []) + [S(s='sysChain', p=p, n=n)]
        return me(*eff, dur=d), E, f'전투 시작 {d}초 동안 ' + ('초주력함 우선, ' if m.group(2) else '') + f'시스템 피해 시 {p}% 확률로 다른 시스템 {n}개에도 피해', '반영'
    m = re.match(r'^舰船主武器每运行(\d+)轮后，下一轮优先打击超主力舰，并提升对目标单位的系统伤害(\d+)%。$', t)
    if m:
        n, v = int(m.group(1)), int(m.group(2)); return me(S(s='nth', n=n, main=True, sysDmg=v)), E, f'주무기 {n}라운드마다 다음 라운드 시스템 피해 +{v}%(초주력 우선은 생략)', '근사'
    m = re.match(r'^系统内主武器每运行一轮后，其下一轮攻击对敌方系统造成伤害时，会额外对目标本体造成(\d+)%的伤害;对敌方结构造成伤害时，造成无视目标物理护甲(\d+)%的伤害。$', t)
    if m:
        a, b = int(m.group(1)), int(m.group(2)); return me(S(s='nth', n=1, main=True, spill=a, pen=b)), E, f'주무기 격라운드마다 시스템 피해의 {a}%를 본체에도, 장갑 {b}% 무시', '반영'
    m = re.match(r'^系统内主武器运行的前(\d+)轮，对敌方系统造成伤害时，会额外对目标本体造成(\d+)%的伤害。$', t)
    if m:
        n, v = int(m.group(1)), int(m.group(2)); return me(S(s='firstN', n=n, main=True, spill=v)), E, f'주무기 첫 {n}라운드 동안 시스템 피해의 {v}%를 본체에도', '반영'
    m = re.match(r'^战斗开始后，使得系统内主武器对对方舰船的前(\d+)轮打击具备物理护甲穿透效果。$', t)
    if m:
        n = int(m.group(1)); return me(S(s='firstN', n=n, main=True, pen=100)), E, f'주무기 첫 {n}라운드는 장갑 무시', '반영'
    m = re.match(r'^系统内主武器每运行(\d+)轮次后，其下一轮攻击(?:次数增加(\d+)|附加(\d+)%的伤害，并同时具备物理护甲穿透效果)。$', t)
    if m:
        n = int(m.group(1))
        if m.group(2):
            return me(S(s='nth', n=n, main=True, rep=int(m.group(2)))), E, f'주무기 {n}라운드마다 다음 라운드 타격 +{m.group(2)}', '반영'
        return me(S(s='nth', n=n, main=True, dmg=int(m.group(3)), pen=100)), E, f'주무기 {n}라운드마다 다음 라운드 대미지 +{m.group(3)}%·장갑 무시', '반영'
    m = re.match(r'^战斗开始后，系统内主武器每运行(\d+)轮，下一轮系统内武器额外对(\d+)个舰载机目标进行打击。$', t)
    if m:
        n, k = int(m.group(1)), int(m.group(2)); return me(S(s='nth', n=n, main=True, extra=k, air=True)), E, f'주무기 {n}라운드마다 함재기 {k}기 추가 타격', '반영'
    m = re.match(r'^系统内(离子炮|投弹器)每(\d+)轮，下一轮可额外对(\d+)个目标造成伤害$', t)
    if m:
        n, k = int(m.group(2)), int(m.group(3)); wk = ['이온 캐논'] if m.group(1) == '离子炮' else ['폭탄']
        return me(S(s='nth', n=n, wk=wk, extra=k)), E, f'{wk[0]} {n}라운드마다 목표 {k}개 추가 타격', '반영'
    m = re.match(r'^战斗开始后，系统主武器攻击次数提升(\d+)。主武器每工作1轮伤害降低(\d+)%，至多累计(\d+)%，直到战斗结束。$', t)
    if m:
        r, d, c = map(int, m.group(1, 2, 3)); return me(S(s='rep', v=r, main=True), S(s='perRound', main=True, v=-d, cap=-c)), E, f'주무기 타격 +{r}, 라운드마다 대미지 -{d}%(최대 -{c}%)', '반영'
    m = re.match(r'^本系统武器，有(\d+)%概率对目标系统造成伤害$', t)
    if m:
        v = int(m.group(1)); return me(S(s='sysEff', v=v)), E, f'시스템 피해 확률 +{v}%', '반영'
    m = re.match(r'^全舰火炮命中舰船目标时(\d+)%概率对其主系统造成伤害$', t)
    if m:
        v = int(m.group(1)); return me(S(s='sysEff', v=v, wk=['캐논']), S(s='sysPrio', type='주무기', wk=['캐논'])), E, f'캐논이 {v}% 확률로 주무기 시스템에 피해', '반영'
    m = re.match(r'^系统内(舰载机攻击舰船系统时，|无人机)有(\d+)%的?几率造成100%额外系统伤害$', t)
    if m:
        v = pc(m.group(2)); return [{'who': 'ally', 'ownAir': True, 'eff': [S(s='sysDmg', v=v)]}], E, f'탑재 함재기 시스템 피해 +{v:g}%(확률 평균)', '근사'
    m = re.match(r'^系统内武器对目标系统进行打击时，对该系统造成额外100%\+10%\*目标【溶解】层数的伤害$', t)
    if m:
        return me(S(s='sysDmg', v=100)), E, '시스템 피해 +100%(용해 중첩 보너스는 생략)', '근사'
    m = re.match(r'^舰船内武器每轮工作开始时，对动力系统伤害增加(\d+)%，最高保持(\d+)层强化效果直到战斗结束。自身武器击破目标系统时，使目标额外降低闪避率(\d+)%$', t)
    if m:
        v, n, e = map(int, m.group(1, 2, 3))
        return me(S(s='perRound', v=v, cap=v * n, st='sysDmg'), S(s='onBreak', st='evade', v=-e)), E, f'라운드마다 시스템 피해 +{v}%(최대 {v*n}%), 시스템 파괴 시 목표 회피 -{e}%', '근사'
    m = re.match(r'^自身武器击破武器系统时，对武器系统伤害增加(\d+)%，最高(\d+)%。自身武器击破目标系统时，使目标额外降低命中率(\d+)%$', t)
    if m:
        v, c, h = map(int, m.group(1, 2, 3))
        return me(S(s='onBreak', st='hit', v=-h, stack=v, cap=c)), E, f'시스템 파괴마다 시스템 피해 +{v}%(최대 {c}%), 목표 명중 -{h}%', '근사'
    m = re.match(r'^战斗前(\d+)秒，自身被防空武器锁定时间提升(\d+)%，且攻击有(\d+)%的概率附带对舰船目标指挥系统的额外(\d+)%的伤害。$', t)
    if m:
        d, _, p, v = map(int, m.group(1, 2, 3, 4))
        return me(S(s='sysPrio', type='지휘'), S(s='sysEff', v=100), S(s='sysDmg', v=v), dur=d), E, f'전투 시작 {d}초 동안 지휘 시스템에 추가 {v}% 피해', '근사'
    # ── 장갑·실드 무시, 특수탄
    m = re.match(r'^与机库携带舰载机攻击相同目标时，系统内武器攻击无视目标(\d+)%护盾值。$', t)
    if m:
        v = int(m.group(1)); return me(S(s='shPen', v=v)), E, f'실드 {v}% 무시(함재기와 같은 목표 조건은 생략)', '근사'
    m = re.match(r'^武器每次攻击时有(\d+)%概率触发1次特种弹药打击。特种弹药(?:打击)?造成伤害后额外降低目标(物理抵抗|结构值上限)(\d+)，每个目标至多降低15%', t)
    if m:
        p, v = int(m.group(1)), int(m.group(3)); k = 'res' if m.group(2) == '物理抵抗' else 'hpc'
        return me(S(s='spAmmo', p=p, k=k, v=v)), E, f'공격마다 {p}% 확률로 특수탄: 목표 ' + ('실탄 저항' if k == 'res' else '최대 내구도') + f' -{v}(최대 15%)', '반영'
    m = re.match(r'^目标舰船武器由本舰队舰船造成损坏时，(?:立刻对目标进行1次特种弹药打击|优先选择目标进行打击。打击目标任意系统处于自维修状态时，自动切换为特种弹药打击)，(?:特种弹药造成伤害后额外降低目标物理抵抗|每次打击额外造成结构值上限降低)(\d+)', t)
    if m:
        v = int(m.group(1)); k = 'res' if '物理抵抗' in t else 'hpc'
        return me(S(s='spAmmo', p=100, k=k, v=v, brk=True)), E, '적 무기 시스템이 파괴된 목표에 특수탄: ' + ('실탄 저항' if k == 'res' else '최대 내구도') + f' -{v}(최대 15%)', '근사'
    # ── 목표 선택
    m = re.match(r'^武器分散打击(\d+)个目标$', t)
    if m:
        n = int(m.group(1)); return me(S(s='spread', v=n)), E, f'공격을 목표 {n}개로 나눠 타격', '반영'
    m = re.match(r'^武器集中打击(\d+)个目标$', t)
    if m:
        return me(S(s='spread', v=1)), E, '공격을 목표 1개에 집중(기본과 같음)', '반영'
    m = re.match(r'^舰队不成为作战对象的主目标时，优先在可选目标中选择结构值(?:最低|较低)的(\d+)个目标进行攻击。?$', t)
    if m:
        n = max(1, int(m.group(1))); return me(S(s='lowHp', v=n)), E, '내구도가 가장 낮은 목표를 우선(주목표 조건은 생략)', '근사'
    m = re.match(r'^本舰船武器消灭目标后，下一轮攻击优先选择结构值最低的目标，缩短系统内武器选择时间和冷却时间(\d+)%$', t)
    if m:
        v = int(m.group(1)); return me(S(s='onKill', dur=10, eff=[S(s='lowHp', v=1), S(s='cd', v=v), S(s='lockT', v=v)])), E, f'목표 격침 후 다음 라운드(10초로 가정) 내구도 최저 목표 우선, 록온·쿨타임 -{v}%', '근사'
    m = re.match(r'^本舰船武器消灭目标后，系统内武器选择时间和冷却时间降低(\d+)%，持续(\d+)秒，冷却(\d+)秒。$', t)
    if m:
        v, d, c = map(int, m.group(1, 2, 3)); return me(S(s='onKill', dur=d, cd=c, eff=[S(s='cd', v=v), S(s='lockT', v=v)])), E, f'목표 격침 후 {d}초 동안 록온·쿨타임 -{v}%(재발동 {c}초)', '반영'
    m = re.match(r'^本舰船武器累计(\d+)造成后，系统内武器伤害额外提升(\d+)%。舰船武器成功击毁1艘舰船，系统内武器伤害额外提升(\d+)%。累计提升效果最多(\d+)%。$', t)
    if m:
        a, b, c, mx = map(int, m.group(1, 2, 3, 4)); return me(S(s='dmgAcc', at=a, v=b), S(s='onKill', stack=c, cap=mx)), E, f'누적 피해 {a} 달성 시 대미지 +{b}%, 격침마다 +{c}%(최대 {mx}%)', '반영'
    m = re.match(r'^战斗开始时，系统内武器按照战斗序列，选择敌方(防空能力最高|结构值较低|物理抵挡最高)的舰船进行攻击，持续(\d+)秒，冷却(\d+)秒。$', t)
    if m:
        by = {'防空能力最高': 'aa', '结构值较低': 'lowhp', '物理抵挡最高': 'armor'}[m.group(1)]; d, c = int(m.group(2)), int(m.group(3))
        lab = {'aa': '방공 능력이 가장 높은', 'lowhp': '내구도가 낮은', 'armor': '장갑이 가장 높은'}[by]
        return me(S(s='prioBy', by=by), period=d + c, dur=d, start=0), E, f'{d+c}초마다 {d}초 동안 {lab} 함선 우선', '반영'
    m = re.match(r'^战斗开始后(\d+)秒内，己方舰队中(动力|武器)系统击破效率最高的(\d+)艘舰载机，优先选择(结构值|火力)最高且(?:动力|主武器)系统未损坏的(\d+)艘舰船作为目标。$', t)
    if m:
        d, n = int(m.group(1)), int(m.group(3)); by = 'hp' if m.group(4) == '结构值' else 'fire'; st = '동력' if m.group(2) == '动力' else '주무기'
        return [{'who': 'ally', 'air': True, 'count': n, 'dur': d, 'eff': [S(s='prioBy', by=by), S(s='sysPrio', type=st)]}], E, f'전투 시작 {d}초 동안 아군 함재기 {n}기가 ' + ('내구도' if by == 'hp' else '화력') + f'가 가장 높은 함선의 {st} 시스템을 노림', '근사'
    m = re.match(r'^系统内舰载机打击目标优先锁定前排舰船$', t)
    if m:
        return [{'who': 'ally', 'ownAir': True, 'eff': [S(s='prioRow', row='전열')]}], E, '탑재 함재기가 전열 함선 우선', '반영'
    m = re.match(r'^本舰船机库内载机优先攻击不重复的目标$', t)
    if m:
        return [{'who': 'ally', 'ownAir': True, 'eff': [S(s='distinct')]}], E, '탑재 함재기가 서로 다른 목표를 우선', '반영'
    m = re.match(r'^系统内无人艇优先攻击(小型舰船|舰载机)目标$', t)
    if m:
        c = ['호위함', '구축함'] if m.group(1) == '小型舰船' else ['전투기', '호위정']
        return [{'who': 'ally', 'ownAir': True, 'eff': [S(s='prio', cls=c)]}], E, f'탑재 무인정이 {"·".join(c)} 우선', '반영'
    m = re.match(r'^战斗开始后，使系统内搭载的舰载机的前(\d+)轮打击，锁定同一目标进行打击。策略发动期间，提升系统内搭载舰载机的闪避率(\d+)%。$', t)
    if m:
        n, v = int(m.group(1)), int(m.group(2))
        return [{'who': 'ally', 'ownAir': True, 'dur': 30 * n, 'eff': [S(s='sync'), S(s='evade', v=v)]}], E, f'탑재 함재기 첫 {n}라운드(라운드당 30초로 가정) 같은 목표 집중, 회피 +{v}%', '근사'
    m = re.match(r'^每隔(\d+)秒，舰队内所有海雷丁舰船，选择同一个目标进行攻击，持续(\d+)秒$', t)
    if m:
        P, d = int(m.group(1)), int(m.group(2))
        return [{'who': 'ally', 'co': '하이렛딘 가문', 'period': P, 'dur': d, 'start': P, 'eff': [S(s='sync')]}], E, f'{P}초마다 {d}초 동안 하이렛딘 함선 전체가 같은 목표 공격', '반영'
    m = re.match(r'^护卫舰结构值低于(\d+)%后，目标选择模式调整，(\d+)%概率选择当前第一顺位目标中血量最低的目标；护卫舰结构值低于(\d+)%后，目标选择模式调整，必定选择当前第一顺位目标中血量最低的目标$', t)
    if m:
        a, _, b = map(int, m.group(1, 2, 3))
        return [{'who': 'self', 'hp': b, 'once': True, 'eff': [S(s='lowHp', v=1)]}], E, f'내구도 {b}% 미만이면 1순위 목표 중 내구도 최저 목표를 노림({a}% 구간 확률 효과는 생략)', '근사'
    m = re.match(r'^战斗开始(\d+)秒后，系统内武器防空范围扩展为主动防空，并优先打击轰炸机。$', t)
    if m:
        d = int(m.group(1)); return me(S(s='prio', cls=['전투기']), start=d, dur=99999), E, f'전투 시작 {d}초 후 함재기 우선(폭격기 구분은 없음)', '근사'
    m = re.match(r'^主武器优先锁定超主力舰，武器打击时间降低\?%，武器冷却时间降低(\d+)%。$', t)
    # ── 위장
    m = re.match(r'^开启伪装系统，在战斗开始后(\d+)秒内，会被敌方识别为战机。$', t)
    if m:
        d = int(m.group(1)); return me(S(s='disguise', kind='전투기'), dur=d), E, f'전투 시작 {d}초 동안 적이 전투기로 인식(목표 순위만 반영)', '근사'
    if t.startswith('替换发射的伪装电磁信号'):
        return me(S(s='disguise', kind='구축함')), E, '적이 목표를 고를 때 구축함으로 인식', '반영'
    # ── 함재기에게 맞을 때
    m = re.match(r'^受到(?:对方|敌方)?战机(?:打击|攻击)时，(闪避率提升|系统内武器冷却下降|调整舰体识别频段，被战机命中率降低)(\d+)%，(?:持续(\d+)秒，)?(?:此效果)?冷却(?:时间)?(\d+)秒。$', t)
    if m:
        v, d, c = int(m.group(2)), int(m.group(3) or 15), int(m.group(4))
        s = {'闪避率提升': 'evade', '系统内武器冷却下降': 'cd', '调整舰体识别频段，被战机命中率降低': 'evAir'}[m.group(1)]
        lab = {'evade': '회피', 'cd': '무기 쿨타임 감소', 'evAir': '함재기 공격 회피'}[s]
        return me(S(s='onAirHit', dur=d, cd=c, eff=[S(s=s, v=v)])), E, f'적 함재기에 맞으면 {d}초 동안 {lab} +{v}%(재발동 {c}초)' + ('' if m.group(3) else ' — 지속시간 15초로 가정'), '반영' if m.group(3) else '근사'
    m = re.match(r'^受到对方战机打击时，放弃打击当前目标并返回母舰，持续(\d+)秒，冷却(\d+)秒。$', t)
    if m:
        c = int(m.group(2)); return [{'who': 'ally', 'ownAir': True, 'eff': [S(s='onAirHit', cd=c, eff=[S(s='bail')])]}], E, f'탑재 함재기가 적 함재기에 맞으면 공격을 멈추고 귀환(재발동 {c}초)', '반영'
    m = re.match(r'^系统内载机使用主武器对其他载机发起攻击时，在攻击持续期间内有(\d+)%的概率规避所有伤害$', t)
    if m:
        v = int(m.group(1)); return [{'who': 'ally', 'ownAir': True, 'eff': [S(s='evade', v=v // 2)]}], E, f'탑재 함재기 회피 +{v//2}%(함재기 공격 중 {v}% 회피를 평균으로 환산)', '근사'
    # ── 함재기 기타
    m = re.match(r'^对返回的载机进行紧急维修(\d+)%，并使得战机主武器冷却时间延长(\d+)%$', t)
    if m:
        r, c = int(m.group(1)), int(m.group(2)); return me(S(s='airRet', rep=r, cd=c)), E, f'귀환한 함재기 내구도 {r}% 수리, 대신 함재기 쿨타임 +{c}%', '반영'
    m = re.match(r'^系统内载机每经过(\d+)轮往返，下一次两栖载机往复式飞行时间降低(\d+)%$', t)
    if m:
        n, v = int(m.group(1)), int(m.group(2)); a = round(v / (n + 1))
        return F, [{'t': 'rt', 'v': [a]}], f'함재기 비행시간 -{a}%({n}회 왕복마다 -{v}%를 평균으로 환산)', '근사'
    m = re.match(r'^系统内载机每经过(\d+)轮往返，发动1轮精确打击', t)
    if m:
        n = int(m.group(1)); a = round(100 / n)
        return [{'who': 'ally', 'ownAir': True, 'eff': [S(s='dmg', v=a)]}], E, f'탑재 함재기 대미지 +{a}%({n}회 왕복마다 추가 1회 공격을 평균으로 환산)', '근사'
    m = re.match(r'^本系统机库内无人机提升(\d+)%伤害$', t)
    if m:
        v = int(m.group(1)); return [{'who': 'ally', 'ownAir': True, 'eff': [S(s='dmg', v=v)]}], E, f'탑재 무인기 대미지 +{v}%', '반영'
    m = re.match(r'^提高机库内无人机搭载数量(\d+)$', t)
    if m:
        return F, E, f'격납고 무인기 탑재 수 +{m.group(1)} — 시뮬레이터에서는 함재기 수를 직접 늘려 주세요', '해당 없음'
    if t.startswith('从同一个母舰机库起飞的'):
        return F, E, '3기 편대가 같은 목표를 노리고 피해를 나눠 받음 — 시뮬레이터의 기본 편대 규칙과 같아요', '반영'
    # ── 방공·요격
    if t in ('将武器的防空范围扩展到临近排舰船',) or re.match(r'^通过(防空无人机|信息指挥系统)进行辅助定位，使满足条件的舰队内中排舰船搭载的(投射|直射)对空武器，防空范围扩大为临近排。$', t):
        if t.startswith('将'):
            return me(S(s='icptAdj')), E, '미사일 요격 범위를 인접 열까지 확장', '반영'
        return [{'who': 'ally', 'row': '중열', 'eff': [S(s='icptAdj')]}], E, '아군 중열 함선의 미사일 요격 범위를 인접 열까지 확장', '근사'
    m = re.match(r'^本系统防空武器每运行(\d+)秒，下一轮攻击次数增加(\d+)次$', t)
    if m:
        v = int(m.group(2)); return me(S(s='rep', v=v, vsAir=True)), E, f'함재기 대상 타격 +{v}(방공 라운드가 {m.group(1)}초 이상이라고 가정)', '근사'
    m = re.match(r'^系统内防空武器命中舰载机目标时，有(\d+)%概率同时对(?:最多(\d+)组|所有)正在攻击自身的舰载机造成100%的暴击伤害$', t)
    if m:
        p, n = int(m.group(1)), int(m.group(2) or 3); v = p * n
        return me(S(s='dmg', v=v, vsAir=True)), E, f'함재기 대상 대미지 +{v}%(확률·추가 목표를 평균으로 환산)', '근사'
    m = re.match(r'^本公司舰船或舰载机搭载的防空武器有(\d+)%的额外概率对命中目标造成额外(\d+)%伤害$', t)
    if m:
        v = round(int(m.group(1)) * int(m.group(2)) / 100)
        return [{'who': 'ally', 'sameCo': True, 'eff': [S(s='dmg', v=v, vsAir=True)]}, {'who': 'ally', 'sameCo': True, 'air': True, 'eff': [S(s='dmg', v=v, vsAir=True)]}], E, f'같은 회사 함선·함재기의 함재기 대상 대미지 +{v}%(확률 평균)', '근사'
    m = re.match(r'^本公司舰船防空武器冷却降低(\d+)%，本公司对空舰载机飞行时间和防空武器冷却降低(\d+)%。$', t)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        return [{'who': 'ally', 'sameCo': True, 'eff': [S(s='cd', v=a, vsAir=True)]}, {'who': 'ally', 'sameCo': True, 'air': True, 'eff': [S(s='cd', v=b, vsAir=True)]}], E, f'같은 회사 함선 방공 쿨타임 -{a}%, 함재기 방공 쿨타임 -{b}%(비행시간은 생략)', '근사'
    m = re.match(r'^引导同排舰船的防空武器，对舰载机进行攻击时，有(\d+)%概率额外锁定最多(\d+)个舰载机目标发动攻击。$', t)
    if m:
        v = int(m.group(1)) * int(m.group(2)); return [{'who': 'ally', 'sameRow': True, 'eff': [S(s='dmg', v=v, vsAir=True)]}], E, f'같은 열 아군의 함재기 대상 대미지 +{v}%(추가 목표를 평균으로 환산)', '근사'
    m = re.match(r'^在攻击前排目标时，系统内导弹被拦截率降低(\d+)%。$', t)
    if m:
        v = int(m.group(1)); return me(S(s='antiIcpt', v=v, vsRow='전열', wk=['미사일'])), E, f'전열 목표를 칠 때 미사일 피요격 -{v}%', '반영'
    m = re.match(r'^战斗开始后，暂停本系统内武器工作(\d+)秒，同时为舰队(\d+)艘包含导弹/鱼雷武器的舰船（优先选择不重复大型舰船）提供信息引导，目标舰船前(\d+)轮攻击，导弹/鱼雷攻击被拦截率降低(\d+)%。$', t)
    if m:
        d, n, r, v = map(int, m.group(1, 2, 3, 4))
        return [{'who': 'self', 'dur': d, 'eff': [S(s='muteAll')]}, {'who': 'ally', 'count': n, 'dur': 30 * r, 'eff': [S(s='antiIcpt', v=v)]}], E, f'처음 {d}초 동안 이 시스템 정지, 아군 {n}척 미사일·어뢰 피요격 -{v}%({r}라운드 = {30*r}초로 가정)', '근사'
    m = re.match(r'^战斗开始60秒内，所携带的定制护航艇闪避提升(\d+)%，冷却减少(\d+)%$', t)
    if m:
        a, b = int(m.group(1)), int(m.group(2)); return [{'who': 'ally', 'ownAir': True, 'dur': 60, 'eff': [S(s='evade', v=a), S(s='cd', v=b)]}], E, f'전투 시작 60초 동안 탑재 호위정 회피 +{a}%·쿨타임 -{b}%', '반영'
    m = re.match(r'^舰队执行封锁指令时，本舰队优先接战，且同型号舰船会在开战后(\d+)秒内，掩护所有前排舰船。$', t)
    if m:
        d = int(m.group(1)); return me(S(s='cover', row='전열', dur=d, max=99)), E, f'(봉쇄 명령 전투라고 가정) 전투 시작 {d}초 동안 전열 함선 엄호', '근사'
    m = re.match(r'^战斗中，当己方舰队缺少前排单位时，舰船站位调整为前排$', t)
    if m:
        return me(S(s='fillFront')), E, '아군 전열이 비면 전열로 이동', '반영'
    m = re.match(r'^自身结构值首次下降至(\d+)%和(\d+)%时，主武器将对至多(\d+)个敌对目标进行一轮效率为100%的射击。$', t)
    if m:
        a, b, n = map(int, m.group(1, 2, 3))
        return [{'who': 'self', 'hp': h, 'once': True, 'eff': [S(s='volley', v=n)]} for h in (a, b)], E, f'내구도가 처음 {a}%·{b}%가 될 때 주무기로 목표 최대 {n}개에 1라운드 추가 사격', '반영'
    m = re.match(r'^每(\d+)秒，系统主武器随机选择战场中(\d+)个有效目标，额外对其进行一次射击。$', t)
    if m:
        P, n = int(m.group(1)), int(m.group(2)); return me(S(s='volley', v=n, one=True), period=P, start=P), E, f'{P}초마다 주무기가 무작위 목표 {n}개에 1발씩 추가 사격', '반영'
    m = re.match(r'^聚能脉冲武器每连续对同一目标打击(\d+)轮后，武器伤害会提高(\d+)%，最多提高(\d+)%。切换目标后重置。$', t)
    if m:
        n, v, c = map(int, m.group(1, 2, 3)); return me(S(s='streak', n=n, v=v, cap=c, wk=['펄스 캐논'])), E, f'펄스 캐논이 같은 목표를 {n}라운드 칠 때마다 대미지 +{v}%(최대 {c}%), 목표가 바뀌면 초기화', '반영'
    m = re.match(r'^目标类型战机时，打击持续时间降低(\d+)%，冷却(\d+)秒。$', t)
    if m:
        v = int(m.group(1)); return me(S(s='dur', v=v, vsAir=True)), E, f'함재기를 칠 때 공격 시간 -{v}%', '반영'
    m = re.match(r'^战机主武器每运行(\d+)轮次后，下一轮打击对目标额外施加干扰，使目标无法按照战斗序列顺序锁定目标，持续(\d+)秒$', t)
    if m:
        n, d = int(m.group(1)), int(m.group(2))
        return [{'who': 'ally', 'ownAir': True, 'eff': [S(s='nth', n=n, main=True, tgDeb=S(s='noPrio'), tgDur=d)]}], E, f'탑재 함재기 {n}라운드마다 목표가 {d}초 동안 우선순위 없이 무작위로 목표 선택', '반영'
    m = re.match(r'^战斗开始时，系统内武器前(\d+)轮超载运行，命中后额外降低当前目标(\d+)%的命中率。$', t)
    if m:
        n, v = int(m.group(1)), int(m.group(2)); return me(S(s='firstN', n=n, tgDeb=S(s='hit', v=-v), tgDur=30)), E, f'첫 {n}라운드 명중 시 목표 명중률 -{v}%(30초로 가정)', '근사'
    # ── 수리
    m = re.match(r'^提高本舰船对本公司舰船(\d+)%的维修速度', t)
    if m:
        v = int(m.group(1)); return me(S(s='repCo', v=v)), E, f'같은 회사 함선 수리 효과 +{v}%(정박 효과는 해당 없음)', '반영'
    m = re.match(r'^无人机工作(\d+)个轮次后，进入高效工作模式，其工作的持续时间和冷却时间均降低(\d+)%$', t)
    if m:
        n, v = int(m.group(1)), int(m.group(2)); return me(S(s='afterN', n=n, drone=True, cd=v, dur=v)), E, f'수리 무인기 {n}라운드 후 지속·쿨타임 -{v}%', '반영'
    m = re.match(r'^战斗开始后，每隔(\d+)秒，机库内无人机下一轮维修的持续时间和冷却时间缩短(\d+)%$', t)
    if m:
        P, v = int(m.group(1)), int(m.group(2)); return me(S(s='cd', v=v, wk=['수리 무인기']), S(s='dur', v=v, wk=['수리 무인기']), period=P, start=P, dur=P / 2), E, f'{P}초마다 수리 무인기 다음 라운드 지속·쿨타임 -{v}%(적용 구간 {P//2}초로 가정)', '근사'
    m = re.match(r'^战斗开始(\d+)秒后，每次维修携带2个一次性维修装甲进行维修。$', t)
    if m:
        d = int(m.group(1)); return me(S(s='repair', v=100), start=d, dur=99999), E, f'전투 시작 {d}초 후 수리 효과 2배', '근사'
    m = re.match(r'^系统内无人机主武器每工作(\d+)轮，下一轮维修额外消耗一个一次性维修装甲，并对己方前排结构值最低的一个舰船进行一次维修。$', t)
    if m:
        n = int(m.group(1)); a = round(100 / n); return me(S(s='repair', v=a)), E, f'수리 효과 +{a}%({n}라운드마다 추가 수리 1회를 평균으로 환산)', '근사'
    m = re.match(r'^自身结构比例降至(\d+)%时，每轮消耗1个一次性维修装甲，对自身进行(\d+)%效果的维修，持续(\d+)轮，一场战斗只触发一次。$', t)
    if m:
        h, v, n = map(int, m.group(1, 2, 3))
        return [{'who': 'self', 'hp': h, 'once': True, 'dur': 20 * n, 'eff': [S(s='selfRep', v=v - 100)]}], E, f'내구도 {h}% 이하가 되면 {20*n}초(라운드당 20초 가정) 동안 자신을 {v}% 효과로 수리(전투당 1회)', '근사'
    m = re.match(r'^在对目标舰船进行维修时，维修模块每轮工作时有(\d+)%概率对维修目标施加自主修复效果', t)
    if m:
        return me(S(s='repair', v=int(m.group(1)))), E, f'수리 효과 +{m.group(1)}%(자가 수리 부여를 평균으로 환산)', '근사'
    return None
