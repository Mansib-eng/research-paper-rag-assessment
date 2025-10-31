# 1. Start from an official Python 3.11 slim image
FROM python:3.11-slim

# 2. Set the working directory inside the container
WORKDIR /app

# 3. Copy the requirements file and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copy our application's source code into the container
COPY ./src ./src
COPY ./sample_papers ./sample_papers
COPY ./frontend ./frontend  

# 5. Expose the port our FastAPI app runs on
EXPOSE 8000

# 6. Define the command to run when the container starts
# We use uvicorn to run the app, accessible from anywhere (0.0.0.0)
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]