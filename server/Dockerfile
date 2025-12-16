FROM python:3.13.7-slim

# set build time args
ARG TARGET_ENVIRONMENT

# setting work dir for container
WORKDIR /server

# copy package and config files and install dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# copy source files
COPY app ./app
COPY common ./common
COPY *.py .

# copy start scripts
COPY start_server.sh .

# common port
EXPOSE 5001

# prepare for starting container
RUN echo "Building container for environment: $TARGET_ENVIRONMENT"
ENV ENVIRONMENT="$TARGET_ENVIRONMENT"

# Ensure script has correct line endings and is executable
RUN apt-get update && apt-get install -y dos2unix bash \
    && dos2unix start_server.sh \
    && chmod +x start_server.sh \
    && rm -rf /var/lib/apt/lists/*

# start container
CMD ["bash", "start_server.sh"]
