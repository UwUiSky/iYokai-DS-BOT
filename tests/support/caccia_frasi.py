"""
tests/support/caccia_frasi.py
=============================
Cerca testi italiani scritti nel codice che il cricchetto sulle frasi non vede (errori restituiti da funzioni, f-string
composte, costanti). Strumento per chi estende lo scanner: NON e' un test. Uso: `nodi(percorso_relativo, albero, deny)`.
Funzioni coperte: SPEC 21.1 (lingue), #77
"""

import ast, re, sys
from tests.support.frasi_nel_codice import Trovata, a_modello
PAROLE = set("""il lo la le gli un una di del della dei delle da in con su per tra fra che non è e ma se si ci ti mi hai sei puoi può sono ha ho già più solo ancora nessun nessuna questo questa quello quella tutti tutto qualche ogni come dove quando perché cosa chi mio tuo suo nel nella sul sulla al alla ai alle dal dalla scegli serve servono scrivi usa nuovo nuova creato creata salvato salvata fatto aggiunto tolto riga giorni ore minuti secondi canale ruolo utente server messaggio messaggi risposta vuoto vuota""".split())
def italiano(s):
    parole = re.findall(r"[a-zàèéìòù']+", s.lower())
    if len(parole) < 2 and not re.search(r"[àèéìòù]", s.lower()): return False
    n = sum(1 for p in parole if p in PAROLE)
    acc = bool(re.search(r"[àèéìòù]", s.lower()))
    return n >= 2 or (acc and len(parole) >= 1) or (n >= 1 and len(parole) <= 3 and len(s) > 3)
SALTA = {"debug","info","warning","error","exception","critical","getLogger","comando_di_gruppo","describe","rename","command","group","Group","guild_only","check","choices","register","PremiumModule","Choice","autocomplete","t","testo_per","testo_guild","getenv","get","ISTRUZIONI","RichiestaAI","richiesta_da"}
def nodi(f, albero, deny):
    skip = set()
    for n in ast.walk(albero):
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Module)) and n.body and isinstance(n.body[0],ast.Expr) and isinstance(getattr(n.body[0],"value",None),ast.Constant):
            skip.add(id(n.body[0].value))
        if isinstance(n, ast.Call):
            nome = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func,"id","")
            if nome in SALTA:
                for sub in ast.walk(n): skip.add(id(sub))
        if isinstance(n,(ast.Import,ast.ImportFrom)):
            for sub in ast.walk(n): skip.add(id(sub))
        if isinstance(n, ast.Dict):  # chiavi di dizionario
            for k in n.keys:
                if k is not None: skip.add(id(k))
        if isinstance(n, ast.Subscript):
            for sub in ast.walk(n.slice): skip.add(id(sub))
        if isinstance(n, ast.Compare):
            for sub in ast.walk(n): skip.add(id(sub))
    out = []
    for n in ast.walk(albero):
        if id(n) in skip: continue
        if isinstance(n, (ast.JoinedStr, ast.Constant)):
            if isinstance(n, ast.Constant) and not isinstance(n.value, str): continue
            r = a_modello(n)
            if r is None: continue
            modello, seg = r
            if isinstance(n, ast.JoinedStr):
                for sub in ast.walk(n):
                    if sub is not n: skip.add(id(sub))
            if any(italiano_in(e) for _, e, _ in seg): continue
            testo = re.sub(r"\{[^{}]*\}", "", modello.replace("{{","").replace("}}",""))
            if len(testo.strip()) < 3 or not italiano(testo) or deny.search(modello): continue
            out.append(Trovata(f, n.lineno, n, None, modello, seg))
    return out
def italiano_in(e):
    return any(isinstance(c, ast.Constant) and isinstance(c.value, str) and italiano(c.value) for c in ast.walk(e))
