FROM node:22-alpine AS dashboard
WORKDIR /src
COPY dashboard/package*.json ./
RUN npm ci
COPY dashboard/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY dispatchlens/ ./dispatchlens/
COPY contracts/ ./contracts/
COPY sql/ ./sql/
COPY --from=dashboard /src/dist ./dashboard/dist
RUN useradd --system app
USER app
CMD ["uvicorn", "dispatchlens.app:app", "--host", "0.0.0.0", "--port", "8000"]
