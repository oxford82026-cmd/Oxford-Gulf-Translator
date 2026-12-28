FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 tesseract-ocr tesseract-ocr-ara tesseract-ocr-eng && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
COPY patch_argos.py .
COPY install_default_models.py .
ENV ARGOS_CHUNK_TYPE=MINISBD
ENV ARGOS_DEVICE_TYPE=cpu
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir --no-deps argostranslate==1.11.0 && python patch_argos.py && python install_default_models.py
COPY app ./app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
