VENV		= .venv
PYTHON		= $(VENV)/bin/python3
PIP			= $(PYTHON) -m pip
PORT		= 5000

all: install run

$(VENV):
	python3 -m venv $(VENV)

install: $(VENV)
	$(PIP) install -q -r requirements.txt

fetch: install
	$(PYTHON) scripts/fetch_data.py

patch: install
	$(PYTHON) scripts/patch_tags.py

catalog:
	python3 scripts/build_catalog.py

check: install
	$(PYTHON) scripts/check_paths.py

golden: install
	$(PYTHON) scripts/golden_path.py

run: install
	$(PYTHON) app.py

clean:
	rm -rf $(VENV)
	find . -type d -name __pycache__ -exec rm -rf {} +

fclean: clean
	rm -f data/data.json

re: clean all

.PHONY: all install fetch patch catalog check golden run clean fclean re
