# Leverage the lightweight ver of Node.Js 23
FROM node:23-alpine

# set build time args
ARG TARGET_ENVIRONMENT

# install bash
RUN apk add --no-cache bash dos2unix

# setting work dir for container
WORKDIR /client

# copy source files
COPY src ./src
COPY public ./public

# copy package and config files
COPY package*.json .
COPY next*.ts .
COPY tsconfig.json .

# copy start scripts
COPY start_client.sh .

# install dependencies
RUN npm install

# common port
EXPOSE 3000

# prepare for starting container
RUN echo "Building container for environment: $TARGET_ENVIRONMENT"
ENV ENVIRONMENT="$TARGET_ENVIRONMENT"

# ensure script has correct line endings and is executable
RUN dos2unix start_client.sh && chmod +x start_client.sh

# start container
CMD ["bash", "start_client.sh"]
