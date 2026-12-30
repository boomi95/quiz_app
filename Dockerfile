# Start with a small Linux computer that already has Python
FROM python:3.13-slim

# Work inside a folder called /app
WORKDIR /app

# Install the packages
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the app
COPY app.py .
COPY question_bank.py .
COPY templates templates

# Start the app when the container runs
CMD ["gunicorn", "app:app", "--bind", "0.0.0.0:5005", "--workers", "1", "--threads", "8"]