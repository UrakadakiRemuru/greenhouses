FROM python:3.13-slim

WORKDIR /app/

COPY requirements.txt /app/

RUN apt-get update && apt-get install -y build-essential \
    && pip install --upgrade pip \
    && pip install -r requirements.txt

EXPOSE 8001

CMD ["uvicorn", "greenhouse_emulator.app:app", "--host", "0.0.0.0", "--port", "8001", "--reload"]