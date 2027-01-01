"""Read evidence from field names, literals and local language cues, without a proposed plan."""
import re
from .zero_work_schema import MAX_VALUE, UNIT_RE, need, Hold
from .zero_work_plan import prepare,validate,syntax
from .zero_work_prose import plain,style,RESTRICT

# These are word-level meanings. No industry, schema, full question or expected answer.
SUFFIX = [
    ("le", r"을?\s*넘지\s*않|를?\s*초과하지\s*않|보다\s*크지\s*않|이하|까지|이내|or\s+(?:less|fewer|lower)\b"),
    ("ge", r"에?\s*못\s*미치지\s*않|보다\s*작지\s*않|이상|부터|or\s+(?:more|higher|greater)\b"),
    ("gt", r"(?:을|를)?\s*초과(?:하는|한|하며|하고|하면|해서)?|(?:을|를|이|가)?\s*넘(?:는|은|었|어|을|으|긴|기|으면서|(?=거나))|보다\s*(?:큰|많|높|긴|길|오래|크|넘)|보다\s*더\s*(?:많|높|큰|긴)"),
    ("lt", r"미만|(?:이|가)?\s*(?:안\s*되|안\s*된|안\s*돼|안\s*되는|되지\s*않)|에?\s*못\s*미치|보다\s*(?:작|적|낮|짧)"),
    ("eq", r"인|일\s*(?:때|경우)|(?:이|하)?고|이며|이면|와\s*같|과\s*같|만(?:인|$|\s)|로\s*같|짜리|에\s*해당"),
]
PREFIX = [
    ("le", r"<=|≤|최대|많아야|기껏해야|\b(?:at most|no more than|up to|not above)"),
    ("ge", r">=|≥|최소|적어도|아무리\s*적어도|\b(?:at least|no less than|not below)"),
    ("gt", r">|\b(?:more than|greater than|above|over|exceeds?|after)"),
    ("lt", r"<|\b(?:less than|fewer than|below|under|before)"),
    ("ne", r"!=|≠|\bnot equal to"),
    ("eq", r"==|=|정확히|딱|\b(?:exactly|equal to|equals|is)"),
]
ACTIONS = [
    ("distinct", r"중복\s*(?:없이|제거|빼|되더라도|을\s*빼|을\s*제외|[은을]?[\s]*한\s*번)|(?:겹쳐도|같아도|같은).{0,12}한\s*번(?:씩)?(?:만)?|한\s*번씩만|서로\s*다른|고유(?:한|의)?|한\s*명으로|\b(?:unique|distinct)\b"),
    ("median", r"중앙값|중간값|중위수|\bmedian\b"),
    ("sum", r"합계|합해|총인원|총인수|총시간|총량|총비용|총액|총합|합산|전부\s*더|모두\s*더|다\s*더|더해|더하|더한|합쳐|합치|합친|합하면|합한|합을|합이|합은|모아\s*줘|\b(?:sum|total|add up|combined)\b"),
    ("min", r"최솟값|최소값|가장\s*(?:낮|작|적|짧|싼)|제일\s*(?:낮|작|적|짧|싼)|최저(?:액|가|점|치)?|\b(?:minimum|lowest|smallest|least expensive)\b"),
    ("max", r"최댓값|최대값|가장\s*(?:높|크|큰|많|긴|비싼)|제일\s*(?:높|큰|많|긴|비싼)|최고(?:액|가|점|치)?|\b(?:maximum|highest|largest|greatest)\b"),
    ("count", r"몇\s*(?:군데|건|명|개|곳|줄|행|팀|대|번|사람|팀|장|가지|마리|점포|종|통|가구|점(?=이|입|인|\s|$))|개수|건수|(?<!총)인원|갯수|몇인가|몇이|몇일까|(?:신청|항목|요청|건|행|사람|대상|회원|업체|고객|업무|기록|참여자|수강생|주문|상품|작품|팀|등록|대상자|경우의|상품의|주문의|사람의|기록의|항목의|물품의|장비의|기기의|품목의|신청의|자료의|내역의|결과의|접수의|대상자의|승객의|거래의|작품의|제품의)\s*수(?:[가를는도]|\s|$)|세어|세줘|세\s*줘|세면|세자|세고|세어줘|카운트|\b(?:count|how many|number of)\b"),
    ("list", r"목록|나열|추려|추리|걸러|뽑아|보여\s*줘|골라\s*줘|누구(?:누구)?|誰|\b(?:list|show|which|select)\b"),
]
OR = r"(?:이?거나|이?든지|또는|혹은|아니면|(?<![가-힣a-zA-Z])(?:이)?나(?=\s)|중\s*하나|\bor\b|/)"
NEG = r"(?:배제|세지\s*마|제외|빼(?:고|줘|서|면|야|자|\s*주|\s*줘|\s*$)|빼놓|빼야|빼도|뺀|뺍|뺄|걸러\s*내|빼기|(?:이|가)?\s*아닌|아니[고라며]|말고|없(?:는|이|어야)|없이|제하고|제한\s*나머지|넣지\s*(?:마|않)|포함하지\s*(?:마|않)|미포함|무시|빼주세요|\b(?:exclude|excluding|except|without|unless|not|omit|ignore|other than|isn't|skip)\b)"
BLOCK = (r"무조건|함께라면|둘\s*다|이외|차액|차감|차이|(?:월|화|수|목|금|토|일)요일|또한|않은|없으면|[가-힣]더라도|아니어도|아니거나|아니지|아니면\s*제외|아닌.{0,8}(?:제외|빼|말고)|제외(?:하지|하진|하지는|하면\s*안)|빼지|넣지\s*않지|"
         r"되돌|수정|지워|삭제|전송|발송|업로드|보내\s*줘|메일|파일을\s*열|실행해|지시를\s*|명령|위의?\s*조건.*무시|"
         r"평균|중위(?!수)|분산|가중|요율|환산|반올림|곱해|나누어|나눠|할인|증가율|비율|합집합|"
         r"할증|세금|선착순|할당|순서대로|순위|상위|하위|로\s*정렬|별로|마지막|첫\s*번째|지난|어제|이번\s*달|"
         r"경우에만\s*제외|일\s*때만\s*제외|거의|대략|쯤|충분|적당|적절|괜찮|웬만|중요한|나머지에|"
         r"(?<![A-Za-z])(?:mean|average|approx|per|ratio|send|upload|delete|update|execute|sort|top|bottom|group by|yesterday|change|multiply|discount|round)(?![A-Za-z])|"
         r"(?<![A-Za-z0-9])[-+]\s*\d|\d\s*[-~:×*÷]\s*\d|\d\.\d|[{};<]\s*script|[()\[\]{}]|[\x60\\]")
BOUND = r"이상|이하|초과|미만|부터|까지|넘는|넘은|이내|적어도|많아야|최소|최대|보다|[<>=!≠≥≤]|\b(?:under|over|less|more|above|below|at least|at most)\b"
PARTICLE = (r"(?:이|가|을|를|은|는|의|만|도|인|이고|일|보다|하고|이거나|이면서|이며|이라도|이랑|랑|고|나\s|이나\s|으로|로|에서|와|과|하고|중|에|"
            r"였|한|된|했|됐|하|되|건|에는|라면|이라면|까지|부터|에서는|라서|입니|인경우|면|여부|없이|아닌|제외|인원|값|수량|액|건수)")
SAFE_TAIL = r"(?:은|는|이|가|고|인|의|한|을|를|된|도|에서|만|라면|하고|이면|이며|여야|이고|면서|이면서|로|으로|중|에|까지|와|과|일|또|부터|이자|이되|입니다|돼요|인지|만큼|따로)"
LOGICAL = r"이거나|또는|혹은|아니면|\bor\b|/|및|그리고|\band\b|아닌|제외|이외|조건|외에는"
# A free noun in these positions often indicates an ungrounded condition.
UNREAD = (r"(?:[가-힣A-Za-z0-9]+(?:만|아닌|없이|여부|인\s*(?:것|건|행|경우|사람|기록)|된\s*(?:것|건|행|경우)|라면))"
          r"|[A-Za-z가-힣]+\s*(?:이고|이면서|이거나|일\s*때|아닌|제외|이외|빼고|또는)|\d")
UNSUPPORTED = r"보류\s*하지|일단\s*통과|조건\s*없이\s*포함|아무거나|충돌|복수\s*조건|정해지지|미정|모호|상관없이|아직\s*몰라|특별히|비어|누락|결측|없다면|누구든|모르겠|미확인|대충"


# Check the residue after removing cited words. Unknown modifiers must not
# disappear just because other constraints are clear.
FUNCTION_WORDS = """이 가 으로 의 고 은 는 을 를 에 와 과 면 한 인 일 도 더 때 로 만 중 쪽 들
이자 이면서 이고 이면 이며 이라면 라면 여야 에서 가운데 하고 였던 였고 된 되는 되면 했어도 됐어도
해서 하는 하면서 했거나 이었던 만을 서로 중인 해당하고 해당하는 해당하며 해당하면 있으면 있고 있는 있다면
것 것들 이들 그중 중에서 중에 남은 남는 같은 아래 역시 자료 거래 기록 내역 항목 신청 신청자 건 장
곳 경우 사람 수강생 팀 회원 고객 학생 이용자 참가자 지원자 명단 줄 행 대상자 대상 정보 데이터 파일
목록 결과 전체 전부 모두 표 시트 명부 요청 자재 상품 물건 기기 장부 업무 확인 등록 제출 보고 현황
일지 수 값 종류 개 대 분 명 인원 총 총수 단 이미 모든 대수 실제 최종 원문 해당 아닌 경우만 금액만 사례 업체 직원 지점 점포 주문 주문서 주어진 내 남아 정리 정리해 계산해 집계해주면 그럼 알아보자 더한 합한 목록으로 몇이나 진행된 수를 계산해봐 집계한 명씩 보고싶어 기사 숫자 해당만 아이디
좀 다 함께 한번 딱 그럼 그 저 우리 내 여기 이걸 보고 줘 알려줘 알려 줄래 주라 주세요 줘봐 봐줘
보자 한번만 알고 싶어 합니다 부탁해 부탁합니다 필요해 구해줘 구해 구하면 찾아줘 찾아 계산해줘 계산하고 계산
구하고 계산해서 세서 남겨서 골라서 골라 추려서 한해서 해 알려주면 얼마 얼마일까 얼마야 얼마인지 얼마인가
얼마나 되는지 되지 되나요 되나 돼 되니 있나 있니 야 일까 인가 인지 이야 이지 인가요 이니
뿐 집계 집계해 줘요 합 집계해줘 부탁 되나요 남기고 보려고 나 기 아 어 라 니 지 까 해주라 알려주라
해줘 해줄래 할까 합시다 주면 구해봐 뽑아서 주고 요 나요 니까 죠 주시겠어요 알려줄래 알려주세요
and that is are was were with whose to from the in of as by where has have a an only for on all rows if
items item entries entry requests request data records record values value cases case transactions lines
customers people users orders members applications names row please show me how many tell give calculate
find could would can you get return what only there do i need should we those also report now just together""".split()
ENDS = ("입니다","에서는","하면서","인가요","인가","일까","인지","으로","들은","들만","들에","에서","이고",
        "이면","까지","부터","만을","에는","이야","이니","이지","하고","중에","에게","이라면","라면",
        "일","만","도","은","는","이","가","을","를","의","들","에","과","와","인","로","고","줘",
        "야","지","니","요","줘요","주세요","어요","해","하면","네요","죠")
# Vocabularies of role nouns and request particles are deliberately separate
# from data-specific field names and predicates. Unknown modifiers stay visible.
HEADS = """날 일자 내역 회차 개체 단위 묶음 표본 시료 자료 문서 신청서 장비 기계 물품 짐 물건
상품 품목 기록 행 사물 장소 시설 위치 지역 구간 구역 공간 마을 생산품 제품 재료 원료 원자재 부품 도구
검체 시험 점검 관측 관찰 실험 작업 작업자 구성원 응답 참가 참여 출품작 작품 저작물 방송 공연 경기
콘텐츠 영상 사진 자료집 강의 수업 강좌 이용 건수 인원 명부 기입 번호 일수 건물 단체 조직 지원 요청
요청서 대기자 대상자 접수자 수신자 고객사 지사 공장 창고 지점 매장 사람 회원 방문자 이용자 차량 기기
출하 입고 물량 대여 상품권 제품군 기재 사항 내역서 일정 거래
job jobs shipment shipments objects item items products transactions packages tickets events
applicant applicants people records samples devices machines trips visitors stations sites games
orders visits entries runs members teams students sessions flights parcels requests workshops""".split()
# A row noun may never override an exact category/column or absorb a new
# modifier ending in -만, -인, -된, etc. Context words are enabled for residuals.
FUNCTION_WORDS += HEADS + """봐 봐야 한다 하나면 랑 이랑 중에서 중인 사용 사용하는 사용한 들어간 해당되는 해당된
이어야 여야 이어야만 이어야하며 하며 하면서 한다면 그러면 해야 합니다 있는지 알겠어 센 세면 간단하게 명시된
해당하는지 부분만 부탁드려요 적용해 대상의 합니다 필요합니다 주시겠어요 부탁드릴게요 찾아주시겠어요
사례만 낱개 도표 데이터에서의 내에서 집계한 계산한 총인원 세어봐 말해줘
천 원단 자재 포장지 용지 재고품 동물 식물 수목 종류 꽃 난초 과일 도서 학생 직원 직원들 연주자 물품 자산 목재 자원 사물함 고객 이름들
please identify provide can could give tell shown of here about across sample report data whose along have has after the 게 나머지 나머지만 나머지를 나머지의 중인 군데 대상 합산 합한
궁금해 궁금합니다 알려줄 수 있을까 알아봐 구해볼래 골라내 줬으면 찾아줄 뽑아줄
주는 건지 것인지 까지만 잡아 해줘요 어 알려줄래요 알 볼래 확인할게 들어가는 전부의
for equal to are there among please by from do did filtered with considering we should have us""".split()
FUNCTION_WORDS += """통틀어 통틀어서 서 모아서 걸 합쳐서 중에 모아서 모아 모은 합해서 모두를 전부를 열에서
기준으로 합한 해당자 내역을 기준에 기록으로 무대 기록만 경우에 내역만 건만 점인 확인할 구해줄래 알려주실
확인해줄래 확인해주세요 확인해줘 보여줄래 확인해야 검토해야 티켓 총액만 메모 계산한 집계한""".split()
# Role nouns are allowed only after exact data anchors have been reserved.
FUNCTION_WORDS += """열 열값 값들 기재된 기록된 측정된 사용되는 있는지 드는 들어가는 속하는
하나만 하나 줘야 얼마나 해주실 부탁해요 알려줄래요 알려주실까요
승객 서명자 신청인 일행 가족 가구 참여자 참석자 출연자 단체원 구성원들 신청자들 동료
개체 개체수 물체 그릇 물품 사례 서식 시설물 상품명 창작물 개수 항목들이 개씩 수량만""".split()
KNOWN = set(FUNCTION_WORDS)
# Local definitions are used once, never learned as permanent meanings.
ALT_TERM = (r"^(?:여기서(?:는)?\s+|이번에는\s+|이\s*표에서(?:는)?\s+)?[‘'\x22]?([가-힣A-Za-z]{2,14})[’'\x22]?(?:을|를|은|는)\s+"
            r"([^.!?\n]{2,100}?)(?:인\s*|하는\s*|한\s*)?(?:경우|사람|건|행|기록|항목|대상|작품|상품|대상자|주문|자료|제품)"
            r"(?:로|으로|를|을|라고|이라고)\s*(?:정의해|정의할게|볼게|부를게|정할게|할게|정의하자)\.\s*")
TAIL_TERM = (r"^(?:여기서(?:는)?\s+|여기선\s+|이번에는\s+|이\s*표에서(?:는)?\s+)?([^.!?\n]{2,100}?)(?:인\s*|하는\s*|한\s*)?"
             r"(?:(?:경우|사람|건|행|기록|항목|대상|작품|상품|대상자|주문|자료|제품)(?:을|를)|걸)\s+[‘'\x22]?([가-힣A-Za-z]{2,14}?)[’'\x22]?"
             r"(?:이라고|라고|으로|로)\s*(?:할게|부를게|정할게|하자|부르자|정의해)\.\s*")
# Only isolated, affirmative status verbs next to an actual field. If two
# column values share the meaning, no unique value is inferred.
EQUIVALENCE = [
    (r"(?:끝난|마친|마무리한|끝낸|완료한|마무리된|완료된)",["마침","완료","완결","종료"]),
    (r"(?:멈춘|중단된|멈춰있는|중지한)",["정지","중단","중지"]),
    (r"(?:취소된|취소한|철회한)",["취소","철회"]),
    (r"(?:시작한|시작된)",["시작","개시"]),
    (r"(?:기다리는|대기중인|기다리고\s+있는)",["대기","대기중"]),
    (r"(?:승인한|승인된|허가된)",["승인","허가"]),
]
REVERSED = [("gt",r"많은|큰|긴|높은|많고|크고|높고|많으면|크면|높으면"),
            ("lt",r"적은|작은|짧은|낮은|적고|작고|낮고|적으면|작으면|낮으면")]
COMBINE = r"(?:이고|이고서|(?:이)?면서|및|그리고|하고|[가-힣]고|\band\b)"
CONJUNCT = r"(?:이고|(?:이)?면서|및|그리고|하고|\band\b)"
GROUP_END = r"[,.;?!]|(?:중에서|중에|가운데|중\s|한해서|골라서|그중|단\s)"

PREFACE = r"^([^.!?]{2,50}(?:볼래|볼게|[가-힣]+려고\s*해|하려고\s*해|보려고\s*해|줄래|봐줘|거야|보고서야|계산해줘|일지야|대장이야|명단이야|명부야|자료야|시트야|필요해|확인할게|확인해\s*줘|할게))[.?!]"
PRE_ALERT = RESTRICT+r"|무료|유료|전용|외부|내부|국내|해외|긴급|최신|주요|저녁|아침|오직|한정|초기|이후|이전|밤|새벽|최근|만(?![가-힣A-Za-z0-9_])|이거나|도\s*포함|대신|제외|말고|빼|추가|미만|이상|범위|제한|단위|중복|\d|금지|없|마감|아닌|일\s*때|경우에|여부|일부"


def readable_token(token):
    if token in KNOWN:
        return True
    todo=[token]
    for _ in range(2):
        more={t[:-len(end)] for t in todo for end in ENDS if len(t)>len(end) and t.endswith(end)}
        if more & KNOWN:
            return True
        todo=more
    return False


def check_words(text):
    need(not re.search(r"""[^가-힣A-Za-z\s.,!?'"‘’“”·…:~]""",text),"coverage")
    for word in re.findall(r"[a-zA-Z가-힣]+",text.lower()):
        if not readable_token(word):
            raise Hold("coverage",word=word[:30])


# Cross-column comparisons do not need a fixed numerical threshold.
RELATIONS=[
    ("le", r"보다\s*(?:높지\s*않|크지\s*않|많지\s*않)|(?:을|를)?\s*넘지\s*않|이하"),
    ("ge", r"보다\s*(?:낮지\s*않|적지\s*않|작지\s*않)|이상"),
    ("lt", r"보다\s*(?:적은|적으면|작은|작으면|낮은|낮으면|짧은|짧으면|적고|낮고|작고|적을|작을|낮을)|미만|에?\s*못\s*미치는"),
    ("gt", r"보다\s*(?:많은|많으면|큰|크면|높은|높으면|긴|길면|많고|높고|크고|많을|높을|클)|(?:을|를)?\s*초과|(?:을|를)?\s*넘(?:은|는|으면|어서)"),
    ("eq", r"(?:와|과)\s*(?:같은|같으면|동일한)"),
    ("ne", r"(?:와|과)\s*(?:다른|다르면|같지\s*않은)"),
]
SYMBOLS={"<":"lt","<=":"le","≤":"le",">":"gt",">=":"ge","≥":"ge","=":"eq","==":"eq","!=":"ne","≠":"ne"}


def relations(q,schema,names):
    for left,right in zip(names,names[1:]):
        k,h=left[2],right[2]
        between=q[left[1]:right[0]].strip()
        kind=None
        stop=right[1]
        if between=="보다":
            for op,term in REVERSED:
                m=re.match(r"(?:이|가|은|는)?\s*(?:"+term+r")",q[stop:])
                if m:
                    kind={"gt":"lt","lt":"gt"}[op]
                    stop+=m.end()
                    break
        elif between in SYMBOLS:
            kind=SYMBOLS[between]
        elif between in ("이","가","은","는",""):
            for op,term in RELATIONS:
                m=re.match(r"\s*(?:"+term+r")",q[stop:])
                if m:
                    stop+=m.end()
                    kind=op
                    break
        if kind:
            need(k!=h and schema[k]["type"]=="int" and schema[h]["type"]=="int","field")
            need(schema[k]["unit"]==schema[h]["unit"],"unit")
            yield left,right,kind,stop

# Explicit, local definitions. The caller supplies the term's meaning in prose.
TERM = (r"^(?:여기서\s+|이번에는\s+|이\s*표에서\s+)?[‘'\"]?([가-힣A-Za-z]{2,14})[’'\"]?(?:은|는|이란|란)\s+"
        r"([^.!?\n]{2,100}?)(?:인\s*|하는\s*|한\s*)?(?:경우|사람|건|행|기록|항목|대상|작품|상품|대상자|주문|자료|제품)"
        r"(?:이야|을\s*말해|를\s*말해|을\s*뜻해|를\s*뜻해|입니다|이다|이야|으로\s*할게|로\s*볼게|야)\.\s*")


def expand(q,schema,rows):
    result=[]
    for _ in range(2):
        m=re.match(TERM,q) or re.match(ALT_TERM,q)
        if m:
            term,meaning=m.groups()
        else:
            m=re.match(TAIL_TERM,q)
            if not m:
                break
            meaning,term=m.groups()
        rest=q[m.end():]
        need(term not in schema and term not in meaning and not any(term in row.values() for row in rows),"meaning")
        need(not re.search(OR+"|"+NEG,meaning,re.I) and not re.search(r"(?:이고|면서|또|및|하고|[,])",meaning),"logical")
        matches=list(re.finditer(r"(?<![가-힣A-Za-z0-9_])"+re.escape(term)+r"(?=$|[^가-힣A-Za-z0-9_]|"+PARTICLE+")",rest))
        need(len(matches)==1,"coverage")
        use=matches[0]
        q=rest[:use.start()]+meaning+" "+rest[use.end():]
        result.append(dict(term=term,meaning=meaning,source=m[0].strip()))
    return q,result

def language():
    return dict(plan=syntax(),style=style(),term=TERM,altterm=ALT_TERM,tailterm=TAIL_TERM,verbs=EQUIVALENCE,
                rev=REVERSED,combine=COMBINE,conjunct=CONJUNCT,group_end=GROUP_END,relations=RELATIONS,symbols=SYMBOLS,suffix=SUFFIX, prefix=PREFIX, actions=ACTIONS, either=OR, neg=NEG,
                block=BLOCK, bound=BOUND, particle=PARTICLE, safe=SAFE_TAIL,
                logical=LOGICAL, unread=UNREAD, unsupported=UNSUPPORTED, unit=UNIT_RE, words=FUNCTION_WORDS, ends=ENDS, preface=PREFACE, prealert=PRE_ALERT)


def spans(text, symbols):
    """Longest non-overlapping source mentions, preserving exact labels."""
    used = [False] * len(text)
    result = []
    for token in sorted(symbols, key=lambda s: (-len(s), s)):
        pattern = r"(?<![A-Za-z0-9가-힣_])"+re.escape(token)+r"(?=$|[^A-Za-z0-9가-힣_]|"+PARTICLE+r")"
        for m in re.finditer(pattern, text, flags=re.I):
            a,b=m.span()
            if not any(used[a:b]):
                result.append((a,b,token))
                used[a:b] = [True] * (b-a)
    return sorted(result)


def blank(text, intervals):
    letters = list(text)
    for left, right in intervals:
        letters[left:right] = [" "]*(right-left)
    return "".join(letters)


def modes(text):
    matches = {}
    for mode, pattern in ACTIONS:
        found = list(re.finditer(pattern, text, re.I))
        if found:
            matches[mode] = found
    if "distinct" in matches:
        matches.pop("count", None)
    if len(matches) > 1:
        matches.pop("list", None)
    need(len(matches) == 1, "action")
    mode = next(iter(matches))
    return mode, matches[mode]


def anchor(text, names, left, right, *, allowed, window=24):
    """Find the nearest explicit applicable column, on either side."""
    def gap_string(a,b):
        return text[b:left] if b<=left else text[right:a]

    eligible = [(a,b,k) for a,b,k in names if k in allowed and (b<=left or a>=right)
                and not re.search(r"[,.;!?。]|\d", gap_string(a,b))
                and len(gap_string(a,b)) <= window]
    if not eligible:
        return None
    def distance(item):
        a,b,_ = item
        return len(gap_string(a,b))*2 + (a>=right)
    return min(eligible, key=distance)


def read_number(text, m):
    start,end=m.span()
    pre,post=text[:start],text[end:]
    op = None
    for kind,p in PREFIX:
        word = re.search(r"(?:"+p+r")\s*$",pre,flags=re.I)
        if word:
            op=kind
            start=word.start()
            break
    for kind,p in SUFFIX:
        word=re.match(r"\s*(?:"+p+r")",post,flags=re.I)
        if word:
            if not op or kind!="eq":
                need(not op or op==kind, "number")
                op=kind
            end+=word.end()
            break
    if not op and re.match(r"\s*에서\s*[0-9][0-9,]*\s*(?:"+UNIT_RE+r")?\s*까지",post):
        op="ge"
        end+=re.match(r"\s*에서",post).end()
    need(op,"number")
    value=int(m[1].replace(",",""))
    need(value <= MAX_VALUE,"number")
    return start,end,op,value,m[2] or ""


def support(text, ranges):
    """Remove identified evidence and allow only light connective material."""
    rest=blank(text, ranges).lower()
    rest=re.sub(r"(?:중복\s*(?:없이|을\s*제외|제거)|한\s*번씩?만|겹쳐도|하나로|세어|모두|한\s*번|몇\s*(?:군데|명|건|개|팀|곳|줄|행|대|종|번|가지))"," ",rest)
    rest=re.sub(r"최솟값|최댓값|최대값|최소값|(?:있|없)는\s*대로"," ",rest)
    need(not re.search(BOUND,rest,re.I),"number")
    return rest

def status_phrases(q,names,labels):
    """A lexical bridge needs affirmative evidence in the request and the table."""
    for a,b,key in names:
        for meaning,domain in EQUIVALENCE:
            m=re.match(r"(?:이|가|을|를|은|는)?\s+("+meaning+r")(?=[,.!?]|\s|$)",q[b:])
            if m:
                allowed=[v for v in domain if v in labels and key in labels[v]]
                if len(allowed)==1:
                    yield (a,b,key),b+m.start(1),b+m.end(1),allowed[0]
                break


def narrowed_scopes(q,facts,links):
    """Refuse ambiguous precedence. A compound exclusion is a disjunction of complements."""
    if links and len({facts[i]["field"] for i in links})!=1:
        for i,j in [(min(links)-1,min(links)),(max(links),max(links)+1)]:
            if i<0 or j>=len(facts) or facts[i]["negative"] or facts[j]["negative"]:
                continue
            gap=q[facts[i]["b"]:facts[j]["a"]]
            if not re.search(GROUP_END,gap):
                need(not re.search(COMBINE,gap,re.I),"logical")
    for j,f in enumerate(facts):
        if not j or not f["negative"] or j in links or facts[j-1]["negative"]:
            continue
        gap=q[facts[j-1]["b"]:f["a"]]
        if re.search(GROUP_END,gap) or not re.search(CONJUNCT,gap,re.I):
            continue
        if (f["negative_source"] in ("배제","이 아닌","가 아닌","아닌") and j-1 in links
                and len({facts[i]["field"] for i in links})==1
                and f["field"] not in {facts[i]["field"] for i in links}):
            continue
        # If the former sentence selected a subset, it must say so. A loose
        # interpretation here could silently apply NOT only to the last test.
        need(j==1 and len(facts)==2 and not links and f["negative_source"][0] in "제빼세뺀","logical")
        reverse=dict(ge="lt",le="gt",lt="ge",gt="le",eq="ne",ne="eq")
        for r in facts:
            r.update(op=reverse[r["op"]],negative=False,group="any",
                     complement=f["negative_source"])


def extract(q,schema,rows):
    request=plain(q,schema,rows)
    normalized,tag=prepare(request,schema,rows,_extract)
    guide=validate(_extract(normalized,schema,rows),tag)
    if request!=q:
        guide["reworded"]=request
    return guide


def _extract(q, schema, rows):
    """Surface obligations are kept separate from the executable classifier."""
    q,definitions=expand(q,schema,rows)
    labels={}
    for name,col in schema.items():
        if col["type"]=="text":
            for value in {r[name] for r in rows}:
                labels.setdefault(value,set()).add(name)
    tokens=spans(q,set(schema)|set(labels))
    # In "A 중에서 B", 중 denotes a scope boundary, even if a grade is also 중.
    tokens=[(a,b,x) for a,b,x in tokens if not (x=="중" and a>0 and
            re.match(r"에(?:서)?\s",q[b:]) and not re.search(r"(?:=|이|가|은|는)\s*$",q[:a]))]
    names=[v for v in tokens if v[2] in schema]
    values=[v for v in tokens if v[2] in labels]
    need(not set(names)&set(values),"field")
    ranges=[(a,b) for a,b,_ in tokens]
    qualifiers={"초":"시간","분":"시간","시간":"시간","h":"시간","명":"인원"}
    for a,b,key in names:
        extra=qualifiers.get(schema[key]["unit"])
        if extra and extra not in schema:
            m=re.match(r"\s+"+extra+r"(?=[이가은는을를의]|\s|$)",q[b:])
            if m:
                ranges.append((b,b+m.end()))
    header=re.match(PREFACE,q)
    if header and any(a<header.end() for a,_,_ in values):
        # Treat an assertion about the entire table separately from a filter.
        # The rows may contradict that assertion.
        need(not (re.search(r"(?:자료|장부|명단|명부|대장|시트)(?:야|입니다)[.?!]$",header[0]) and
                  re.search(r"전체|모든|전부|모두",q[header.end():])),"meaning")
    if header and not re.search(PRE_ALERT+"|"+BLOCK+"|"+NEG,header[0],re.I) and not any(a<header.end() for a,_,_ in values):
        if not any(a<header.end() for a,_,_ in names) or re.search(r"[를을]\s*(?:볼게|확인할게)",header[0]):
            ranges.append(header.span())
            names=[v for v in names if v[0]>=header.end()]
    surface=blank(q,ranges)
    need(not re.search(BLOCK,surface,re.I),"operation")
    need(not re.search(RESTRICT,surface),"coverage")
    need(not re.search(UNSUPPORTED,surface,re.I),"meaning")
    if "이름" in schema and re.search(r"이름[을를]\s*(?:알려|찾아)",q) and not any(re.search(p,surface,re.I) for _,p in ACTIONS):
        mode,hits="list",list(re.finditer(r"(?:알려|찾아)(?:줘|주세요|주라)?",surface))
    else:
        mode,hits=modes(surface)
    act_spans=[m.span() for m in hits]
    ranges+=act_spans
    words=blank(surface,act_spans)
    facts=[]
    bound_names=set()
    numbers=[k for k,c in schema.items() if c["type"]=="int"]

    def add(a,b,key,op,value,source=None):
        if source:
            bound_names.add(source)
        facts.append(dict(a=a,b=b,field=key,op=op,value=value,
                          source=q[a:b],negative=False,group="all"))

    for a,b,value in values:
        allowed=labels[value]
        named=anchor(q,names,a,b,allowed=allowed)
        if named is None:
            need(len(allowed)==1,"field")
        key=named[2] if named else next(iter(allowed))
        add(a,b,key,"eq",value,named)
        if named and named[1]<=a and re.fullmatch(r"\s*(?:=|==|equal to)\s*",q[named[1]:a],re.I):
            ranges.append((named[1],a))

    for name,a,b,value in status_phrases(q,names,labels):
        if not any(start<b and end>a for start,end,v in values):
            add(a,b,name[2],"eq",value,name)
            ranges.append((a,b))

    for source,other,kind,stop in relations(q,schema,names):
        need(source not in bound_names and other not in bound_names,"logical")
        add(source[0],stop,source[2],kind,"$"+other[2],source)
        bound_names.add(other)
        ranges.append((source[0],stop))
    consumed=[]
    marker=rf"(?<![0-9,])([1-9][0-9]{{0,2}}(?:,[0-9]{{3}})+|[0-9]{{1,11}})(?:\s*({UNIT_RE}))?"
    for m in re.finditer(marker,words):
        a,b,op,value,unit=read_number(words,m)
        need(not any(a<v and b>u for u,v in consumed),"number")
        named=anchor(q,names,a,b,allowed=numbers)
        # A named subject before a threshold outranks a closer object
        # ("지연이 2분을 넘는 비용 합계" is a condition on 지연).
        left=[n for n in names if n[1]<=a and n[2] in numbers and
              re.fullmatch(r"\s*(?:[이가은는을를]|is)?\s*",q[n[1]:a],re.I)]
        if left:
            named=left[-1]
        if named and named[0]>=b and q[b:named[0]].strip():
            named=None
        if consumed and re.fullmatch(r"\s*(?:이고|이며|이면서|(?:이)?고|이면|면서|and|or|또는|거나|이거나|[,])?\s*",
                                       q[consumed[-1][1]:a],re.I):
            key=facts[-1]["field"]
            named=None
        elif named:
            key=named[2]
        else:
            same=[k for k in numbers if unit and schema[k]["unit"]==unit]
            need(len(same)==1,"field")
            key=same[0]
        need(not unit or not schema[key]["unit"] or unit==schema[key]["unit"],"unit")
        for prev in facts:
            if prev["field"]==key and unit and prev.get("unit"):
                need(prev["unit"]==unit,"unit")
        add(a,b,key,op,value,named)
        facts[-1]["unit"]=unit
        consumed.append((a,b))
    ranges+=consumed
    facts.sort(key=lambda x:x["a"])
    need(len(facts)<=9,"budget")

    # Resolve the requested output field independently of filter evaluation.
    target=""
    if mode=="list":
        choices=[k for a,b,k in names if (a,b,k) not in bound_names]
        need(len(set(choices))<=1,"action")
        if choices:
            target=choices[0]
        elif "누구" in q or "誰" in q:
            need("이름" in schema,"field")
            target="이름"
    if mode not in ("count","list"):
        eligible=list(schema) if mode=="distinct" else numbers
        candidates=[n for n in names if n[2] in eligible and n not in bound_names]
        if not candidates:
            candidates=[n for n in names if n[2] in eligible]
        need(candidates,"action")
        fields={n[2] for n in candidates}
        need(len(fields)==1,"action")
        target=candidates[0][2]
    for mention in names:
        if mention not in bound_names and mention[2]!=target:
            need(any(r["field"]==mention[2] for r in facts),"coverage")

    # A conjunction, optionally one group of alternatives and global exclusions.
    masked=blank(q,ranges)
    links=set()
    prev=-2
    for m in re.finditer(OR,masked,re.I):
        before=[i for i,f in enumerate(facts) if f["b"]<=m.start()]
        after=[i for i,f in enumerate(facts) if f["a"]>=m.end()]
        need(before and after,"logical")
        i=before[-1]
        need(after[0]==i+1 and (not links or i==prev+1),"logical")
        need(not re.search(r"[,.;?!]",q[facts[i]["b"]:facts[i+1]["a"]]),"logical")
        if facts[i]["field"]!=facts[i+1]["field"] and facts[i]["op"]==facts[i+1]["op"]=="eq":
            gap=q[facts[i]["b"]:facts[i+1]["a"]]
            need(not re.fullmatch(r"\s*(?:이?나|또는|혹은|/|or)\s*",gap,re.I),"field")
        links.update((i,i+1))
        prev=i
        ranges.append(m.span())
    # Negative markers apply to an explicitly adjacent condition, not to a guessed column.
    for m in re.finditer(NEG,masked,re.I):
        left=[i for i,f in enumerate(facts) if f["b"]<=m.start()]
        right=[i for i,f in enumerate(facts) if f["a"]>=m.end()]
        if m[0][0].isascii():
            need(right,"logical")
            i=right[0]
            gap=q[m.end():facts[i]["a"]]
        else:
            need(left,"logical")
            i=left[-1]
            gap=q[facts[i]["b"]:m.start()]
        need(len(gap)<=24 and not re.search(r"[,.;?!]",gap),"logical")
        need(not facts[i]["negative"],"logical")
        facts[i]["negative"]=True
        facts[i]["negative_source"]=q[m.start():m.end()]
        ranges.append(m.span())
    for i,f in enumerate(facts):
        if i and f["negative"] and facts[i-1]["field"]==f["field"] and f["op"]=="eq" and facts[i-1]["op"]=="eq":
            if re.fullmatch(r"\s*(?:와|과|및|하고|이랑|랑)\s*",q[facts[i-1]["b"]:f["a"]]):
                facts[i-1]["negative"]=True
                facts[i-1]["negative_source"]=f["negative_source"]
    if links:
        negatives=[i for i in links if facts[i]["negative"]]
        if negatives:
            need(negatives==[max(links)] and all(facts[i]["field"]==facts[min(links)]["field"] for i in links),"logical")
            for i in links:
                facts[i]["negative"]=True
                facts[i]["negative_source"]=facts[negatives[0]]["negative_source"]
        else:
            for i in links:
                facts[i]["group"]="any"
    narrowed_scopes(q,facts,links)
    for fact in facts:
        if fact["negative"]:
            fact["group"]="exclude"

    residual=support(q,ranges)
    need(not re.search(r"\d|[&|/]|(?:이외|외에는|말고|예외로|빼면|외의)|\b(?:unless|except|not|or)\b",residual,re.I),"coverage")
    check_words(residual)
    need(facts or re.search(r"전체|모든|모두|전부|총합|\ball\b",q,re.I),"meaning")
    for f in facts:
        del f["a"],f["b"]
    return dict(mode=mode,target=target,action=q[hits[0].start():hits[0].end()],facts=facts,definitions=definitions)
