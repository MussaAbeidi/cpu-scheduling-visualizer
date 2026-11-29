PYTHON = python3
PIP = pip3

install:
	$(PIP) install -r requirements.txt

clean:
	rm -rf __pycache__