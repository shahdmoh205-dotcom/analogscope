# AnalogScope. Needs: python3, ngspice (apt install ngspice), pip install -r requirements.txt -r requirements-dev.txt
#   make test       run the 40 automated tests (needs ngspice)
#   make report     re-simulate everything and rewrite reports/ (CSV, Excel, Markdown, PNG)
#   make golden     regenerate tests/golden/nominal_metrics.json (deliberate; review the diff!)
#   make mutation   seed 10 deliberate bugs into a temp copy and check the tests catch them
#   make diagrams   redraw docs/figures/*.png
#   make octave     run the MATLAB/Octave cross-check (needs GNU Octave or MATLAB)
#   make app        start the Streamlit dashboard
PY ?= python3

test:
	$(PY) -m pytest -q -p no:cacheprovider tests

report:
	$(PY) -m analogscope.report reports

golden:
	$(PY) scripts/update_golden.py

mutation:
	$(PY) scripts/mutation_check.py

diagrams:
	$(PY) scripts/make_diagrams.py

octave: report
	cd matlab && octave-cli --no-gui --quiet --eval run_all

app:
	streamlit run streamlit_app.py

.PHONY: test report golden mutation diagrams octave app
