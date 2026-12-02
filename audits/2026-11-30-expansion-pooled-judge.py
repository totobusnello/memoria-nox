# Bounded judge (copied predicate/levels from audits/2026-10-26-bounded-judge.py) over pre-read texts.
import json, os, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
KEY=os.environ["OPENAI_API_KEY"]; MODEL="gpt-6-luna"; API="https://api.openai.com/v1/decisions"
PREDICATE=("O TRECHO contem a resposta para esta PERGUNTA: {q}\n"
           "Nao basta tratar do mesmo assunto: tem de conter a resposta.")
LEVEL_Q="Qual destes descreve melhor o TRECHO em relacao a PERGUNTA: {q}"
LEVELS=[{"label":"fora","description":"O TRECHO nao trata do assunto da PERGUNTA."},
 {"label":"vizinho","description":"O TRECHO trata do mesmo assunto e usa os mesmos termos, mas nenhuma frase dele responde a PERGUNTA."},
 {"label":"parcial","description":"Alguma frase do TRECHO responde em parte, faltando um dado que a PERGUNTA pede."},
 {"label":"completo","description":"Alguma frase do TRECHO responde a PERGUNTA por inteiro."}]
def decide(t,q):
    body={"model":MODEL,"input":t,"questions":[
        {"type":"predicate","name":"contem_resposta","instructions":PREDICATE.format(q=q)},
        {"type":"score","name":"nivel","instructions":LEVEL_Q.format(q=q),"levels":LEVELS}]}
    req=urllib.request.Request(API,data=json.dumps(body).encode(),headers={"Content-Type":"application/json","Authorization":f"Bearer {KEY}"})
    last=None
    for a in range(5):
        try:
            with urllib.request.urlopen(req,timeout=120) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            last=f"HTTP {e.code}: {e.read().decode()[:200]}"
            if e.code in (400,401,403,404): break
            time.sleep(2*(a+1))
        except Exception as e:
            last=f"{type(e).__name__}: {e}"; time.sleep(2*(a+1))
    raise RuntimeError(last)
P=json.load(open(sys.argv[1])); OUT=sys.argv[2]; N=int(sys.argv[3]) if len(sys.argv)>3 else len(P)
P=P[:N]
def do(p):
    o={k:p[k] for k in ("query_id","chunk_id","arms","source_file")}
    try: d=decide(p["text"],p["query"])
    except Exception as e: o["erro"]=str(e)[:200]; return o
    ans={a["name"]:a for a in d.get("answers",[])}
    s=ans.get("nivel",{})
    o.update(prob=ans.get("contem_resposta",{}).get("probability"),
             levels={x["label"]:x["probability"] for x in s.get("probabilities",[])},
             tok=(d.get("usage") or {}).get("input_tokens"))
    return o
res=[]; t0=time.time()
with ThreadPoolExecutor(6) as ex:
    for i,r in enumerate(ex.map(do,P),1):
        res.append(r)
        if i%100==0: print(i,f"{time.time()-t0:.0f}s",flush=True)
json.dump(res,open(OUT,"w"),ensure_ascii=False,indent=0)
ok=[r for r in res if "erro" not in r]
print("julgados",len(ok),"erros",len(res)-len(ok),"tokens",sum(r.get("tok") or 0 for r in ok),"prob>0.5",sum((r.get("prob") or 0)>0.5 for r in ok))
for r in res[:3]: print(r)
