# Centralized Logging Strategy

## Overview

This application uses a centralized logging approach to ensure consistent logging across all classes and modules. The logging system is configured once during application startup and provides standardized logging for all components.

## Architecture

### Core Components

1. **`app/utils/logger.py`** - Central logging configuration module
2. **`run.py`** - Application initialization with logging setup
3. **Service Classes** - Use the centralized logger instance

### Configuration

The logging system is configured with:
- **Format**: `%(asctime)s [%(levelname)s] %(name)s: %(message)s`
- **Date Format**: `%Y-%m-%d %H:%M:%S`
- **Default Level**: `INFO` (configurable via `LOG_LEVEL` environment variable)
- **Handler**: Console output (stdout)

## Usage

### In Application Initialization (`run.py`)

```python
from app.utils.logger import setup_application_logging, get_logger

# Setup logging FIRST during app initialization
logger = setup_application_logging()

# Use logger throughout run.py
logger.info("✓ Service connected")
logger.warning("!!! Service not available")
logger.error("!!! Service failed: {error}")
```

### In Service Classes

```python
from app.utils.logger import get_logger

class MyService:
    def __init__(self):
        # Initialize logger for this specific class
        self.logger = get_logger(self.__class__.__name__)

    def some_method(self):
        self.logger.info("Processing started")
        try:
            # Do work
            self.logger.debug("Processing step completed")
        except Exception as e:
            self.logger.error(f"Processing failed: {e}")
```

### In Route Handlers

```python
from app.utils.logger import get_logger

# Module-level logger
logger = get_logger(__name__)

@api.route("/endpoint")
def my_endpoint():
    logger.info("Endpoint called")
    try:
        # Handle request
        logger.debug("Request processed successfully")
    except Exception as e:
        logger.error(f"Request failed: {e}")
```

## Log Levels

- **DEBUG**: Detailed diagnostic information (disabled by default)
- **INFO**: General information about application flow
- **WARNING**: Warning messages for non-critical issues
- **ERROR**: Error messages for failures that don't stop the application
- **CRITICAL**: Critical errors that may cause application to stop

## Environment Configuration

Control logging behavior with environment variables:

```bash
# Set log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
LOG_LEVEL=INFO

# In Docker Compose
environment:
  - LOG_LEVEL=DEBUG
```

## Benefits

✅ **Consistent Format**: All log messages follow the same format
✅ **Centralized Configuration**: Single place to modify logging behavior
✅ **Contextual Information**: Logger names show which class/module generated the message
✅ **Environment Control**: Easy to adjust log levels per environment
✅ **Performance**: Lazy initialization of loggers
✅ **Thread Safe**: Built on Python's logging module which is thread-safe

## Migration from Print Statements

### Before (Print Statements)
```python
print(f"Processing {filename}", flush=True)
print(f"Error occurred: {e}", flush=True)
```

### After (Proper Logging)
```python
self.logger.info(f"Processing {filename}")
self.logger.error(f"Error occurred: {e}")
```

## Best Practices

1. **Use appropriate log levels**: INFO for normal flow, WARNING for issues, ERROR for failures
2. **Include context**: Add relevant variables and identifiers to log messages
3. **Avoid sensitive data**: Don't log passwords, tokens, or personal information
4. **Use structured logging**: Include key-value pairs for searchability
5. **Handle exceptions**: Log exceptions with proper context and stack traces

## Examples

### Service Initialization
```python
self.logger.info("✓ Service initialized successfully")
self.logger.warning("! Service partially initialized")
self.logger.error("!!! Service initialization failed")
```

### Request Processing
```python
self.logger.info(f"Processing request for user: {user_id}")
self.logger.debug(f"Request payload: {payload}")
self.logger.error(f"Request validation failed: {validation_errors}")
```

### External Service Calls
```python
self.logger.info(f"Calling external API: {api_endpoint}")
self.logger.warning(f"API response delayed: {response_time}ms")
self.logger.error(f"API call failed: {status_code} - {error_message}")
```

This centralized approach ensures consistent, maintainable, and configurable logging throughout the entire application.
