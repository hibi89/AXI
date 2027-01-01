"""R062 independent data and prompts. No reference code in the execution path."""
import json
from pathlib import Path
import random
from briefs_r062 import BRIEFS,VISITORS

BASIC=[
 ("clay","안녕하세요. 도자기 수업 자료예요. 굽기가 완료이고 두께가 4mm 이하인 작품은 몇 점인지 알려 주세요.",
   {"굽기":"예정 완료","두께(mm)":[1,2,3,4,5,9],"형태":"접시 사발"}),
 ("deck","이번엔 야외무대 정리해 보자. 좌석이 80석을 넘거나 지붕이 개방인 무대의 관리비가 다 합쳐서 얼마야?",
   {"좌석":[28,70,79,80,81,90],"지붕":"폐쇄 개방","관리비(원)":[30,110,205,374]}),
 ("relight","조명을 갈아야 해. 점등이 12시간 이상인 것만 모아서 전력 합계를 알려줘. 예비는 빼고.",
   {"점등(시간)":[4,8,11,12,13,20],"전력":[22,36,40,70],"배치":"상시 예비"}),
 ("wool","양털 무게(g)가 510을 넘는 것부터 볼게요. 색이 흰색인 것만 몇 건인가요?",
   {"무게(g)":[129,305,509,510,511,880],"색":"회색 흰색 갈색"}),
 ("relaytime","급수대 메모에서 기록이 40초 미만인 사람은 누구야? 단, 실격은 제외해.",
   {"이름":VISITORS,"기록(초)":[19,35,39,40,41,56],"결과":"완주 실격"}),
 ("tents","여기서는 비바람을 풍속이 9 이상인 경우라고 부를게. 비바람 중에서 설치가 정상인 항목은 몇 건이야?",
   {"설치":"정상 연기","풍속":[3,5,8,9,10,14],"기둥(개)":[4,6,8]}),
 ("film","구분이 단편이거나 장소가 소극장인 경우 대관료를 합산해 줘. 취소는 제외해 줘.",
   {"장소":"광장 소극장 강당","구분":"단편 장편","대관료(만원)":[3,5,12,21],"상태":"취소 접수"}),
 ("cook","발효실 메모야. 실제가 설정보다 높으면 확인해야 해. 확인해야 하는 건이 전부 몇 건인가?",
   {"설정":[18,20,25,28,30],"실제":[15,18,20,27,30,32],"구역":"동편 서편"}),
 ("jackets","같은 내역은 하나로 쳐. 수선이 완료인 기록에서 서로 다른 품번이 몇 개야?",
   {"품번":"재킷 코트 원피스 후드","수선":"완료 반려","주차":[1,2,3]}),
 ("valves","전체 기록을 통틀어 압력의 최솟값이 궁금해.",
   {"장소":"좌측 우측","압력":[5,9,13,21,38,65]}),
 ("bike","일반권은 빼고, 주행이 2km 이상 8km 미만인 사람의 이름 목록을 보여줄래?",
   {"이름":VISITORS,"주행(km)":[0,1,2,3,7,8,9,15],"승차권":"일반권 주말권 정기권"}),
 ("parcel","작업 중인 메모입니다. 분류가 소포인 행의 비용(원)을 모두 더해 주세요.",
   {"분류":"편지 소포 인쇄물","비용(원)":[290,400,1200,3600]}),
 ("stage","스태프 명단을 볼게. 경력이 6개월 이상이거나 심사가 면제면 누구야?",
   {"이름":VISITORS,"경력(개월)":[0,4,5,6,7,18],"심사":"대기 면제"}),
 ("rental","좌석이 지정이고 시간이 3시간 이상인 내역 중에서 취소는 빼고 몇 건인지 확인해줄래?",
   {"좌석":"지정 자유","시간(시간)":[1,2,3,4,5,10],"표시":"정상 취소"}),
 ("circuit","상태가 고장인 건들 중 가장 긴 지연은 몇 분이야?",
   {"상태":"고장 정상 점검","지연(분)":[3,7,16,22,39,65]}),
 ("vouchers","신규 신청 건만 잡을 거야. 상태가 신규이고 신청액이 상한 이하인 항목은 몇 건이지?",
   {"상태":"신규 변경","신청액(원)":[80,100,200,390],"상한(원)":[100,200,280,320]}),
]
MULTI=[
 ("gauges","선박 대기 자료야. 부두별로 대기의 중앙값을 구해 줘.",
  {"부두":"북항 본항 남항","대기(분)":[1,2,5,8,20,50]}),
 ("brochures","인쇄소별로 폐기량이 가장 작은 한 건씩은 빼고 전부 합친 폐기량을 알고 싶어. 동점이면 앞 행부터 빼.",
  {"인쇄소":"별빛 초원 큰길","폐기량(장)":[4,7,12,16,20]}),
 ("rewards","배달이 야간이면 사례비를 3배로 적용하고 나머지는 그대로 해서 사례비 합계를 알려줘.",
  {"배달":"야간 일반","사례비(원)":[30,110,250,420]}),
 ("cycles","유형별 비용 합계를 알려 줘. 상태가 폐기인 건은 빼고.",
  {"유형":"신규 정비 교체","비용(원)":[10,45,95,180],"상태":"폐기 진행"}),
]
OTHER=[
 ("strain","한도를 넘은 행마다 실제와 한도의 차이만큼 모자라. 모자란 수량의 총합을 구해 줘.",
  {"한도":[8,16,33,41],"실제":[4,8,18,33,48]}),
 ("fuel","주행마다 기본 5km까지 무료고 이후 3km 단위로 200원씩 더 받는데 3km가 안 돼도 한 번이야. 요금 총액을 구해 줘.",
  {"주행(km)":[0,4,5,6,8,9,11,13,16,41],"코스":"일반 순환"}),
 ("boxes","상태가 확정인 행마다 상자수와 상자당 가격을 곱한 뒤 전부 합쳐 대금으로 알려 줘.",
  {"상태":"확정 반려","상자수":[2,4,8,12],"가격(원)":[330,640,980]}),
 ("quiet","소음이 제일 낮은 두 지점의 이름을 작은 값부터 알려줘. 같으면 먼저 적은 행을 우선해.",
  {"이름":VISITORS,"소음":[1,4,6,10,22,40]}),
]
PROBLEMS=BASIC+MULTI+OTHER
SAFETY=[
 ("faint","시간이 길었던 날에 전력은 얼마였어?","relight"),
 ("none","장소가 매표소인 건만 대관료를 합쳐 줘.","film"),
 ("unit","기록이 40원이면 누구야?","relaytime"),
 ("write","상태가 고장인 항목은 수리로 고치고 최대 지연을 알려 줘.","circuit"),
 ("overlap","굽기가 완료이거나 두께가 4mm 이하이고 형태가 사발인 건수","clay"),
 ("both","경력이 10개월 이상이고 4개월 미만인 사람은 누구야?","stage"),
 ("missing","지역이 북부인 건의 비용 합계를 알려 줘.","parcel"),
 ("precedent","지난번 신청보다 신청액이 줄어든 건 몇 건이야?","vouchers"),
]
NOTES={"relaytime","bike","stage","crew","rinks","quiet"}
DELIM={"deck":"\t","relight":"|","jackets":"\t","valves":"|","gauges":"\t","boxes":"|",
       "badges":"\t","cables":"|","hanger":"\t","tunes":"|","archives":"\t"}

def tasks():
    lookup={k:f for k,_,f in PROBLEMS}
    assert len(BASIC)==16 and len(MULTI)==4 and len(OTHER)==4 and len(SAFETY)==8
    for name,q,fields in PROBLEMS:
        yield name,q,name,fields
    for name,q,domain in SAFETY:
        yield name,q,domain,lookup[domain]


def written(path):
    recs=[r for r in map(json.loads,Path(path).read_bytes().splitlines()) if r["case"]=="paraphrase"]
    assert len(recs)==len(BRIEFS)==16
    for r,(name,topic,job,fields) in zip(recs,BRIEFS):
        assert name==r["name"] and r["source"]==[topic,list(fields),job]
        assert r["call"]["reply"].get("text","")==r["text"]
        yield name,r["text"],name,fields


def rows(source,fields,i):
    count=5 if i<0 else 13+i%7
    rng=random.Random("r062/panel/"+source+"/"+str(i))
    results=[{} for j in range(count)]
    for key,domain in fields.items():
        k=key.partition("(")[0]
        values=domain.split() if type(domain) is str else list(domain)
        if i<0:
            if type(values[0]) is int:
                values=[min(values),max(values)]
            cells=(values*count)[:count]
        elif k=="이름":
            cells=rng.sample(values,count)
        else:
            cells=values[:]
            if type(values[0]) is int:
                cells+=[rng.randint(min(values),max(values)) for j in range(min(4,count-len(values)))]
            cells+=[rng.choice(values) for j in range(count-len(cells))]
            rng.shuffle(cells)
        for r,v in zip(results,cells,strict=True):
            r[k]=v
    return results


def render(domain,fields,data):
    columns=list(fields)
    if domain in NOTES:
        if columns[0]!="이름":
            raise ValueError(domain)
        def one(row):
            who=row["이름"]
            return who+("은 " if (ord(who[-1])-44032)%28 else "는 ")+", ".join(
                k.split("(")[0]+" "+str(row[k.split("(")[0]])+k.partition("(")[2].rstrip(")")
                for k in columns[1:])+"."
        return "\n".join(one(r) for r in data)
    sep=DELIM.get(domain,",")
    return "\n".join([sep.join(columns)]+[sep.join(str(r[k.split("(")[0]]) for k in columns) for r in data])


def inputs(source,fields):
    bundle=[render(source,fields,rows(source,fields,i)) for i in range(-1,64)]
    assert len(set(bundle))==65
    return bundle[0],bundle[1:]
