"""Readings of the 28 utterances as predicates on positions. No AX ZERO imports.

The argument names below refer to positions in the specified inventory order.
One boolean per obligation, in the order written in the original message.
"""
RULES={
    "letter":("날인 봉함 접수 번역",lambda s,e,r,t:(e==3,t==r+1,s>t)),
    "pond":("폭포 다리 연못 정자",lambda w,b,p,g:(w==b+1,b>p,g==3)),
    "session":("현서 윤슬 보미 예준",lambda h,y,b,j:(b==3,y<j,h==j+1)),
    "scan":("분류 촬영 보정 등록",lambda c,s,r,u:(c<s,s<r,r+1==u)),
    "coffee":("추출 분쇄 계량 시음 예열",lambda x,g,m,t,w:(w==0,m+1==g,x>g,t==4)),
    "theatre":("개막 인사 공연 퇴장",lambda o,h,p,e:(o<h,h+1==p,p<e)),
    "relay":("번개 고래 파랑 오름",lambda l,w,b,o:(o==0,w!=3,b+1==l)),
    "print":("제본 검판 교정 식자",lambda b,p,c,s:(b>p,c+1==p,s<p,c>s)),
    "cafe":("개점 청소 정산 마감",lambda o,c,r,e:(o>c,r+1==e,r>o)),
    "fabric":("헹굼 재봉 재단 염색 탈수",lambda r,s,c,d,w:(d==0,r>d,w==r+1,c>w,s==c+1)),
    "museum":("유리 은박 도자 매듭",lambda g,f,p,k:(f==0,abs(g-f)>1,p+1==k)),
    "launch":("미리보기 색보정 송출 합성 자막",lambda p,c,b,v,s:(b==4,s==v+1,c<v,p>s)),
    "room":("환기 수거 정리 소등",lambda a,b,c,d:(a==0,abs(c-d)==1,c<d,b!=3)),
    "camera":("노출 초점 저장 구도 촬영",lambda e,f,s,r,t:(r==0,e<f,e>r,t==f+1,s==4)),
    "books":("반환 수리 진열 확인",lambda r,m,d,c:(c+1==m,d==3,c!=0)),
    "labelling":("도착 밀봉 분배 스티커 이송 수량확인",lambda a,b,c,d,e,f:(f==a+1,a==0,c<b,b+1==d,e==5)),
    "hike":("전망대 쉼터 입구 출구",lambda o,r,i,e:(r<o,r>i,o<e)),
    "stall":("접수 검사 교환 영수증",lambda a,b,c,d:(a<b,b<c,d==3)),
    "sign":("개봉 조명 설치 거치",lambda a,b,c,d:(d==0,c==d+1,c<b,b<a)),
    "parade":("샛별 파도 루비 호수 안개 숲길 하늘",lambda a,b,c,d,e,f,g:(c+1==d,a==e+1,f<e,e>b,f+1==b,a<c,g==6)),
    "colors":("다홍 주황 자주 회색",lambda a,b,c,d:(c<a,d==3)),
    "freight":("선적 기록 출항",lambda a,b,c:(c<a,a<b,b+1==c)),
    "chorus":("동쪽 남쪽 서쪽",lambda a,b,c:(c==0,b==0)),
    "pair":("접기 넣기 묶기 나누기",lambda a,b,c,d:(abs(a-b)==1,c>a)),
    "three":("봄빛 여울 새롬",lambda a,b,c:(abs(a-b)>1,abs(b-c)>1)),
    "mugs":("분해 건조 세척",lambda a,b,c:(a<b,c<b)),
    "paper":("작성 서명 보관",lambda a,b,c:(c==a+1,b==a+1)),
    "forest":("관찰 이식 측정 기록 촬영",lambda a,b,c,d,e:(a==0,c>a,d==4,e<b)),
}
