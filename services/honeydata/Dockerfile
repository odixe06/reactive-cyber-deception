# Fake-data service of the deceptive clone generator (LLM honeydata). Build context: repo root.
FROM python:3.11-slim
RUN pip install --no-cache-dir google-genai==2.31.0 groq==1.7.0 openai==3.35.1 Faker==40.43.0 ftfy==6.3.1 \
        fastapi==0.156.1 uvicorn==0.54.0 pydantic==2.14.1 python-dotenv==1.2.4 numpy==2.4.6
WORKDIR /app
COPY rcd/__init__.py /app/rcd/__init__.py
COPY rcd/honeydata/ /app/rcd/honeydata/
EXPOSE 8000
CMD ["uvicorn", "rcd.honeydata.service:app", "--host", "0.0.0.0", "--port", "8000"]
