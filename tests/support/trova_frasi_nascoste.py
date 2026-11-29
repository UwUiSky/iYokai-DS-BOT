"""
tests/support/trova_frasi_nascoste.py
=====================================
Cerca nei file i testi italiani che il cricchetto delle frasi non vede (variabili, fallback, dizionari, pezzi di frase).
Non e' un test: serve a chi converte un file. Uso: python tests/support/trova_frasi_nascoste.py cogs/security/*.py
Funzioni coperte: SPEC 21.1 (lingue), #77
"""
import ast,sys,re,glob
IT=re.compile(r"\b(il|lo|la|le|gli|di|del|della|dei|che|per|non|con|un|una|è|sono|stato|utente|messaggio|canale|ruolo|server|nessun|nessuna|puoi|hai|già|più|fino|dopo|prima|solo|tutti|questo|questa|ma|da|nel|nella|in|su|ha|ho|ban|caso|motivo|sanzione|moderatore|azione|livello|soglia|minuti|giorni|secondi|ore|fatto|errore|riprova|impostazione|disattivato|attivo|spento|acceso|sì|no|mai)\b",re.I)
def run(files):
    for f in files:
        src=open(f).read(); tree=ast.parse(src)
        doc=set()
        for n in ast.walk(tree):
            if isinstance(n,(ast.Module,ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)) and n.body and isinstance(n.body[0],ast.Expr) and isinstance(n.body[0].value,ast.Constant):
                doc.add(id(n.body[0].value))
        skip=set()
        for n in ast.walk(tree):
            if isinstance(n,ast.Call):
                fn=n.func; nm=fn.attr if isinstance(fn,ast.Attribute) else getattr(fn,"id","")
                base=fn.value.id if isinstance(fn,ast.Attribute) and isinstance(fn.value,ast.Name) else ""
                if base in("logger","logging","log") or nm in("t","testo_per","testo_guild","getattr","hasattr","get","startswith","endswith","replace","split","join","execute","fetch","fetchrow","fetchval","fetchone","compile","match","search","sub","findall","Choice","describe","rename","command","group","Group","Command","checks","has_permissions","cooldown","comando_di_gruppo","guild_only","default_permissions","listener","reason","Exception","ValueError","RuntimeError"):
                    for a in ast.walk(n):
                        if isinstance(a,ast.Constant): skip.add(id(a))
            if isinstance(n,(ast.Subscript,)):
                for a in ast.walk(n.slice):
                    if isinstance(a,ast.Constant): skip.add(id(a))
            if isinstance(n,ast.Compare):
                for a in ast.walk(n):
                    if isinstance(a,ast.Constant): skip.add(id(a))
            if isinstance(n,(ast.AnnAssign,)) :
                pass
        for n in ast.walk(tree):
            if isinstance(n,ast.Constant) and isinstance(n.value,str) and id(n) not in doc and id(n) not in skip:
                v=n.value
                if len(v)<4 or " " not in v.strip(): 
                    continue
                if len(IT.findall(v))>=1 and re.search(r"[^\W\d_]{3}",v):
                    print(f"{f}:{n.lineno}: {v[:90]!r}")
run(sys.argv[1:])
