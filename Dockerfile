# Use official Python image
FROM python:3.10-slim

# Install system dependencies (for OpenCV)
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements
COPY requirements.txt .

# Install dependencies
# Note: we don't need 'onnxruntime-silicon' in standard Linux Docker. 
# We should filter it out or use standard requirements.
# Let's clean the requirements for Linux usage dynamically or assume standard requirements.txt works if we strip silicon.
# For simplicity, we assume requirements.txt is generic enough, but we might need to remove specific Apple Silicon packages.
RUN sed -i '/onnxruntime-silicon/d' requirements.txt && \
    pip install --no-cache-dir -r requirements.txt

# Copy Code
COPY . .

# Expose ports
# 8000 = API
# 8501 = Streamlit
EXPOSE 8000
EXPOSE 8501

# Copy a start script
COPY start.sh .
RUN chmod +x start.sh

CMD ["./start.sh"]
