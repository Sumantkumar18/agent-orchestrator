import ast, operator, re
import requests

HEADERS = {"User-Agent": "agent-orchestrator/1.0 (portfolio project)"}
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
        ast.USub: operator.neg}

def _eval(n):
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
        return n.value
    if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
        return _OPS[type(n.op)](_eval(n.left), _eval(n.right))
    if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
        return _OPS[type(n.op)](_eval(n.operand))
    raise ValueError("unsupported expression")

def calculator(expr):
    try:
        return str(_eval(ast.parse(expr, mode="eval").body))
    except Exception as e:
        return f"calculator error: {e}"

def wiki_search(query):
    try:
        r = requests.get("https://en.wikipedia.org/w/api.php", headers=HEADERS, timeout=15, params={
            "action": "query", "generator": "search", "gsrsearch": query, "gsrlimit": 3,
            "prop": "extracts", "exintro": 1, "explaintext": 1, "format": "json"})
        pages = r.json().get("query", {}).get("pages", {})
        out = [f"{p['title']}: {p.get('extract', '')[:900]}" for p in pages.values()]
        return "\n\n".join(out) or "no results"
    except Exception as e:
        return f"wiki_search error: {e}"

def fetch_url(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        t = re.sub(r"<(script|style).*?</\1>", " ", r.text, flags=re.S)
        t = re.sub(r"<[^>]+>", " ", t)
        return re.sub(r"\s+", " ", t)[:2500]
    except Exception as e:
        return f"fetch_url error: {e}"
