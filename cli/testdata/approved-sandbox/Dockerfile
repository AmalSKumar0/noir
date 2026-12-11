FROM python:3.13-slim
RUN python -m pip install --no-cache-dir pytest==8.4.2
COPY conftest.py /fixtures/conftest.py
USER 65534:65534
