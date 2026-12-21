import os, re, json
import litellm

MODEL = os.getenv("LLM_MODEL", "gemini/gemini-3.8-flash")

def chat(system, user):
    r = litellm.completion(
        model=MODEL, temperature=0.2, timeout=90,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}])
    return r.choices[0].message.content or ""

def chat_json(system, user):
    text = chat(system + "\nReply with ONE JSON object only, no markdown.", user)
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except Exception:
        return {}
