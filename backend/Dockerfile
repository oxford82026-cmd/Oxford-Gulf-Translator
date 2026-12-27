FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir --no-deps argostranslate==1.11.1\nENV ARGOS_CHUNK_TYPE=NONE\nENV ARGOS_DEVICE_TYPE=cpu
COPY app ./app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
