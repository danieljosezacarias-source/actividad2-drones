.PHONY: run test
run:
	python main.py
test:
	python -m unittest discover -s tests -v
