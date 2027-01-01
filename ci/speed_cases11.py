"""R011 public operator fixtures. Three disjoint partitions per contract."""
from speed_r008 import task
from axi.transform import EVALUATOR
from axi.task import digest

# Each row has one seed, five validation cases and six later cases.
TASKS={
 "parcel":(
 "Return the number of extra crates. Each crate holds size items. The first two crates are free. Round up partial crates. Never return a negative number.",
 "max(0,(items+size-1)//size-2)",
 [dict(items=n,size=s) for n,s in [(45,10),(0,7),(10,5),(11,5),(17,4),(60,8),
                                   (1,2),(18,9),(19,9),(27,9),(101,12),(1030,17)]]),
 "labels":(
 "Return labels in first appearance order after stripping surrounding whitespace and lowercasing. Skip empty results and remove duplicates after normalization.",
 "distinct([lower(strip(v)) for v in labels if strip(v)])",
 [dict(labels=x) for x in [[" Red","red ","Blue"],[],[" "],["b","a","B"],[" D ","d"],["X","y","z"],
                          ["A","a"," B ",""],[" m","M","z","M"],["   ",""],["B","A","C","b"],
                          ["k"," k2","K2","k"],["Blue ","  GREEN","blue","RED"]]]),
 "stock":(
 "Return a list of replenishment quantities, one per current stock level in levels. Raise each level to target with whole packs of pack units. Return units to order, not pack counts. Return zero for levels already at or above target.",
 "[max(0,(target-v+pack-1)//pack)*pack for v in levels]",
 [dict(levels=x,target=t,pack=p) for x,t,p in [([4,20],12,3),([],6,3),([11],11,2),([2,3,9],9,4),
                   ([1,2,3],10,3),([0,2],10,1),([2,8,12],8,3),([1,3,5],5,8),([0],11,5),
                   ([20,30],10,2),([8,8,7],11,2),([0,18,19,20],19,6)]]),
 "alarm":(
 "Count starts of high-temperature episodes in readings. An episode starts at a reading strictly above limit when it is first in the list or the preceding reading was at or below limit. Return an integer.",
 "len([i for i in range(len(readings)) if readings[i]>limit and (i==0 or readings[i-1]<=limit)])",
 [dict(readings=x,limit=t) for x,t in [([5,7,9,0,8],6),([],1),([7],6),([1,2,3],3),([4,3,4,5],3),
                   ([2,2,0,2,0,2],1),([0,9,9,9,5],5),([3,4,3,4],3),([4,4,7,8],4),([2,-1,3],0),
                   ([11,10,11,10,11],10),([-2,-3,-1,0,-3],-2)]])
}


def new_cases():
    return {
      "parcel":[dict(items=n,size=s) for n,s in [(0,9),(16,8),(17,8),(33,8),(999,10),(55,7)]],
      "labels":[dict(labels=x) for x in [[" Green","green","A"," B "],[""," C","c"," D "],["j","K","J"],
                                         [" 1","  1 ","2"],["z","Y","x","Y"],["q","Q"," q "]]],
      "stock":[dict(levels=x,target=t,pack=p) for x,t,p in [([3,6],6,4),([9,11,12],10,7),
                    ([5,4,3],12,3),([11,19],8,1),([1,7,9,0],11,2),([0],20,4)]],
      "alarm":[dict(readings=x,limit=t) for x,t in [([4,3,5,6,3],4),([2,2,2],2),([-1,-1,-2,-1],-2),
                    ([6,6,6,4,6],5),([1,4,4,2,4,1,6],2),([6,3,7,0],0)]]
    }


for key,more in new_cases().items():
    values=TASKS[key][2]
    assert len(set(map(digest,values+more)))==18
    values[6:]=more


def expected(name,x):
    if name=="parcel":
        full,extra=divmod(x["items"],x["size"])
        return max(0,full+bool(extra)-2)
    if name=="labels":
        out=[]
        for v in x["labels"]:
            clean=v.strip().lower()
            if clean and clean not in out:
                out.append(clean)
        return out
    if name=="stock":
        out=[]
        for level in x["levels"]:
            units=0
            while level+units<x["target"]:
                units+=x["pack"]
            out.append(units)
        return out
    assert name=="alarm"
    count=0
    high=False
    for value in x["readings"]:
        if value>x["limit"] and not high:
            count+=1
        high=value>x["limit"]
    return count


def spec(name,i):
    text,_,cases=TASKS[name]
    assert len(set(map(digest,cases)))==len(cases)==12
    obj=task(i)
    obj.update(task_id=name+str(i),family="backend.transform",objective=text,
               evaluator_version=EVALUATOR,case=cases[i])
    obj["requirements"][0].update(text=text,acceptance_ref=EVALUATOR)
    return obj
