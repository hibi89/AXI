"""Online eviction for four verified entries. Shadows contain names, never ASTs."""
from collections import deque, Counter

ARMS = ("base", "mru", "cycle", "freq")


def victim(keys, arm, history):
    if arm == "mru":
        return keys[-2]
    if arm == "cycle":
        # Replay what followed the previous occurrence, not future input.
        for lag in range(5, min(len(history), 25)):
            if history[-lag-1] == history[-1]:
                order = history[-lag:]
                return max(keys, key=lambda k: order.index(k) if k in order else lag)
    if arm == "freq":
        return min(keys, key=history.count)
    return keys[0]


class Router:
    def __init__(self, arms, window, margin):
        self.arms = arms
        self.history = []
        self.shadow = {a: [] for a in arms}
        self.credit = {a: deque(maxlen=window) for a in arms}
        self.margin = margin
        self.active = arms[0]
        self.switches = 0
        self.routes = Counter()

    def step(self, key):
        # Select before scoring this request. No data or cache transfer on a switch.
        if len(self.arms)>1 and len(self.history)>=4:
            scores = {a: sum(c) for a,c in self.credit.items()}
            best = max(scores, key=scores.get)
            if scores[best] > scores[self.active]+self.margin:
                self.active = best
                self.switches += 1
        self.routes[self.active] += 1
        self.history.append(key)
        if len(self.history)>32:
            self.history.pop(0)
        if len(self.arms)>1:
            for a, keys in self.shadow.items():
                hit = key in keys
                self.credit[a].append(int(hit))
                if hit:
                    keys.remove(key)
                keys.append(key)
                if len(keys)>4:
                    keys.remove(victim(keys,a,self.history))
        return self.active

    def evict(self, keys):
        return victim(keys,self.active,self.history)


class Guard:
    """Decide only on eviction, reusing Selector's bounded name history."""
    def __init__(self, mode):
        self.mode = mode
        self.routes = Counter()
        self.active = "base"
        self.switches = 0

    def evict(self, keys, history):
        arm = "base"
        # Local reuse vetoes disruptive scan policies.
        width = {"safe6":6,"safe7":7,"safe8":8}.get(self.mode,5)
        scanning = len(history)>=width and len(set(history[-width:]))==width
        # Recover short, regular scans only with a repeated three-key suffix.
        if width>5 and not scanning and len(history)>=8:
            scanning = any(len(history)>=p+3 and history[-3:]==history[-p-3:-p]
                           and len(set(history[-p:]))==p for p in range(5,width))
        if scanning:
            if history[-1] in history[-25:-5]:
                arm = "cycle"
            elif self.mode!="guard2":
                arm = "mru"
        elif self.mode=="guardF" and len(history)>=12:
            recent=history[-12:]
            if len(set(recent))>=5 and max(map(recent.count,set(recent)))>=4:
                arm = "freq"
        self.routes[arm]+=1
        self.switches+=int(self.active!=arm)
        self.active=arm
        return victim(keys,arm,history[-32:])
