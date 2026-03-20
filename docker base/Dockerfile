FROM mcr.microsoft.com/playwright/python:v1.44.0-jammy

RUN pip install playwright

RUN python -m playwright install --with-deps

WORKDIR /app

CMD ["python"]
