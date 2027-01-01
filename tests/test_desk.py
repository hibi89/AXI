"""Hosted integration tests with public synthetic documents. No arbitrary code execution."""
import os,sys,unittest,json,sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from axi.desk_store import Workspace
from axi.desk_engine import analyze,settlement
from axi.desk_repair import repair
from axi.task import parse
from axi.node import Container

A="def qualified(score):\n    return score > 80\n"
B="def 통과(점수):\n    return 점수 > 80\n"
Q="80 이상으로 고쳐 줘"
T="79 → 거짓\n80 → 참\n81 → 참"
ASK="거래처별로 전표 번호를 따로 세 줘"
CSV="거래처,전표,금액\n가,A,100\n가,A,100\n나,A,100\n나,B,50\n"

class DeskTest(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.root=Path(self.tmp.name)/"사본 & 업무"
        self.w=Workspace(self.root)
    def restart(self):
        self.w.close()
        self.w=Workspace(self.root)
        return self.w.resume()
    def tearDown(self):
        self.w.close()
        self.tmp.cleanup()
    def start(self,kind,q,s,**kw):
        i=self.w.enqueue(kind,q,data=s,**kw)
        self.assertEqual(self.w.run(i)["status"],"SOLVED",self.w.result(i)["summary"])
        return i
    def test_loop(self):
        path=self.root.parent/"가.py"
        body=b"\xef\xbb\xbf"+A.replace("\n","\r\n").encode()
        path.write_bytes(body)
        i=self.w.enqueue("repair",Q,path=path,tests=T)
        self.assertEqual(self.w.queue(),[i])
        self.restart()
        r=self.w.run(i)
        self.assertEqual(r["status"],"SOLVED",r["summary"])
        self.assertEqual(len(self.w.memories()),0)
        copy=self.w.apply(i)
        self.assertEqual(copy.read_bytes(),body.replace(b">",b">="))
        n=self.w.approve(i)
        self.assertEqual(self.w.approve(i),n)
        self.restart()
        j=self.start("repair","지난번처럼",B,memory=n,tests=T)
        self.assertEqual(self.w.apply(j).read_text(encoding="utf8"),B.replace(">",">="))
        self.assertTrue(self.w.result(j)["reused"])
        self.assertEqual(self.w.restore(i).read_bytes(),body)
        self.assertEqual(path.read_bytes(),body)
        self.assertTrue(self.w.export(i).exists())
        self.w.forget(n)
        with self.assertRaises(ValueError):self.w.recall(n)
    def test_protect(self):
        path=self.root.parent/"b.py"
        path.write_text(A,encoding="utf8")
        i=self.w.enqueue("repair",Q,path=path)
        self.w.run(i)
        path.write_bytes(b"# changed")
        with self.assertRaises(ValueError):self.w.apply(i)
        j=self.start("repair",Q,B)
        p=self.w.apply(j)
        p.write_bytes(b"# manual")
        with self.assertRaises(ValueError):self.w.restore(j)
        self.assertEqual(p.read_bytes(),b"# manual")
    def test_power(self):
        for stop in ("written","intent"):
            i=self.start("repair",Q,A)
            self.w.apply(i,stop)
            self.assertEqual(self.restart(),[(i,"APPLIED" if stop=="written" else "SOLVED")])
            if stop=="intent":self.w.apply(i)
            self.w.restore(i,"moved")
            self.assertEqual(self.restart(),[(i,"RESTORED")])
            self.assertEqual(self.w.path(self.w.get(i)).read_bytes(),A.encode())
    def test_repeat(self):
        i=self.start("settle",ASK,CSV)
        self.assertEqual(self.w.result(i)["info"]["value"],250)
        self.assertEqual(self.w.result(i)["info"]["count"],3)
        n=self.w.approve(i)
        self.restart()
        j=self.start("settle","지난번처럼",CSV.replace("50","77"),memory=n)
        self.assertEqual(self.w.result(j)["info"]["value"],277)
        data=json.dumps([{"vendor":"A","invoice":"0","amount":5},{"vendor":"B","invoice":"0","amount":6}])
        self.assertEqual(settlement(data,ASK)[0]["value"],11)
        for bad in (CSV+"가,A,101\n",CSV+"가,C,-30\n",CSV+"가,D\n",CSV+"가,C,10,100\n","거래처,거래처,금액\n가,가,3"):
            k=self.w.enqueue("settle",ASK,data=bad)
            self.assertEqual(self.w.run(k)["status"],"HOLD")
            self.assertNotIn("value",self.w.result(k))
    def test_deny(self):
        for src,req,t in [(A,"50 이상으로 바꾸고 서버에 보내 줘",""),(A,Q,"80 -> 거짓"),
            ("def cost(x):\n return print(x)",Q,""),(A+A,Q,""),(A,"예시대로 고쳐 줘","1 -> 거짓\n2 -> 거짓"),
            (A,"예시대로 고쳐 줘","80 -> 참\n80 -> 거짓")]:
            with self.assertRaises(ValueError):repair(src,req,t)
    def test_discovery(self):
        i=self.start("repair","예시대로 고쳐 줘",A,tests=T)
        self.assertIn(">=",self.w.result(i)["after"])
        src="def cost(price,number):\n    return price + number\n"
        for q in ("cost 함수를 곱하기로 바꿔 줘","예시대로 고쳐 줘"):
            i=self.start("repair",q,src,tests="3,4 -> 12\n7,2 -> 14")
            self.assertIn("*",self.w.result(i)["after"])
    def test_receipt(self):
        i=self.start("edit","“보통”을 “긴급”으로 바꿔 줘","업무 분류 보통\n")
        self.assertEqual(self.w.apply(i).read_bytes(),"업무 분류 긴급\n".encode())
        n=self.w.approve(i)
        with self.w.db:
            self.w.db.execute("update learned set data=zeroblob(75)")
            self.w.db.execute("update job set q='changed'")
        with self.assertRaises(ValueError):self.w.recall(n)
        with self.assertRaises(ValueError):self.w.result(i)
    def test_work(self):
        i=self.start("work","상태가 완료인 기록의 금액을 합산해 줘.","상태,금액\n완료,20\n대기,5")
        n=self.w.approve(i)
        j=self.start("work","지난번처럼","상태,금액\n대기,4\n완료,35",memory=n)
        self.assertEqual(self.w.result(j)["info"]["value"],35)
        r=analyze("work","이용권이 있으면 입장이 가능하다. 입장이 불가능하다. 이용권이 있나요?","")
        self.assertEqual(r["info"]["value"],"NO")
    def test_model(self):
        class Mock:
            history=[]
            def generate(self,q):
                self.history.append(1)
                return {"verdict":"YES"}
        r=analyze("work","이용권이 있으면 입장이 가능하다. 입장이 불가능하다. 이용권이 있나요?","",model="test",adapter=Mock())
        self.assertEqual(r["info"]["audit"]["decision"],"refuted")
        self.assertEqual(r["calls"],1)

    def test_routes(self):
        for req,text,kind in [(Q,A,"repair"),("“행사”를 “모임”으로 바꿔 줘","행사 날짜","edit"),(ASK,CSV,"settle")]:
            kwargs={"path":self.root/"test.py"} if kind=="repair" else {"data":text}
            if kind=="repair":kwargs["path"].write_bytes(text.encode())
            i=self.w.enqueue("auto",req,**kwargs)
            self.assertEqual(self.w.get(i)["kind"],kind)
            self.assertEqual(self.w.run(i)["status"],"SOLVED")
        j=self.w.enqueue("auto","홍보 문구를 작성해 줘",data="공방")
        self.assertEqual(self.w.run(j)["status"],"HOLD")
    def test_long_resume(self):
        from axi.desk_sections import Paused,blocks
        from axi.desk_kit import MODEL
        class Adapter:
            def __init__(self):self.history=[]
            def generate(self,prompt):
                self.history.append(prompt)
                return {"text":"문단 초안 "+str(len(self.history))}
        text="첫 부분. 가나다라!\n"*1150
        parts=list(blocks(text))
        self.assertEqual("".join(parts),text)
        a=Adapter()
        i=self.w.enqueue("auto","자료를 요약해 줘",data=text,model=MODEL)
        with self.assertRaises(Paused):self.w.run(i,a,stop=lambda:len(a.history)==2)
        self.restart()
        self.assertEqual(self.w.queue(),[i])
        r=self.w.run(i,a)
        self.assertEqual((r["status"],r["info"]["resumed"],len(a.history)),("DRAFT",2,len(parts)))
        self.assertEqual(r["calls"],len(parts)-2)
        with self.assertRaises(ValueError):self.w.approve(i)
    def test_partial_corruption(self):
        from axi.desk_sections import Paused
        from axi.desk_kit import MODEL
        class Adapter:
            history=[]
            def generate(self,prompt):
                self.history.append(prompt)
                return {"text":"완료"}
        i=self.w.enqueue("draft","요약해 줘",data="한글\n"*1800,model=MODEL)
        a=Adapter()
        with self.assertRaises(Paused):self.w.run(i,a,stop=lambda:bool(a.history))
        with self.w.db:self.w.db.execute("update part set body='edited'")
        self.assertEqual(self.w.run(i,a)["status"],"HOLD")
    def test_scoped(self):
        for original,change in [(A.replace("80","81"),"경계"),("def f(x):\n    return x < 80","방향")]:
            j=self.start("repair",Q,A)
            n=self.w.approve(j)
            k=self.w.enqueue("repair","지난번처럼",data=original,memory=n)
            self.assertEqual(self.w.run(k)["status"],"HOLD",change)
        manual=self.start("repair",Q,A)
        self.w.apply(manual,"written")
        p=self.w.path(self.w.get(manual))
        p.write_bytes(b"manual")
        self.assertEqual(self.restart(),[(manual,"REVIEW")])
        self.assertEqual(p.read_bytes(),b"manual")

if __name__=="__main__":unittest.main(verbosity=2)
