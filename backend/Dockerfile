# Use a slim Python base image to keep the final image small
FROM python:3.12-slim

WORKDIR /app

# Install dependencies first so Docker can cache this layer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application source
COPY . .

# Expose the port uvicorn will listen on inside the container
EXPOSE 8000

# Start the ASGI server on all interfaces (0.0.0.0) so Kubernetes can reach it
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

