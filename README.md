# Apple Recovery Service

A FastAPI-based service for retrieving Apple ID account information through Apple's iForgot recovery system. This service provides a standardized interface to check Apple ID account status, recovery options, and account details.

## 🚀 Overview

The Apple Recovery Service allows you to programmatically check Apple ID account information by leveraging Apple's official account recovery flow. It handles CAPTCHA solving, session management, and response parsing to provide structured account data.

### Key Features
- ✅ Apple ID account lookup via email or phone
- ✅ Automated CAPTCHA solving using 2Captcha
- ✅ Session management with proper cookie handling
- ✅ Structured response format (Sfera standard)
- ✅ Support for multiple queries in single request
- ✅ Comprehensive error handling with Apple service codes

## 📁 Project Structure check program tree

```
apple-recovery-service/
├── src/
│   ├── api/
│   │   ├── controllers/
│   │   │   └── search_controller.py      # Main search logic controller
│   │   └── v1/
│   │       ├── endpoints/
│   │       │   └── search.py             # FastAPI route handlers
│   │       └── models/
│   │           └── response.py           # Pydantic response models
│   ├── core/
│   │   ├── config.py                     # Application configuration
│   │   └── logging.py                    # Logging configuration
│   ├── domain/
│   │   ├── entities/
│   │   │   ├── apple_account.py          # Apple account entity
│   │   │   └── captcha_task.py           # CAPTCHA task entity
│   │   ├── exceptions/
│   │   │   └── apple_exceptions.py       # Domain-specific exceptions
│   │   ├── repositories/
│   │   │   └── session_repository.py     # Session storage
│   │   ├── services/
│   │   │   ├── apple_search_service.py   # Core search service
│   │   │   └── captcha_service.py        # CAPTCHA solving service
│   │   └── value_objects/
│   │       ├── email.py                  # Email value object
│   │       └── phone.py                  # Phone value object
│   └── infrastructure/
│       ├── http/
│       │   ├── apple_client.py           # Apple HTTP client
│       │   └── captcha_client.py         # 2Captcha API client
│       └── parsers/
│           └── apple_parser.py           # Apple response parser
├── main.py                              # FastAPI application entry point
├── requirements.txt                     # Python dependencies
└── .env                                # Environment configuration
```
## ⚙️ Configuration

### Environment Variables
Create `.env`, `.env.dev`, or `.env.prod`:

```env
# Application Mode
MODE=dev
DEBUG=False

# Apple Service URLs
APPLE_BASE_URL=https://iforgot.apple.com
APPLE_FORM_URL=https://iforgot.apple.com/password/verify/appleid
APPLE_CAPTCHA_URL=https://iforgot.apple.com/captcha

# CAPTCHA Service (2Captcha)
CAPTCHA_SERVICE_URL=https://api.2captcha.com
CAPTCHA_PROVIDER=2captcha
CAPTCHA_SOURCE=apple-recovery
CAPTCHA_API_KEY=your_2captcha_api_key_here
CAPTCHA_TIMEOUT=200

# Timeouts
TASK_TIMEOUT=500
CAPTCHA_SOLUTION_LIFETIME=180

# Validator Service (Optional)
VALIDATOR_URL=http://validator-service/api/vl/validate
```

## 🛠️ Installation & Setup
# 🐳 Running with Docker (recommended for stability)

## Development

```bash
docker-compose -f docker-compose.dev.yml build
docker-compose -f docker-compose.dev.yml up
# or detached:
docker-compose -f docker-compose.dev.yml up -d
```

## Production

```bash
docker-compose -f docker-compose.prod.yml build
docker-compose -f docker-compose.prod.yml up
# or detached:
docker-compose -f docker-compose.prod.yml up -d
```

---
### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env with your configuration
```

### 3. Run the Service
```bash
# Development mode
MODE=dev uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Production mode
MODE=prod uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```
### 4. Root Endpoint

### **GET /**

Returns metadata and available API routes.

### Response

```json
{
  "service": "apple-recovery-api-dev",
  "version": "v1.0.0",
  "status": "running",
  "docs": "/docs",
  "health": "/health",
  "endpoints": {
    "search": "http://localhost:8000/api/v1/search"
  }
}
```

---
### 5. Access API Documentation
```
http://localhost:8000/docs
```



## 🔧 API Documentation

### Base URL
```
http://localhost:8000/api/v1
```

### 1. Search Endpoint

**POST** `/search`

Search for Apple ID information using email addresses or phone numbers.

#### Request Payload
```json
{
  "queries": [
    "user@example.com",
    "+79161234567",
    "89161234567"
  ]
}
```

#### Response Format
```json
{
  "results": [
    {
      "headers": {
        "sender": "apple-recovery-service"
      },
      "body": {
        "original_query": "user@example.com",
        "account_found": true,
        "account_data": {
          "result": "'user@example.com' является AppleID",
          "result_code": "FOUND",
          "locked": "Нет",
          "auth": "Двухфакторная Аутентификация",
          "paid": "Да",
          "multi_email": "Нет",
          "not_active": "Нет",
          "phone": "+7916*****67",
          "email": "u****@e*****.com",
          "timestamp": 1700000000
        }
      },
      "extra": {
        "service": "apple_recovery",
        "result_code": "FOUND",
        "timestamp": 1700000000
      }
    }
  ]
}
```

### 2. Health Check

**GET** `/health`

Check service status and availability.

#### Response
```json
{
  "status": "healthy",
  "service": "apple-recovery",
  "timestamp": 1700000000
}
```

## 📊 Response Types

### Successful Account Found
```json
{
  "headers": {"sender": "apple-recovery-service"},
  "body": {
    "original_query": "user@example.com",
    "account_found": true,
    "account_data": {
      "result": "'user@example.com' является AppleID",
      "result_code": "FOUND",
      "locked": "Да/Нет",
      "auth": "Двухфакторная Аутентификация/Только пароль",
      "paid": "Да/Нет", 
      "multi_email": "Да/Нет",
      "not_active": "Да/Нет",
      "phone": "masked phone",
      "email": "masked email",
      "timestamp": 1700000000
    }
  },
  "extra": {
    "service": "apple_recovery",
    "result_code": "FOUND",
    "timestamp": 1700000000
  }
}
```

### Account Not Found
```json
{
  "headers": {"sender": "apple-recovery-service"},
  "body": {
    "original_query": "nonexistent@example.com",
    "account_found": false,
    "message": "Apple ID not found or not supported",
    "apple_error_code": "appleIdNotSupported",
    "apple_error_message": "Аккаунт Apple недействителен или не поддерживается."
  },
  "extra": {
    "service": "apple_recovery", 
    "result_code": "NOT_FOUND",
    "error_code": 204,
    "apple_error_details": {
      "apple_error_code": "appleIdNotSupported",
      "apple_error_message": "Аккаунт Apple недействителен или не поддерживается."
    }
  }
}
```

### CAPTCHA Error
```json
{
  "headers": {"sender": "apple-recovery-service"},
  "body": {
    "original_query": "user@example.com",
    "account_found": false,
    "error": "CAPTCHA solution was incorrect",
    "error_code": 526,
    "apple_error_code": "captchaAnswer.Invalid",
    "apple_error_message": "Для продолжения введите символы, которые видите или слышите."
  },
  "extra": {
    "service": "apple_recovery",
    "error_type": "SessionCaptchaDecodeError",
    "error_code": 526
  }
}
```

### Service Error
```json
{
  "headers": {"sender": "apple-recovery-service"},
  "body": {
    "original_query": "user@example.com",
    "account_found": false,
    "error": "Apple service error occurred",
    "error_code": 530,
    "apple_error_code": "web.generic.error.message",
    "apple_error_message": "Ваш запрос не может быть выполнен из-за возникшей ошибки. Повторите попытку позже."
  },
  "extra": {
    "service": "apple_recovery",
    "error_type": "SourceError", 
    "error_code": 530
  }
}
```



## 🔍 Usage Examples

### Python Client
```python
import asyncio
import aiohttp
import json

async def search_apple_ids():
    async with aiohttp.ClientSession() as session:
        payload = {
            "queries": [
                "user@example.com",
                "+79161234567"
            ]
        }
        
        async with session.post(
            "http://localhost:8000/api/v1/search",
            json=payload
        ) as response:
            result = await response.json()
            return result

# Run the search
result = asyncio.run(search_apple_ids())
print(json.dumps(result, indent=2))
```

### cURL Example
```bash
curl -X POST "http://localhost:8000/api/v1/search" \
  -H "Content-Type: application/json" \
  -d '{
    "queries": [
      "user@example.com",
      "+79161234567"
    ]
  }'
```

## 🎯 Error Codes

| Code | Description | Recommended Action |
|------|-------------|-------------------|
| 200 | Success | - |
| 204 | Account not found | Valid business case, no retry needed |
| 510 | Timeout error | Retry with backoff |
| 526 | CAPTCHA decode error | Retry with new session |
| 527 | Source parse error | Check response format, retry |
| 530 | Apple service error | Wait and retry later |
| 599 | Unknown error | Investigate logs |

## 📝 Notes

- **Rate Limiting**: Be mindful of Apple's rate limits. Use appropriate delays between requests
- **CAPTCHA Costs**: Each search incurs 2Captcha API costs
- **Session Reuse**: Sessions are reused for multiple searches within the CAPTCHA lifetime (3 minutes)
- **Data Masking**: Phone numbers and emails in responses are partially masked for privacy
- **Validation**: Input validation supports both Russian phone formats and international formats

## 🐛 Troubleshooting

### Common Issues

1. **CAPTCHA failures**: Check 2Captcha API key and balance
2. **Timeout errors**: Increase `TASK_TIMEOUT` in configuration
3. **Session errors**: Service automatically recreates expired sessions
4. **Apple blocking**: Use proxies (not implemented in current version)

### Logs
Check application logs at `src/logs/apple_recovery.log` for detailed debugging information.
