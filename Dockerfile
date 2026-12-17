FROM python:3.12-slim
RUN pip install --no-cache-dir pillow==12.2.0 numpy opencv-python-headless scikit-learn matplotlib
ENV FONT_DIR=/fonts/ PYTHONDONTWRITEBYTECODE=1
WORKDIR /work
CMD ["sh", "-c", "python test_forensik.py && python run_eval.py data_docker results_docker && python make_figures.py data_docker results_docker && pip freeze > results_docker/pip_freeze.txt && python --version > results_docker/python_version.txt"]
