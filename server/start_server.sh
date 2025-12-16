#!/bin/bash

echo "Running for environment $ENVIRONMENT"

# start project based on environment
if [ "$ENVIRONMENT" = "DEV" ]; then
    python run.py
else
    python wsgi.py
fi
