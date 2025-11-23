FROM python:3.13-slim

WORKDIR /app/

COPY requirements.txt /app/

RUN apt-get update && apt-get install -y build-essential \
    && pip install --upgrade pip \
    && pip install -r requirements.txt

EXPOSE 8002

CMD ["uvicorn", "evaluation_emulator.app:app", "--host", "0.0.0.0", "--port", "8002", "--reload"]