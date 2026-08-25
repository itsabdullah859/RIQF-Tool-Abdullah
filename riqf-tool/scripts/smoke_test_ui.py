"""End-to-end UI smoke test: drives app.py's real navigation through the
full Assessment -> Results user journey using streamlit.testing.v1.AppTest.

Note: pages/*.py cannot be AppTest'd standalone (st.page_link needs the page
registry that only exists under app.py's st.navigation) - always enter via app.py.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from streamlit.testing.v1 import AppTest

# Absolute path: AppTest.from_file() resolves relative paths against *this
# script's* directory in newer Streamlit versions (and against the CWD in
# older ones), so only an explicit absolute path works everywhere.
APP_PATH = str(PROJECT_ROOT / "app.py")

failures: list[str] = []


def check(label: str, cond: bool, detail: str = "") -> None:
    status = "PASS" if cond else "FAIL"
    print(f"{status} {label}" + (f" - {detail}" if detail and not cond else ""))
    if not cond:
        failures.append(label)


# ---------------------------------------------------------------------------
# 1. Home page (default route)
# ---------------------------------------------------------------------------
at = AppTest.from_file(APP_PATH, default_timeout=60)
at.run()
check("app.py boots with no exception", not at.exception,
      str([e.value for e in at.exception]))
check("Home hero renders", len(at.markdown) > 0)

# ---------------------------------------------------------------------------
# 2. Assessment page: case-study mode, run JBS Foods
# ---------------------------------------------------------------------------
at2 = AppTest.from_file(APP_PATH, default_timeout=60)
at2.run()
at2.switch_page("pages/1_Assessment.py")
at2.run()
check("Assessment page loads", not at2.exception,
      str([e.value for e in at2.exception]))

radio = at2.radio[0]
check("Mode radio defaults to case study", radio.value == "Select a case study")

case_boxes = [sb for sb in at2.selectbox if "JBS Foods" in list(sb.options)]
check("Case study dropdown populated", len(case_boxes) == 1)
case_box = case_boxes[0]
case_box.set_value("JBS Foods").run()

run_btn = [b for b in at2.button if b.label == "Run Assessment"]
check("Run Assessment button present", len(run_btn) == 1)
if run_btn:
    run_btn[0].click().run()
    check("Assessment runs without exception", not at2.exception,
          str([e.value for e in at2.exception]))
    check("Result stored in session state", at2.session_state["last_result"] is not None)

    # st.switch_page may or may not auto-follow in AppTest; navigate explicitly
    at2.switch_page("pages/2_Results.py")
    at2.run()
    check("Results page loads", not at2.exception,
          str([e.value for e in at2.exception]))

    metrics = [m.label for m in at2.metric]
    check("ImpactScore metric shown", any("ImpactScore" in m for m in metrics), str(metrics))
    check("Component metrics shown (3 breakdown cards)", len(metrics) >= 4, str(metrics))
    check("Markdown report rendered", len(at2.markdown) >= 4)
    dl_labels = [d.label for d in at2.download_button]
    check("Markdown download offered", any("Markdown" in l for l in dl_labels), str(dl_labels))
    check("PDF download offered", any("PDF" in l for l in dl_labels), str(dl_labels))

# ---------------------------------------------------------------------------
# 3. Results page with no session -> friendly empty state, no crash
# ---------------------------------------------------------------------------
at3 = AppTest.from_file(APP_PATH, default_timeout=60)
at3.run()
at3.switch_page("pages/2_Results.py")
at3.run()
check("Results empty state safe", not at3.exception,
      str([e.value for e in at3.exception]))

# ---------------------------------------------------------------------------
# 4. Graphs + About pages via real navigation
# ---------------------------------------------------------------------------
for page_path, name in [("pages/3_Graphs.py", "Graphs"), ("pages/4_About.py", "About")]:
    atp = AppTest.from_file(APP_PATH, default_timeout=90)
    atp.run()
    atp.switch_page(page_path)
    atp.run()
    check(f"{name} page loads", not atp.exception,
          str([e.value for e in atp.exception]))

# ---------------------------------------------------------------------------
print("---")
if failures:
    print(f"{len(failures)} failure(s): {failures}")
    sys.exit(1)
print("ALL E2E CHECKS PASSED")
