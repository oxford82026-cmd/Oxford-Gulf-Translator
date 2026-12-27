FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir --no-deps argostranslate==1.11.0 && python -c "from pathlib import Path; import argostranslate; p=Path(argostranslate.__file__).parent/'sbd.py'; s=p.read_text(); s=s.replace('import stanza\\n','try:\\n    import stanza\\nexcept ImportError:\\n    stanza = None\\n').replace('        if self.stanza_pipeline is None:\\n            self.stanza_pipeline = stanza.Pipeline(','        if self.stanza_pipeline is None:\\n            if stanza is None:\\n                raise RuntimeError(\\'Stanza is not installed; configure ARGOS_CHUNK_TYPE=MINISBD\\')\\n            self.stanza_pipeline = stanza.Pipeline('); p.write_text(s)"
ENV ARGOS_CHUNK_TYPE=MINISBD
ENV ARGOS_DEVICE_TYPE=cpu
COPY app ./app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
