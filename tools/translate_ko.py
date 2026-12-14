"""data/ 의 JSON에 남은 중국어를 한국어로 바꿔요. 여러 번 돌려도 결과가 같아요.

python3 tools/translate_ko.py data            # ships.json, game_data.json, tech.json 갱신
python3 tools/translate_ko.py data --report   # 바꾸지 않고 남는 중국어만 보고

- 함선 이름: tools/ko_names.py (공식 공지·나무위키 기준, 못 찾은 건 CHECK)
- 테크 이름: tools/ko_tech_names.txt
- 시스템·무기·효과 용어: tools/ko_terms.txt
- 무기 이름은 게임 표기처럼 '"브랜드" 모델명'만 남겨요(같은 모델명이 겹치면 종류를 덧붙여요).
- 원문은 지우지 않아요: game_data 의 함선은 nameCn, 테크 노드는 nmCn, 위키 함선 설명(desc)에 원문이 남아 있어요.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ko_names import NAME, CHECK  # noqa: E402

CJK = re.compile(r'[一-鿿]')


def load_pairs(fn):
    out = {}
    for line in open(os.path.join(HERE, fn), encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line.startswith('#') or '=' not in line:
            continue
        k, v = line.split('=', 1)
        out[k] = v
    return out


TERMS = load_pairs('ko_terms.txt')
TECH_NM = load_pairs('ko_tech_names.txt')
SENT = {k.replace('\\n', '\n'): v.replace('\\n', '\n') for k, v in load_pairs('ko_sentences.txt').items()}
KEYS = sorted(TERMS, key=len, reverse=True)
PUNCT = {'“': '"', '”': '"', '‘': "'", '’': "'", '：': ': ', '，': ', ', '。': '. ', '；': '; ', '（': '(', '）': ')', '、': ', ', '～': '~', '／': '/', 'Ⅰ': 'I', 'Ⅱ': 'II', '毫米': 'mm'}


def tr_terms(s):
    """용어집으로 가장 긴 일치부터 바꾸고 낱말 사이를 띄워요."""
    if not CJK.search(s):
        return s
    for k, v in PUNCT.items():
        s = s.replace(k, v)
    out, i, prev_ko = [], 0, False
    while i < len(s):
        for k in KEYS:
            if s.startswith(k, i):
                v = TERMS[k]
                if out and prev_ko and v:
                    out.append(' ')
                elif out and out[-1] and out[-1][-1].isalnum() and v and not out[-1].endswith(('"', "'", '-', '(', ' ')):
                    out.append(' ')
                out.append(v)
                i += len(k)
                prev_ko = True
                break
        else:
            c = s[i]
            if prev_ko and (c.isalnum() and c.isascii()):
                out.append(' ')
            out.append(c)
            prev_ko = False
            i += 1
    r = ''.join(out)
    r = re.sub(r' {2,}', ' ', r).replace('" ', '"').strip()
    r = re.sub(r'(?<=\S) 형(?= |$|\))', '형', r)
    # 따옴표 짝 맞추기: 여는 따옴표 뒤 공백 제거, 닫는 따옴표 뒤에 영문이 붙으면 띄우기
    r = re.sub(r'"\s+', '"', r)
    r = re.sub(r'(\S)"(\S)', lambda m: m.group(1) + '"' + (' ' if m.group(2).isalnum() and m.group(1) != ' ' else '') + m.group(2), r)
    return r


# ── 문장 템플릿 (테크 설명·고유 효과). □ 는 수치 자리.
N = r'([□\d.~]+)'
RULES = [
    (r'开放本系统调校能力，允许对系统内已强化的□进行调校。', '이 시스템의 조율을 열어, 강화한 □을(를) 조율할 수 있어요.'),
    (r'^舰船结构值(?:提升|提高)' + N + '%$', r'함선 내구도 \1% 증가'),
    (r'^(主)?系统结构值(?:提升|提高)' + N + '%$', lambda m: ('주 ' if m.group(1) else '') + f'시스템 내구도 {m.group(2)}% 증가'),
    (r'^(主)?系统(?:内)?(?:所有)?武器(?:的)?冷却时间(?:下降|减少|降低)' + N + '%$', lambda m: ('주 ' if m.group(1) else '') + f'시스템 무기 쿨타임 {m.group(2)}% 감소'),
    (r'^系统内所有武器的伤害提高' + N + '%$', r'시스템 모든 무기 대미지 \1% 증가'),
    (r'^(主)?系统(?:内)?(.+?)(?:伤害)(?:提升|提高)' + N + '%$', lambda m: ('주 ' if m.group(1) else '') + f'시스템 {tr_terms(m.group(2))} 대미지 {m.group(3)}% 증가'),
    (r'^常规移动速度提升' + N + '%$', r'일반 항해 속도 \1% 증가'),
    (r'^曲率移动速度提升' + N + '%$', r'워프 속도 \1% 증가'),
    (r'^物理伤害抵抗提高' + N + '$', r'물리 저항(장갑) +\1'),
    (r'^能量伤害抵抗提高' + N + '%$', r'에너지 저항(실드치) +\1%'),
    (r'^系统内武器对(.+?)命中提升' + N + '%$', lambda m: f'시스템 무기의 {tr_terms(m.group(1)).replace("/", "·")} 대상 명중 {m.group(2)}% 증가'),
    (r'^系统内武器的攻击将有' + N + '%概率额外造成' + N + '%暴击伤害$', r'시스템 무기 공격이 \1% 확률로 \2% 치명타 피해'),
    (r'^系统内武器的攻击舰载机目标时将有' + N + '%概率额外造成' + N + '%暴击伤害$', r'함재기를 공격할 때 \1% 확률로 \2% 치명타 피해'),
    (r'^系统内武器的攻击舰载机目标时将额外提升' + N + '%暴击伤害$', r'함재기를 공격할 때 치명타 피해 \1% 증가'),
    (r'^本(?:系统|舰船)机库(?:平台)?内(?:的所有)?(.+?)飞行时间和(主)?武器冷却时间减少' + N + '%$', lambda m: f'격납고 {tr_terms(m.group(1)).replace("/", "·")} 비행 시간·{"주무기 " if m.group(2) else "무기 "}쿨타임 {m.group(3)}% 감소'),
    (r'^本系统机库内载机/无人机主武器冷却时间减少' + N + '%,飞行时间减少' + N + '%$', r'격납고 함재기·무인기 주무기 쿨타임 \1% 감소, 비행 시간 \2% 감소'),
    (r'^提升系统内防空武器的锁定效率' + N + '%$', r'시스템 방공 무기 록온 효율 \1% 증가'),
    (r'^本系统机库(?:平台)?内(?:的所有)?(.+?)(攻城)?伤害提高' + N + '%$', lambda m: f'격납고 {tr_terms(m.group(1)).replace("/", "·")} {"공성 " if m.group(2) else ""}대미지 {m.group(3)}% 증가'),
    (r'^本系统机库内(.+?)命中率提升' + N + '%$', lambda m: f'격납고 {tr_terms(m.group(1)).replace("/", "·")} 명중률 {m.group(2)}% 증가'),
    (r'^本(?:系统|舰船)机库(?:平台)?内(?:的所有)?(.+?)锁定目标速度加快' + N + '%$', lambda m: f'격납고 {tr_terms(m.group(1)).replace("/", "·")} 록온 속도 {m.group(2)}% 증가'),
    (r'^本系统机库内(.+?)(飞行时间|武器冷却时间)减少' + N + '%$', lambda m: f'격납고 {tr_terms(m.group(1)).replace("/", "·")} {"비행 시간" if m.group(2) == "飞行时间" else "무기 쿨타임"} {m.group(3)}% 감소'),
    (r'^舰船闪避率提升' + N + '%$', r'함선 회피율 \1% 증가'),
    (r'^系统内导弹命中提升' + N + '%/鱼雷命中提升' + N + '%$', r'시스템 미사일 명중 \1%, 어뢰 명중 \2% 증가'),
    (r'^系统内(.+?)命中提升' + N + '%$', lambda m: f'시스템 {tr_terms(m.group(1))} 명중 {m.group(2)}% 증가'),
    (r'^系统内武器对巡洋舰及级别更大舰船的命中提升' + N + '%$', r'시스템 무기의 순양함 이상 대상 명중 \1% 증가'),
    (r'^使舰载机(?:主|所有)?武器选择目标时间下降' + N + '%$', r'함재기 무기 목표 선택 시간 \1% 감소'),
    (r'^系统内武器选择目标时间下降' + N + '%$', r'시스템 무기 목표 선택 시간 \1% 감소'),
    (r'^降低被导弹命中率' + N + '%/鱼雷命中率' + N + '%$', r'미사일 피격률 \1%, 어뢰 피격률 \2% 감소'),
    (r'^被(.+?)命中率下降' + N + '%$', lambda m: f'{tr_terms(m.group(1))} 피격률 {m.group(2)}% 감소'),
    (r'^舰队内后排舰船被(.+?)命中率下降' + N + '%$', lambda m: f'함대 후열 함선의 {tr_terms(m.group(1))} 피격률 {m.group(2)}% 감소'),
    (r'^系统内无人机维修效果提升' + N + '%$', r'시스템 무인기 수리 효과 \1% 증가'),
    (r'^本系统机库平台内的无人机维修效果提升' + N + '%$', r'격납고 무인기 수리 효과 \1% 증가'),
    (r'^全舰无人机维修效果提升' + N + '%$', r'함선 전체 무인기 수리 효과 \1% 증가'),
    (r'^系统内武器暴击伤害提高' + N + '%$', r'시스템 무기 치명타 피해 \1% 증가'),
    (r'^系统内武器攻城伤害提高' + N + '%$', r'시스템 무기 공성 대미지 \1% 증가'),
    (r'^系统内武器对空伤害提高' + N + '%$', r'시스템 무기 대공 대미지 \1% 증가'),
    (r'^(主|系统)?(?:系统)?受到暴击伤害下降' + N + '%$', lambda m: {'主': '주 시스템', '系统': '시스템', None: ''}[m.group(1)] + (' ' if m.group(1) else '') + f'받는 치명타 피해 {m.group(2)}% 감소'),
    (r'^本系统机库内载机对导弹闪避提高' + N + '%$', r'격납고 함재기의 미사일 회피 \1% 증가'),
    (r'^提升本系统自动维修效率' + N + '%$', r'시스템 자동 수리 효율 \1% 증가'),
    (r'^系统内(导弹|鱼雷)被拦截率下降' + N + '%$', lambda m: f'시스템 {tr_terms(m.group(1))} 피요격률 {m.group(2)}% 감소'),
    (r'^往复式舰载机飞行时间下降' + N + '%$', r'왕복형 함재기 비행 시간 \1% 감소'),
    (r'^(?:使舰载机主武器)?打击间隔缩短' + N + '%$', r'타격 간격 \1% 감소'),
    (r'^模块仓储量提高' + N + '%$', r'모듈 저장량 \1% 증가'),
    (r'^舰船仓储量提高' + N + '%$', r'함선 저장량 \1% 증가'),
    (r'^每点抵挡伤害提供的受维修效果提高' + N + '%$', r'막아낸 피해 1당 받는 수리 효과 \1% 증가'),
    (r'^受到系统伤害降低' + N + '$', r'받는 시스템 피해 \1 감소'),
    (r'^系统维修效果提升' + N + '%$', r'시스템 수리 효과 \1% 증가'),
    (r'^系统内武器(?:提升|获得)导弹拦截率' + N + '%/鱼雷拦截率' + N + '%$', r'시스템 무기 미사일 요격률 \1%, 어뢰 요격률 \2%'),
    (r'^掩护时间延长' + N + '秒$', r'엄호 시간 \1초 연장'),
    (r'^系统内作业模块的作业效率提升' + N + '%$', r'시스템 작업 모듈 효율 \1% 증가'),
    (r'^系统内无人机开采速度提高' + N + '%$', r'시스템 무인기 채굴 속도 \1% 증가'),
    (r'^支援舰(生产|维修|补给)速度提升' + N + '%(.*)$', lambda m: f'지원함 {dict(生产="생산", 维修="수리", 补给="보급")[m.group(1)]} 속도 {m.group(2)}% 증가'),
    (r'^支援舰定制模组仓储提高' + N + '$', r'지원함 맞춤 모듈 저장량 +\1'),
    (r'^支援舰自持指挥值提升' + N + '$', r'지원함 자체 지휘값 +\1'),
    (r'^系统内对舰载机的维修时间降低' + N + '秒$', r'함재기 수리 시간 \1초 감소'),
    (r'^系统内对舰载机的维修结构值上限提升' + N + '%$', r'함재기 수리 내구도 상한 \1% 증가'),
    (r'^系统武器输出时间降低' + N + '%$', r'시스템 무기 공격 지속 시간 \1% 감소'),
    (r'^提升对方武器锁定时间' + N + '%$', r'적 무기 록온 시간 \1% 증가'),
    (r'^对目标进行支援时，目标命中率额外提升' + N + '%$', r'지원 대상의 명중률 추가 \1% 증가'),
    (r'^对目标进行干扰时，目标命中率额外下降' + N + '%$', r'교란 대상의 명중률 추가 \1% 감소'),
    (r'^系统内控制作业冷却时间下降' + N + '%$', r'시스템 제어 작업 쿨타임 \1% 감소'),
    (r'^本舰船主武器优先打击(.+?)目标。$', lambda m: f'주무기가 {tr_terms(m.group(1))}을(를) 우선 타격해요.'),
    (r'^(干扰|防护|护盾)效果持续时间提升' + N + '%$', lambda m: f'{dict(干扰="교란", 防护="방호", 护盾="보호막")[m.group(1)]} 효과 지속 시간 {m.group(2)}% 증가'),
    (r'^快速维修预制模组消耗降低' + N + '%$', r'신속 수리 조립식 모듈 소모 \1% 감소'),
    (r'^本次战斗掩护目标数上限增加' + N + '$', r'이번 전투 엄호 대상 수 상한 +\1'),
    (r'^战略打击(范围半径|最大目标数)\+' + N + '$', lambda m: f'전략 타격 {"범위 반경" if m.group(1) == "范围半径" else "최대 목표 수"} +{m.group(2)}'),
    (r'^舰船站位调整为(前排|中排|后排)$', lambda m: f'함선 배치를 {tr_terms(m.group(1))}로 변경'),
    (r'^武器分散打击' + N + '个目标$', r'무기가 목표 \1개로 분산 타격'),
    (r'^溶解弹造成的溶解效果持续时间延长' + N + '秒$', r'용해탄의 용해 효과 지속 시간 \1초 연장'),
    (r'^攻击命中目标时，施加溶解效果的概率增加' + N + '%$', r'명중 시 용해 효과 부여 확률 \1% 증가'),
    (r'^舰载机内所有武器命中率提升' + N + '%$', r'함재기 모든 무기 명중률 \1% 증가'),
    (r'^系统内携带的一次性维修装甲增加' + N + '；?$', r'일회용 수리 장갑 +\1'),
    (r'^系统内舰载机触发紧急维修的结构值阈值提升' + N + '%$', r'함재기 긴급 수리 발동 내구도 기준 \1% 상향'),
    (r'^目标为巡洋舰时，伤害提升' + N + '%，(攻击持续时间延长|打击冷却提高)' + N + '%。?$', lambda m: f'목표가 순양함이면 대미지 {m.group(1)}% 증가, ' + ('공격 지속 시간' if m.group(2) == '攻击持续时间延长' else '쿨타임') + f' {m.group(3)}% 증가'),
    (r'^自身结构比例降至' + N + '%时，舰船闪避率提升' + N + '%，持续' + N + '秒，一场战斗只触发一次。$', r'내구도가 \1% 이하가 되면 회피율 \2% 증가(\3초, 전투당 1회)'),
    (r'^每' + N + '秒时，(?:系统内(?:所有)?武器)锁定战舰临近排范围内对方战机并进行攻击，并提高对战机命中率' + N + '%，持续' + N + '秒。$', r'\1초마다 인접 열의 적 전투기를 록온해 공격하고, 전투기 대상 명중률 \2% 증가(\3초)'),
    (r'^每' + N + '秒令(?:系统内|舰船内)所有武器(?:跟随主武器)?集中单一目标打击，(?:所有)?武器冷却时间下降' + N + '%，持续' + N + '秒。$', r'\1초마다 모든 무기가 한 목표를 집중 타격하고 쿨타임 \2% 감소(\3초)'),
    (r'^受到攻击时，闪避率提升' + N + '%，持续' + N + '秒，冷却' + N + '秒。$', r'피격 시 회피율 \1% 증가(\2초, 쿨타임 \3초)'),
    (r'^指挥舰队对(.+)发起战略打击$', lambda m: '함대에 전략 타격 지시: ' + tr_terms(m.group(1)).replace('吉米', 'km')),
]
RULES = [(re.compile(p), r) for p, r in RULES]


def tr_sentence(s):
    if not CJK.search(s):
        return s
    if s in SENT:
        return SENT[s]
    for p, r in RULES:
        m = p.search(s)
        if m:
            return p.sub(r, s) if isinstance(r, str) else r(m)
    t = tr_terms(s)
    # 용어집만으로 다 옮기지 못한 문장은 섞인 글보다 원문이 나아서 그대로 둬요(화면에 나오지 않는 설명들).
    return s if CJK.search(t) else t


# ── 무기 이름: '"브랜드" 모델명'
WCODE = re.compile(r'[A-Za-z0-9][A-Za-z0-9./\-x]*[0-9][A-Za-z0-9./\-x]*')


def weapon_short(cn):
    s = cn
    for k, v in PUNCT.items():
        s = s.replace(k, v)
    m = re.match(r'^(.*?"[^"]+")?(.*)$', s)
    head, rest = (m.group(1) or ''), m.group(2)
    # 모델명: 처음부터 '型' 또는 한자 설명이 시작되기 전까지
    code = re.match(r'^([-A-Za-z0-9./\sxX]*?)(型|(?=[一-鿿])|$)', rest)
    c = code.group(1).strip() if code else ''
    if not re.search(r'\d', c):
        return None
    desc = rest[len(code.group(0)):]
    return tr_terms(head).strip() + ((' ' if head and not c.startswith('-') else '') + c), tr_terms(desc).strip()


def build_weapon_map(cn_names):
    short = {}
    for cn in cn_names:
        r = weapon_short(cn)
        short[cn] = r
    # 같은 모델명이 다른 원문에서 나오면 설명을 붙여 구분
    by = {}
    for cn, r in short.items():
        if r:
            by.setdefault(r[0], set()).add(cn)
    out = {}
    for cn, r in short.items():
        if not r:
            out[cn] = tr_terms(cn)
        elif len(by[r[0]]) > 1 and r[1]:
            out[cn] = f'{r[0]} {r[1]}'
        else:
            out[cn] = r[0]
    return out


TYPE_NOUNS = ['전투순양함', '항공모함', '순양함', '구축함', '호위함', '지원함', '전투함', '공격기', '폭격기', '전투기', '정찰기', '요격기', '호위정', '미사일정', '어뢰정', '코르벳',
              '상륙함', '돌격함', '습격함', '수송선', '조사선', '관광선', '공성함', '지휘함', '무기고함', '비행 전차']

# 나무위키 형 이름(뒤의 '형'은 화면에서 붙여요)
LABEL = {
    '40101': 'A 일반', '40102': 'B 미사일', '40103': 'C 이온 캐논', '40104': 'D 수송',
    '40401': 'A 수송', '40402': 'B 지원', '40403': 'C 전술', '40201': 'A 캐논', '40202': 'B 중형 캐논', '40203': 'C 장갑',
    '41101': 'A 레일건', '41102': 'B 어뢰', '41001': 'A 지원', '41002': 'B 수륙양용', '41003': 'C 펄스 캐논',
    '40801': 'A 대함', '40802': 'B 종합', '40803': 'C 방공', '40701': 'A 지원', '40702': 'B 수송',
    '40501': 'A 공격', '40502': 'B 돌격', '40503': 'C 방어', '41201': 'A 일반', '41202': 'B 장갑', '41203': 'C 방공',
    '41501': 'A 일반', '41502': 'B 전술', '41401': 'A 방공', '41402': 'B 방해', '42001': 'A 일반', '42002': 'B 대함',
    '31201': 'A 대함', '31202': 'B 미사일', '31203': 'C 방공', '30301': 'A 돌격', '30302': 'B 방공',
    '30201': 'A 종합', '30202': 'B 펄스 캐논', '30203': 'C 방공', '31301': 'A 레일건', '31302': 'B 펄스 캐논',
    '31601': 'A 대함', '31602': 'B 어뢰', '31603': 'C 스텔스', '30801': 'A 정찰', '30802': 'B 중형 캐논', '30803': 'C 특수',
    '31801': 'A 방어', '31802': 'B 공격', '31803': 'C 특수', '30701': 'A 공성', '30702': 'B 지원', '30703': 'C 방공',
    '30501': 'A 레일건', '30502': 'B 이온 캐논', '30503': 'C 방어', '37101': 'A 일반', '37102': 'B 어뢰',
    '38201': 'A 공성', '38202': 'B 미사일', '32301': 'A 일반', '32302': 'B 특수',
    '50201': 'A 종합', '50202': 'B 포격', '50203': 'C 수송', '50204': 'D 지원', '50101': 'A 종합', '50102': 'B 펄스 캐논', '50103': 'C 레일건', '50104': 'D 수송',
    '50401': 'A 어뢰', '50402': 'B 대함', '50403': 'C 지원', '50301': 'A 이온 캐논', '50302': 'B 대함', '50303': 'C 공성',
    '51201': 'A 레일건', '51202': 'B 플라즈마', '51001': 'A 일반', '51002': 'B 전술', '51003': 'C 방공', '51101': 'A 지원', '51102': 'B 대함',
    '51301': 'A 종합', '51302': 'B 이온 캐논', '51303': 'H 민간', '50601': 'A 탄도', '50602': 'B 중형 캐논', '50603': 'C 방어',
    '50501': 'A 일반', '50502': 'B 방공', '50503': 'C 돌격', '51401': 'A 종합', '51402': 'B 방공', '51403': 'C 방어 돌파',
    '57201': 'A 일반', '57202': 'B 수송', '52101': 'A 방해', '52102': 'B 방공', '52001': 'A 종합', '52002': 'B 방어', '52003': 'C 지원',
    '21101': 'A 미사일', '21102': 'B 캐논', '21103': 'C 고속', '21601': 'A 방해', '21602': 'B 경보', '21501': 'A 다기능', '21502': 'B 도킹',
    '20901': 'A 탄도', '20902': 'B 펄스 캐논', '20701': 'A 공격', '20702': 'B 방어 돌파', '20301': 'A 고속', '20302': 'B 특수',
    '21701': 'A 방어', '21702': 'B 방공', '22201': 'A 대함', '22202': 'B 공격', '22301': 'A 돌격', '22302': 'B 다기능',
    '12501': 'A 펄스 캐논', '12502': 'B 방해', '12503': 'C 다기능', '12601': 'A 대함', '12602': 'B 방어', '12603': 'C 어뢰',
    '31101': 'A 호위', '31102': 'B 공성', '58201': 'A 운반', '58202': 'B 수송', '57303': 'C 지원',
}


def label_for(gid, idx):
    if gid in LABEL:
        return LABEL[gid]
    nm = NAME.get(gid, '')
    desc = nm.split('-', 1)[1] if '-' in nm else nm
    desc = desc.replace('TE ', '').strip()
    for t in TYPE_NOUNS:
        if desc.endswith(t) and desc != t:
            desc = desc[: -len(t)].strip()
            break
    return 'ABCDEFGH'[idx] + ' ' + desc


# 회사 이름: 나무위키·공식 표기로 통일 (값이 정확히 같을 때만 바꿔요)
CO_KO = {'안토니우스': '안토니오스 재단', '목성 공업': '주피터 공업', '미앙 공약': '다운 조약', '판구': '판게아 개발', '레이훠 과학': '썬더볼트 그룹', '하이레딘 가문': '하이렛딘 가문'}


def fix_co(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and v in CO_KO:
                o[k] = CO_KO[v]
            else:
                fix_co(v)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if isinstance(v, str) and v in CO_KO:
                o[i] = CO_KO[v]
            else:
                fix_co(v)


def walk_fx(fx):
    if isinstance(fx, dict):
        fx = [fx]
    for f in fx or []:
        if isinstance(f, dict):
            if f.get('n'):
                f['n'] = TECH_NM.get(f['n']) or tr_terms(f['n'])
            if f.get('txt'):
                f['txt'] = tr_sentence(f['txt'])


def main():
    d = sys.argv[1]
    report = '--report' in sys.argv
    P = lambda n: os.path.join(d, n)
    G = json.load(open(P('game_data.json'), encoding='utf-8'))
    T = json.load(open(P('tech.json'), encoding='utf-8'))
    S = json.load(open(P('ships.json'), encoding='utf-8'))

    # 무기 이름 대응표(게임 데이터 + 위키)
    wcn = set()
    for g in G['ships']:
        for w in g['weapons']:
            wcn.add(w.get('nameCn') or w['name'])
    for sh in S['ships']:
        for o in [sh] + sh.get('variants', []):
            for sy in o.get('systems', []):
                for w in sy.get('weapons', []):
                    if CJK.search(w.get('name', '')):
                        wcn.add(w['name'])
    WMAP = build_weapon_map(sorted(x for x in wcn if CJK.search(x)))

    # game_data
    for g in G['ships']:
        g.setdefault('nameCn', g['name'])
        g['name'] = NAME.get(g['id'], g['name'] if not CJK.search(g['name']) else tr_terms(g['name']))
        if g['id'] in CHECK:
            g['nameCheck'] = CHECK[g['id']]
        for s in g['systems']:
            s.setdefault('nameCn', s['name']); s['name'] = tr_terms(s['nameCn'])
        for w in g['weapons']:
            w.setdefault('nameCn', w['name']); w['name'] = WMAP.get(w['nameCn'], tr_terms(w['nameCn']))
            if w.get('sys'):
                w['sys'] = tr_terms(w['sys'])
        for k in g.get('docks', []):
            if k.get('m'):
                k['m'] = tr_terms(k['m'])
        for x in g.get('innates', []):
            for f in ('n', 'sys'):
                if x.get(f):
                    x[f] = TECH_NM.get(x[f]) or tr_terms(x[f])
            if x.get('d'):
                x['d'] = tr_sentence(x['d'])
        walk_fx(g.get('fx'))
        for rk in ('role', 'roleKo'):
            if g.get(rk) and CJK.search(g[rk]):
                g[rk] = tr_terms(g[rk]).replace('{{', '').strip(' -')
        if g.get('tags') and CJK.search(g['tags']):
            g['tags'] = ', '.join(TECH_NM.get(t.strip()) or (lambda x: t.strip() if CJK.search(x) else x)(tr_terms(t.strip())) for t in re.split('[,、]', g['tags']))

    # tech
    for sid, t in T['ships'].items():
        for s in t['systems']:
            s.setdefault('nameCn', s['name']); s['name'] = tr_terms(s['nameCn'])
        for n in t['nodes']:
            if n.get('nm'):
                n.setdefault('nmCn', n['nm']); n['nm'] = TECH_NM.get(n['nmCn']) or tr_terms(n['nmCn'])
            if n.get('d'):
                n.setdefault('dCn', n['d']); n['d'] = tr_sentence(n['dCn'])
            walk_fx(n.get('fx'))
    T['meta']['note'] = '정점·조율 제외. e=시뮬레이터가 읽는 효과, v=레벨별 값. 이름·설명은 한국어로 옮겼고 원문은 nmCn·dCn에 있어요.'

    # ships
    gname = {g['id']: g for g in G['ships']}
    for sh in S['ships']:
        bulk = (sh.get('desc') or '').startswith('원문:')
        objs = [sh] + sh.get('variants', [])
        for i, o in enumerate(objs):
            df = o.get('def') or {}
            gid = df.get('gid')
            if bulk and gid in NAME:
                if i == 0:
                    sh['name'] = NAME[gid]
                    if sh.get('variants'):
                        sh['vlabel'] = label_for(gid, 0)
                else:
                    o['label'] = label_for(gid, i)
                if gid in CHECK:
                    df['nameCheck'] = CHECK[gid]
                else:
                    df.pop('nameCheck', None)
            if df.get('src') and gid in gname:
                df['src'] = f"비리비리 위키 공식 설정 덤프 #{gid} ({gname[gid]['nameCn']})"
            if df.get('role') and CJK.search(df['role']):
                df['role'] = tr_terms(df['role'])
            for k in df.get('docks', []) or []:
                if k.get('m') and CJK.search(k['m']):
                    k['m'] = tr_terms(k['m'])
            walk_fx(df.get('fx'))
            for sy in o.get('systems', []):
                if sy.get('sysName') and CJK.search(sy['sysName']):
                    sy['sysName'] = tr_terms(sy['sysName'])
                for w in sy.get('weapons', []):
                    if CJK.search(w.get('name', '')):
                        w['name'] = WMAP.get(w['name'], tr_terms(w['name']))
        # 같은 함급의 형 이름이 겹치면 번호를 붙여 구분
        if sh.get('variants'):
            seen = {}
            for o in [None] + sh['variants']:
                lb = sh['vlabel'] if o is None else o['label']
                if lb in seen:
                    seen[lb] += 1
                    lb2 = f'{lb} {seen[lb]}'
                    if o is None: sh['vlabel'] = lb2
                    else: o['label'] = lb2
                else:
                    seen[lb] = 1

    fix_co(G); fix_co(T); fix_co(S)

    # 남은 중국어 보고
    left = {}
    def scan(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ('nameCn', 'nmCn', 'dCn', 'desc', 'src', 'flag', 'raw', 'nameCheck'):
                    continue
                scan(v, path + '.' + k)
        elif isinstance(o, list):
            for v in o:
                scan(v, path)
        elif isinstance(o, str) and CJK.search(o):
            left.setdefault(path, set()).add(o)
    scan(G, 'game'); scan(T, 'tech'); scan(S, 'ships')
    agg = {}
    for p, ss in left.items():
        key = re.sub(r'\.\d{5}\.', '.*.', p)
        agg.setdefault(key, set()).update(ss)
    for p, ss in sorted(agg.items(), key=lambda x: -len(x[1])):
        print(len(ss), p, list(ss)[:6])
    if not report:
        json.dump(G, open(P('game_data.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        json.dump(T, open(P('tech.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        json.dump(S, open(P('ships.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('saved')


if __name__ == '__main__':
    main()
