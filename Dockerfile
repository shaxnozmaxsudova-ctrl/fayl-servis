FROM python:3.12-slim
RUN apt-get update && apt-get install -y libreoffice-writer tesseract-ocr tesseract-ocr-uzb tesseract-ocr-rus && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN pip install fastapi uvicorn python-multipart pillow pypdf pytesseract
COPY app.py .
ENV HOME=/tmp
USER 1000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]
