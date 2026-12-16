.PHONY: test compile wiki wiki-check site site-check check

test:
	python3 -m pytest scubadive/tests -q

compile:
	python3 -m compileall -q scubadive

wiki:
	python3 tools/build_wiki.py

wiki-check:
	python3 tools/build_wiki.py --check

site:
	python3 tools/build_site.py

site-check:
	python3 tools/build_site.py --check

check: test compile wiki-check site-check
