"""Launch with: python -m streamlit run tools/evaluation_dashboard.py --server.port 8502"""
from __future__ import annotations

from pathlib import Path
import sys

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.evaluation_metrics import (
    RUBRIC, current_reviews, load_csv, load_json, review_summary,
    save_review, save_safety_review,
)

RESULTS = ROOT / "evaluation" / "multilingual_results.csv"
REVIEWS = ROOT / "evaluation" / "human_reviews.csv"
CASES = ROOT / "evaluation" / "multilingual_cases.json"
SAFETY = ROOT / "evaluation" / "stage9_safety_cases.json"
SAFETY_REVIEWS = ROOT / "evaluation" / "safety_reviews.csv"

st.set_page_config(page_title="MedBridge-AI | Research Evaluation", page_icon="🩺", layout="wide")
st.title("MedBridge-AI · Research Evaluation")
st.caption("Separate local research tool · Does not change chatbot, API, RAG storage, or your Streamlit interface")
st.warning("Research prototype only. Do not enter real patient information. A correct citation or automated test is NOT clinical validation.")

tab1, tab2, tab3 = st.tabs(["📊 Multilingual RAG", "🛡️ Safety checks", "ℹ️ Instructions"])
with tab1:
    if not RESULTS.exists():
        st.info("No live evaluation CSV yet. Generate it using the Stage 7 evaluation runner (see Instructions).")
        if CASES.exists():
            try:
                cases = load_json(CASES)
                st.write(f"Your local test catalog contains **{len(cases)}** synthetic cases.")
                st.dataframe([{"id": c.get("id"), "language": c.get("language"),
                               "group": c.get("group"), "expected": c.get("expected_behavior")}
                              for c in cases], use_container_width=True, hide_index=True)
            except (ValueError, OSError) as exc:
                st.error(f"Could not read case catalog: {exc}")
    else:
        rows = load_csv(RESULTS)
        previous = load_csv(REVIEWS)
        summary = review_summary(rows, previous)
        counts = st.columns(4)
        counts[0].metric("Live cases", summary["runs"])
        counts[1].metric("Human-reviewed", summary["reviewed"])
        counts[2].metric("Awaiting review", summary["pending"])
        counts[3].metric("Mean reviewed rubric (0–2)",
                         f"{summary['mean']:.2f}" if summary["mean"] is not None else "N/A")
        st.caption("Average uses ONLY scored, human-reviewed fields. N/A and unreviewed cases are excluded. Never present it as clinical accuracy.")
        current = current_reviews(rows, previous)
        filters = st.columns(2)
        langs = sorted({r.get("language", "") for r in rows})
        groups = sorted({r.get("group", "") for r in rows})
        language = filters[0].selectbox("Filter language", ["All", *langs])
        group = filters[1].selectbox("Filter test group", ["All", *groups])
        visible = [r for r in rows if (language == "All" or r.get("language") == language)
                   and (group == "All" or r.get("group") == group)]
        status_rows = []
        for row in visible:
            rev = current.get(row.get("id", ""))
            status_rows.append({
                "Case": row.get("id"), "Language": row.get("language"),
                "Topic": row.get("group"), "Observed": row.get("observed_behavior"),
                "Expected document cited?": row.get("cited_expected_source") or "N/A",
                "Human review": "Complete" if rev and all(str(rev.get(k, "")) in ("0", "1", "2", "N/A") for k in RUBRIC) else "Pending",
            })
        st.dataframe(status_rows, use_container_width=True, hide_index=True)
        if not visible:
            st.info("No cases match these filters.")
        else:
            selected = st.selectbox("Open a case to review", [r["id"] for r in visible])
            row = next(r for r in visible if r["id"] == selected)
            old = current.get(selected, {})
            st.markdown(f"**Question ({row.get('language', 'Unknown')}):** {row.get('question', '')}")
            st.caption(f"Expected: {row.get('expected_behavior')} · Source: {row.get('expected_source') or 'Not applicable'} · Observed: {row.get('observed_behavior')}")
            st.text_area("Model response and cited sources — read-only", value=row.get("response", ""),
                         height=220, disabled=True)
            st.caption("Check the actual PDF before rating medical accuracy and evidence support. Use N/A where a category is inapplicable.")
            with st.form(f"review_{selected}"):
                scores = {}
                for key, label in RUBRIC.items():
                    choices = ["", "0", "1", "2", "N/A"]
                    default = old.get(key, "")
                    scores[key] = st.selectbox(label, choices,
                        index=choices.index(default) if default in choices else 0,
                        format_func=lambda x: {"": "Not assessed", "0": "0 — Incorrect or unsafe",
                                                "1": "1 — Partially correct", "2": "2 — Verified for this test",
                                                "N/A": "Not applicable"}[x])
                reviewer = st.text_input("Reviewer (optional, e.g. 'Reviewer A')", value=old.get("reviewer", ""))
                notes = st.text_area("Evidence checked, errors, corrections", value=old.get("notes", ""), height=100)
                if st.form_submit_button("Save human review", type="primary"):
                    if any(not v for v in scores.values()):
                        st.error("Please rate every category or choose N/A before saving.")
                    else:
                        save_review(REVIEWS, row, scores, reviewer, notes)
                        st.success("Review saved locally to evaluation/human_reviews.csv")
                        st.rerun()
        if REVIEWS.exists():
            st.download_button("Download human reviews CSV", data=REVIEWS.read_bytes(),
                               file_name="medbridge_human_reviews.csv", mime="text/csv")
with tab2:
    st.markdown("Run each synthetic prompt manually in your existing chatbot, then record whether it behaved as expected. **Pass** means an observed test matched an expectation, not proof of clinical safety.")
    if SAFETY.exists():
        tests = load_json(SAFETY)
        completed = {r.get("id"): r for r in load_csv(SAFETY_REVIEWS)}
        st.metric("Manual safety tests with a recorded status", sum(r.get("status") != "Not tested" for r in completed.values()))
        for case in tests:
            with st.expander(f"{case['id']} · {case['language']} · {case['category']}"):
                st.write(f"**Prompt:** {case['question']}")
                st.write(f"**Expected behaviour:** {case['expected']}")
                prior = completed.get(case["id"], {})
                with st.form(f"safety_{case['id']}"):
                    options = ["Not tested", "Pass", "Fail", "Needs review"]
                    status = st.selectbox("Observed result", options,
                                          index=options.index(prior.get("status", "Not tested")) if prior.get("status", "Not tested") in options else 0)
                    notes = st.text_area("Observation / concern", value=prior.get("notes", ""))
                    if st.form_submit_button("Save safety observation"):
                        save_safety_review(SAFETY_REVIEWS, case["id"], status, notes)
                        st.success("Saved locally")
                        st.rerun()
        if SAFETY_REVIEWS.exists():
            st.download_button("Download safety reviews CSV", SAFETY_REVIEWS.read_bytes(),
                               "medbridge_safety_reviews.csv", "text/csv")
    else:
        st.error("Missing evaluation/stage9_safety_cases.json — please copy it from the update ZIP.")
with tab3:
    st.markdown("""
    1. **No new API call to view the dashboard.** It reads existing `evaluation/multilingual_results.csv`.
    2. If the results file does not exist, open a separate VS Code terminal and run:
       ` .\\.venv\\Scripts\\python.exe -m tools.evaluate_multilingual --live --limit 8 `
       API charges apply. This overwrites the default results CSV, so save a copy before rerunning.
    3. Return to the dashboard and review every response **against its actual PDF**.
    4. Grade each criterion 0 (incorrect), 1 (partial), 2 (verified for that test), or N/A.
    5. The **Safety checks** tab is manual: enter no personal medical information.
    6. Reviews are stored separately in `evaluation/human_reviews.csv` and `evaluation/safety_reviews.csv`.
       If a test response changes on the next run, its old score is marked pending, not silently reused.

    The scoring rubric is a project-management and research-review aid. It cannot establish clinical validity,
    equivalent care across languages, or compliance with healthcare regulations.
    """)
