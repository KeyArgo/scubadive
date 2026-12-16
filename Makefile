.PHONY: test compile wiki wiki-check check

test:
	python3 -m pytest skydive/tests -q

compile:
	python3 -m compileall -q skydive

wiki:
	python3 tools/build_wiki.py

wiki-check:
	python3 tools/build_wiki.py --check

check: test compile wiki-check
