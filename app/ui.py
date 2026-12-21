import os
import streamlit as st
from app import db
from app.tasks import run_task

db.init()
st.set_page_config(page_title="Agent Orchestrator", layout="wide")

pw = os.getenv("APP_PASSWORD")
if pw and not st.session_state.get("ok"):
    entered = st.text_input("Password", type="password")
    if entered == pw:
        st.session_state.ok = True
        st.rerun()
    st.stop()

st.title("Multi-Agent Orchestrator")
st.caption("Free demo mode: tasks run in the web process; keep this tab open while a task executes.")
t_new, t_tasks, t_appr = st.tabs(["New task", "Tasks", "Approvals"])

with t_new:
    prompt = st.text_area("Task", placeholder="e.g. Compare the populations of Japan and Germany and compute the ratio")
    if st.button("Run") and prompt.strip():
        tid = db.q("INSERT INTO tasks(prompt) VALUES (%s) RETURNING id", (prompt,), True)[0]["id"]
        run_task(tid)
        st.success(f"Task #{tid} finished. Open the Tasks tab.")

with t_tasks:
    if st.button("Refresh"):
        st.rerun()
    for t in db.q("SELECT * FROM tasks ORDER BY id DESC LIMIT 20", fetch=True):
        with st.expander(f"#{t['id']} [{t['status']}] {t['prompt'][:80]}"):
            st.code(t["trace"] or "(no trace yet)")
            if t["result"]:
                st.markdown(t["result"])

with t_appr:
    if st.button("Refresh ", key="r2"):
        st.rerun()
    rows = db.q("SELECT e.id, e.task_id, e.reason, t.prompt FROM escalations e "
                "JOIN tasks t ON t.id=e.task_id WHERE e.status='pending' ORDER BY e.id", fetch=True)
    if not rows:
        st.info("No pending escalations.")
    for e in rows:
        st.warning(f"Task #{e['task_id']}: {e['prompt']}\n\nReason: {e['reason']}")
        g = st.text_input("Your guidance", key=f"g{e['id']}")
        if st.button("Resolve and resume", key=f"b{e['id']}") and g.strip():
            db.q("UPDATE escalations SET status='resolved', guidance=%s WHERE id=%s", (g, e["id"]))
            db.q("UPDATE tasks SET status='queued' WHERE id=%s", (e["task_id"],))
            run_task(e["task_id"], g)
            st.rerun()
