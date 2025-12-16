#!/bin/bash

# build project
npm run build

# start project based on environment
echo "Running for environment $ENVIRONMENT"
if [ "$ENVIRONMENT" = "DEV" ]; then
    npm run dev
else
    npm start
fi
