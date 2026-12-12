PY ?= python3

.PHONY: selftest test arms report lint
selftest:            ## prove every case: empty -> oracle False, solution -> True
	$(PY) -u selftest_cases.py

test:                ## unit tests for oracle + scorer
	$(PY) -m pytest -q

arms:                ## run all arms (needs OPENROUTER key + network)
	@echo "usage: make arms KEY=/path/to/key CASES=cases_v3.jsonl"
	$(PY) runner.py --cases $(or $(CASES),cases_v3.jsonl) --arm A --out results_A.jsonl --key $(KEY)
	$(PY) runner.py --cases $(or $(CASES),cases_v3.jsonl) --arm B --out results_B.jsonl --key $(KEY)
	$(PY) runner.py --cases $(or $(CASES),cases_v3.jsonl) --arm C --out results_C.jsonl --key $(KEY)
	$(PY) runner.py --cases $(or $(CASES),cases_v3.jsonl) --arm D --out results_D.jsonl --key $(KEY)
	$(PY) runner.py --cases $(or $(CASES),cases_v3.jsonl) --arm E --out results_E.jsonl --key $(KEY)

report:              ## A vs B table
	$(PY) report.py --a results_A.jsonl --b results_B.jsonl
