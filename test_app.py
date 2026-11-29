from streamlit.testing.v1 import AppTest
at = AppTest.from_file("app.py", default_timeout=120).run()
assert not at.exception, at.exception
print("default OK | metrics:", [(m.label, m.value, m.delta) for m in at.metric])
print("warnings:", [w.value[:90] for w in at.warning], "| success:", [s.value[:50] for s in at.success])
# Empty-filter guard
at.multiselect[0].set_value([]).run()
assert not at.exception and at.warning, "empty guard failed"
print("empty-state OK:", at.warning[0].value)
# Giza filter
at.multiselect[0].set_value(["Giza"]).run()
assert not at.exception
print("Giza:", [w.value[:120] for w in at.warning])
import datetime as dt
at.multiselect[0].set_value(["Giza"])
at.date_input[0].set_value((dt.date(2026,1,1), dt.date(2026,3,31))).run()
assert not at.exception
print("Giza Q1-2026 alert:", [w.value for w in at.warning])
