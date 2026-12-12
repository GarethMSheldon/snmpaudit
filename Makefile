.PHONY: install test dummy demo clean

install:
	pip install -e ".[dev]"

test:
	pytest -q

dummy:
	python scripts/make_dummy_data.py

demo:
	python -m snmpaudit demo

clean:
	rm -rf build dist *.egg-info .pytest_cache reports
