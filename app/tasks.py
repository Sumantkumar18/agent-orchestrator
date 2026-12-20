import os
from celery import Celery
from app import db, memory
from app.graph import graph

db.init()
celery = Celery("agent", broker=os.environ["REDIS_URL"], backend=os.environ["REDIS_URL"])

@celery.task
def run_task(task_id, guidance=""):
    row = db.q("SELECT prompt FROM tasks WHERE id=%s", (task_id,), True)[0]
    db.q("UPDATE tasks SET status='running', trace='' WHERE id=%s", (task_id,))
    try:
        state = {"task": row["prompt"], "guidance": guidance,
                 "memories": memory.recall(row["prompt"]), "notes": [],
                 "next": "", "instruction": "", "answer": "", "reason": "", "steps": 0}
        for upd in graph.stream(state, stream_mode="updates"):
            for node, val in upd.items():
                val = val or {}
                state.update(val)
                notes = val.get("notes") or [""]
                line = f"-> {node}: {val.get('instruction') or val.get('reason') or ''} {str(notes[-1])[:160]}\n"
                db.q("UPDATE tasks SET trace = trace || %s WHERE id=%s", (line, task_id))
        if state["next"] == "escalate":
            db.q("INSERT INTO escalations(task_id, reason) VALUES (%s,%s)", (task_id, state["reason"]))
            db.q("UPDATE tasks SET status='escalated' WHERE id=%s", (task_id,))
        else:
            db.q("UPDATE tasks SET status='done', result=%s WHERE id=%s", (state["answer"], task_id))
            memory.remember(f"Q: {row['prompt']}\nA: {state['answer'][:800]}")
    except Exception as e:
        db.q("UPDATE tasks SET status='error', result=%s WHERE id=%s", (str(e), task_id))
