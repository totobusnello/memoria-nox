import json, math, random, sys
B,S=sys.argv[1],sys.argv[2]
def L(a): return {r['query_id']:r for r in json.load(open(f'{B}/out-{a}.json'))['rows'] if r.get('ndcg') is not None}
b,c=L('B'),L('C'); J=json.load(open(f'{S}/judged.json'))
dcg=lambda rels: sum(r/math.log2(i+2) for i,r in enumerate(rels))
def run(rule,name):
    rel={q:set(b[q]['gold_ids']) for q in b}
    for j in J:
        if 'erro' not in j and rule(j): rel[j['query_id']].add(j['chunk_id'])
    def nd(r,q):
        ideal=dcg([1]*min(10,len(rel[q])))
        return dcg([1 if i in rel[q] else 0 for i in r[q]['ranked']])/ideal if ideal else 0
    qs=sorted(b); nb=[nd(b,q) for q in qs]; nc=[nd(c,q) for q in qs]; d=[x-y for x,y in zip(nc,nb)]
    rng=random.Random(20261130); bs=sorted(sum(d[rng.randrange(len(d))] for _ in d)/len(d) for _ in range(10000))
    print(f"{name}: B={sum(nb)/len(nb):.4f} C={sum(nc)/len(nc):.4f} C-B={sum(d)/len(d):+.4f} IC95=[{bs[250]:+.4f};{bs[9749]:+.4f}] melhor={sum(x>1e-9 for x in d)} pior={sum(x<-1e-9 for x in d)} igual={sum(abs(x)<=1e-9 for x in d)}")
    return rel
print("estrito (só gold, como o gate):"); run(lambda j: False,"  estrito")
run(lambda j: (j.get('prob') or 0)>0.5,"primaria prob>0.5")
run(lambda j: max(j['levels'],key=j['levels'].get)=='completo',"sensibilidade 'completo'")
# relevantes por origem
for arms in (['B'],['C'],['B','C']):
    g=[j for j in J if j['arms']==arms]; print('pares',arms,len(g),'relevantes(prob>0.5)',sum((j.get('prob') or 0)>0.5 for j in g))
