"""Bill Helpdesk screen. Run from the repo root:  streamlit run source/app.py

Only layout and messages here. Reading, checks, answers and CSVs are in core/.
"""
from pathlib import Path

import streamlit as st

from core import cases
from core.answer import AnswerError, answer_bill, ask_about_bill, load_questions
from core.checks import MATCH, MISMATCH, REVIEW
from core.config import SOURCE_DIR, ConfigError, load_settings
from core.reader import ReadError
from core.results import OUTPUT_DIR, ResultsError, generate

ICONS = {MATCH: "✅", MISMATCH: "❌"}
UNEXPECTED = "Something went wrong. Try again. Details: "

st.set_page_config(page_title="Bill Helpdesk", page_icon="🧾", layout="wide")
state = st.session_state
state.setdefault("cases", {})    # image key -> Case
state.setdefault("errors", {})   # image key -> message
state.setdefault("answers", {})  # image key -> (question, Answer)
state.setdefault("drafts", {})   # image key -> text staff are editing


def table(rows):
    st.dataframe(rows, hide_index=True, width="stretch")


def text_block(text):
    """Show text as it is, with no Markdown or HTML interpretation."""
    with st.container(border=True):
        st.text(text)


# ---------- upload ----------

def read_uploads(settings, files):
    bar = st.progress(0.0, text="Reading bills...")
    for position, file in enumerate(files, 1):
        image = file.getvalue()
        key = cases.image_key(image)
        bar.progress((position - 1) / len(files), text=f"Reading {file.name}...")
        if key in state.cases:
            continue
        try:
            state.cases[key] = cases.open_case(settings, file.name, image)
            state.errors.pop(key, None)
        except ReadError as exc:
            state.errors[key] = str(exc)
        except Exception as exc:  # never show a traceback to staff
            state.errors[key] = f"{file.name}: {UNEXPECTED}{type(exc).__name__}"
    bar.empty()


def sidebar(settings):
    with st.sidebar:
        st.header("Upload bills")
        files = st.file_uploader("PNG or JPG", type=["png", "jpg", "jpeg"],
                                 accept_multiple_files=True)
        if st.button("Read bills", type="primary", width="stretch",
                     disabled=settings is None or not files):
            state.errors.clear()
            read_uploads(settings, files)
        st.caption("A bill takes a few seconds. If the model is busy, the app waits and retries.")
        if state.cases and st.button("Clear all cases", width="stretch"):
            for name in ("cases", "errors", "answers", "drafts"):
                state[name].clear()
            st.rerun()


# ---------- one case ----------

def details(case):
    bill = case.record.level1
    st.markdown("**Amounts**")
    columns = st.columns(2)
    amounts = [("Current bill", bill.current_bill), ("Arrears", bill.arrears),
               ("Payable by due date", bill.payable_within_due_date),
               ("Payable after due date", bill.payable_after_due_date),
               ("Total charges", bill.total_charges), ("Total taxes", bill.total_taxes)]
    for position, (name, value) in enumerate(amounts):
        columns[position % 2].metric(name, cases.amount(value))
    st.markdown("**Bill and meter**")
    pairs = [("Provider", cases.provider_text(bill.provider)), ("Tariff", cases.plain(bill.tariff)),
             ("Sanctioned load (kW)", cases.plain(bill.sanctioned_load_kw)),
             ("Bill month", cases.month_text(bill.bill_month)),
             ("Reading date", cases.date_text(bill.reading_date)),
             ("Issue date", cases.date_text(bill.issue_date)),
             ("Due date", cases.date_text(bill.due_date)),
             ("Previous reading", cases.plain(bill.previous_reading)),
             ("Current reading", cases.plain(bill.current_reading)),
             ("Units consumed", cases.plain(bill.units_consumed))]
    table([{"Field": name, "Value": value} for name, value in pairs])
    for title, lines, empty in (("Charges", bill.charges, "No charge lines were read."),
                                ("Taxes", bill.taxes, "No tax breakdown is printed or read.")):
        st.markdown(f"**{title}**")
        if lines:
            table([{"Type": line.type.replace("_", " "), "Amount": cases.amount(line.amount)}
                   for line in lines])
        else:
            st.caption(empty)


def checks(case):
    if case.status == REVIEW:
        st.warning("Needs review: " + " ".join(case.reasons))
    else:
        st.success("Ready")
    for check in case.checks:
        row = cases.check_row(check)
        with st.container(border=True):
            st.markdown(f"{ICONS.get(row['Result'], '❔')} **{row['Check']}: {row['Result']}**")
            st.text(row["Compared"].replace("  |  ", "\n"))
            if row["Note"]:
                st.caption(row["Note"])
    st.caption("A difference of up to 1 counts as a match. A mismatch can come from a misread "
               "value or a line printed elsewhere on the bill, so compare it with the image.")


def history(case):
    rows = case.record.extras.history
    if not rows:
        st.caption("No monthly history was read from this bill.")
        return
    if any(row.units is not None for row in rows):
        st.bar_chart([{"Month": row.month, "Units": row.units} for row in rows],
                     x="Month", y="Units")
    st.caption("These figures were read from the image. Small print can be misread, so compare "
               "a month with the image before quoting it.")
    table([{"Month": cases.month_text(row.month), "Units": cases.plain(row.units),
            "Billed": cases.amount(row.billed_amount), "Payment": cases.amount(row.payment),
            "Unreadable": ", ".join(row.unreadable).replace("_", " ")} for row in rows])


def set_draft(case, text):
    state.drafts[case.key] = text
    state[f"draft_{case.key}"] = text


def save_draft(key):
    state.drafts[key] = state[f"draft_{key}"]


def answer_question(settings, case, question, question_id=None):
    """A typed question, or one of the twelve (worded the same way as level2.csv)."""
    try:
        if question_id is None:
            answer = ask_about_bill(settings, case.record, question)
        else:
            answer = next(a for a in answer_bill(settings, case.record)
                          if a.question_id == question_id)
    except AnswerError as exc:
        st.error(str(exc))
        return
    except Exception as exc:
        st.error(f"{UNEXPECTED}{type(exc).__name__}")
        return
    state.answers[case.key] = (question, answer)
    set_draft(case, cases.draft_reply(case, answer.text))


def questions(settings, case):
    with st.form(f"ask_{case.key}"):
        typed = st.text_area("Customer's question", key=f"q_{case.key}",
                             placeholder="Why is my bill so high this month?")
        asked = st.form_submit_button("Answer", type="primary", disabled=settings is None)
    standard = load_questions()
    picked = st.selectbox("Or pick a common question", list(standard), index=None,
                          format_func=lambda q: f"{q}  {standard[q]}", key=f"s_{case.key}",
                          placeholder="Choose a question")
    used = st.button("Answer the common question", key=f"b_{case.key}",
                     disabled=settings is None or picked is None)
    if asked or used:
        with st.spinner("Writing the answer..."):
            if asked:
                answer_question(settings, case, typed)
            else:
                answer_question(settings, case, standard[picked], picked)

    if case.key not in state.answers:
        return
    question, answer = state.answers[case.key]
    st.markdown("**Answer**")
    st.caption(f"To: {question}")
    text_block(answer.text)
    if answer.source != "model":
        st.caption("This is the built-in wording, because the model's wording did not pass "
                   f"the checks. {answer.problem}")

    st.markdown("**Draft reply** (edit before sending)")
    widget = f"draft_{case.key}"
    if widget not in state:
        state[widget] = state.drafts.get(case.key, "")
    st.text_area("Draft reply", key=widget, height=320, label_visibility="collapsed",
                 on_change=save_draft, args=(case.key,))
    st.caption("To copy: press Ctrl+Enter or click outside the box after editing, then use the "
               "copy icon at the top right of the text below. Nothing is sent from here.")
    st.code(state.drafts.get(case.key, ""), language=None, wrap_lines=True)


def helpdesk(settings):
    for message in state.errors.values():
        st.error(message)
    if not state.cases:
        st.info("Upload one or more bill images on the left, then select **Read bills**.")
        return
    st.subheader("Cases")
    table([cases.case_row(case) for case in state.cases.values()])
    titles = {k: f"{c.name}  ({c.status})" for k, c in state.cases.items()}
    key = st.selectbox("Open a case", list(titles), format_func=titles.get)
    case = state.cases[key]
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.image(case.image, caption=case.name, width="stretch")
    with right:
        if case.photo:
            st.warning(cases.PHOTO_WARNING)
        tabs = st.tabs(["Details", "Bill check", "Questions and reply", "History"])
        with tabs[0]:
            details(case)
        with tabs[1]:
            checks(case)
        with tabs[2]:
            questions(settings, case)
        with tabs[3]:
            history(case)


# ---------- CSV files ----------

def results_page(settings):
    st.write("Reads and answers every bill in a folder, then writes level1.csv and level2.csv. "
             "The files are written only if every bill succeeds and both pass validation.")
    folder = st.text_input("Folder of bill images",
                           str(SOURCE_DIR.parent / "data" / "test" / "bills"))
    out_dir = st.text_input("Output folder", str(OUTPUT_DIR))
    if not st.button("Generate both CSVs", type="primary", disabled=settings is None):
        return
    if not folder.strip() or not out_dir.strip():
        st.error("Enter both folders.")
        return
    with st.status("Generating...", expanded=True) as status:
        try:
            warning = cases.overwrite_warning(Path(folder.strip()), Path(out_dir.strip()))
            if warning:
                raise ResultsError(warning)
            results = generate(settings, Path(folder.strip()), Path(out_dir.strip()),
                               progress=st.write)
        except ResultsError as exc:
            status.update(label="Not generated", state="error", expanded=True)
            st.error(str(exc))
            return
        except Exception as exc:
            status.update(label="Not generated", state="error", expanded=True)
            st.error(f"{UNEXPECTED}{type(exc).__name__}")
            return
        status.update(label="Done", state="complete")
    total = sum(len(r.answers) for r in results)
    st.success(f"Wrote {len(results)} and {total} rows to {out_dir}. Both files passed validation.")
    for name in ("level1.csv", "level2.csv"):
        st.download_button(f"Download {name}", (Path(out_dir.strip()) / name).read_bytes(),
                           file_name=name, mime="text/csv", on_click="ignore")


def main():
    st.title("🧾 Bill Helpdesk")
    try:
        settings = load_settings()
    except ConfigError as exc:
        settings = None
        st.error(f"{exc} Then stop the app and start it again.")
    sidebar(settings)
    first, second = st.tabs(["Helpdesk", "Generate CSV files"])
    with first:
        helpdesk(settings)
    with second:
        results_page(settings)


main()
