# Use the official lightweight Python image
FROM python:3.11-slim

# Set the working directory in the container
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the Python script into the container
COPY main.py .
COPY privatellm ./privatellm

# Run the API server
EXPOSE 8000
CMD ["uvicorn", "privatellm.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
