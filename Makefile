install:
	python -m pip install -r requirements.txt

run:
	python -m streamlit run app.py

# Ensuring that python always finds our src/ folder cleanly and -v is used to print each test with PASSED next to it
test:
	python -m pytest -v 

# For Windows & Mac: -c runs as a inline python code, importing shell utilities, for p in (path1, path2, ...), remove the tree p, skips missing folders
clean: 
	python -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ('__pycache__', 'src/__pycache__', 'tests/__pycache__', '.pytest_cache')]"
