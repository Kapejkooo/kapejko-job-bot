"""Words in, words out: tokenizer and a small BM25 ranker (the 'retrieval' half of RAG, no AI needed)."""
import math
import re
from collections import Counter

STOP = set("""
der die das den dem des ein eine einer eines einem einen und oder aber mit für fur von vom zum zur zu im in am an auf aus bei bis
nach über uber unter als auch noch nur wie wir ihr sie er es ich du sind ist war waren wird werden wurde hat haben hatte sein
nicht kein keine sehr mehr mindestens sowie bzw usw etc dass daß dein deine unser unsere ihre ihren sich so um wenn was wer
the a an and or of to in on at for with from by as is are be was were this that these those you your our we they it its not
m w d mwd gmbh ag kg co ug se mbh job jobs stelle stellen
""".split())

WORD = re.compile(r"[a-zA-ZäöüÄÖÜß0-9+#.\-]+")


def tokens(text):
    """Lower-case words, without stop words. Keeps tech words like c++, c#, node.js."""
    out = []
    for w in WORD.findall(text or ""):
        w = w.lower().strip(".-")
        if len(w) < 2 and w not in ("c", "r"):
            continue
        if w in STOP or w.isdigit():
            continue
        out.append(w)
        if "-" in w or "/" in w:                      # "ki-engineer" also counts as "ki" and "engineer"
            out += [p for p in re.split(r"[-/]", w) if len(p) >= 2 and p not in STOP]
    return out


class BM25:
    """Ranks documents (job ads, or CV chunks) against a query. Standard BM25, k1=1.5, b=0.75."""

    def __init__(self, docs):
        self.docs = [tokens(d) for d in docs]
        self.n = len(self.docs) or 1
        self.avg = sum(len(d) for d in self.docs) / self.n or 1
        df = Counter()
        for d in self.docs:
            df.update(set(d))
        self.idf = {w: math.log(1 + (self.n - f + 0.5) / (f + 0.5)) for w, f in df.items()}

    def score(self, query_tokens, i):
        d = self.docs[i]
        if not d:
            return 0.0
        tf = Counter(d)
        s = 0.0
        for w in set(query_tokens):
            if w in tf:
                f = tf[w]
                s += self.idf.get(w, 0) * f * 2.5 / (f + 1.5 * (0.25 + 0.75 * len(d) / self.avg))
        return s

    def top(self, query, k=5):
        q = tokens(query)
        ranked = sorted(range(len(self.docs)), key=lambda i: -self.score(q, i))
        return [(i, self.score(q, i)) for i in ranked[:k]]
