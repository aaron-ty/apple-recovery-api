import re
import logging
from typing import Dict, Any, Optional
from pydash import get
from src.domain.exceptions.apple_exceptions import (
    AppleAccountNotFound, 
    SessionCaptchaDecodeError, 
    SourceError,
    SourceParseError
)

class AppleParser:
    """Infrastructure service for parsing Apple responses"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Legacy error codes and messages
        self.not_found_code = "appleIdNotSupported"
        self.not_found_message = "недействителен или не поддерживается."
        self.not_active_message = "неактивен."
        self.captcha_not_accepted_code = "captchaAnswer.Invalid"
        self.captcha_not_accepted_message = "Для продолжения введите символы, которые видите или слышите."
        self.error_code = "web.generic.error.message"
        self.error_message = "Ваш запрос не может быть выполнен из-за возникшей ошибки. Повторите попытку позже."

    async def parse(self, response) -> Dict[str, Any]:
        """Parse Apple response into structured data"""
        try:
            # FIXED: Handle both response objects and raw data
            if isinstance(response, dict):
                response_data = response
                status_code = response.get('status', 200)
            elif hasattr(response, 'json'):
                response_data = await response.json()
                status_code = response.status
            else:
                response_data = response
                status_code = 200
        except Exception as e:
            self.logger.error("Failed to parse Apple response: %s", e)
            raise ValueError("AppleResultParser JSONDecodeError")

        # Remove sstt field as in legacy code
        if response_data and 'sstt' in response_data:
            del response_data['sstt']
            
        self.logger.info("Apple response data: %s, status code: %s", response_data, status_code)

        if not response_data:
            raise ValueError("Empty response from source")
        
        # Extract error details before checking conditions
        error_details = self._extract_error_details(response_data)
        
        # Check for various error conditions
        try:
            self._check_not_found(status_code, response_data)
            self._check_captcha_not_accepted(status_code, response_data)
            self._check_for_errors(status_code, response_data)
        except Exception as e:
            # Attach error details to the exception
            e.error_details = error_details
            raise
        
        if result := self._extract_account_data(response_data):
            return result
            
        self.logger.warning('Input data: "%s", status code: %s', response_data, status_code)
        raise ValueError("SourceParseError - No account data found")

    def _extract_error_details(self, input_data: dict) -> Dict[str, Any]:
        """Extract error details from Apple response"""
        error_details = {}
        
        # Check serviceErrors (capital E)
        service_errors = input_data.get("serviceErrors")
        if service_errors and isinstance(service_errors, list) and len(service_errors) > 0:
            error_details["code"] = service_errors[0].get("code")
            error_details["message"] = service_errors[0].get("message", "").replace("\xa0", " ")
        
        # Check service_errors (underscore)
        service_errors_alt = input_data.get("service_errors")
        if service_errors_alt and isinstance(service_errors_alt, list) and len(service_errors_alt) > 0:
            error_details["code"] = service_errors_alt[0].get("code")
            error_details["message"] = service_errors_alt[0].get("message", "").replace("\xa0", " ")
        
        return error_details
    

    def _check_not_found(self, status_code: int, input_data: dict) -> None:
        """Check for account not found - raise specific exception"""
        if status_code != 200:
            return None
            
        code = get(input_data, "serviceErrors.0.code", "")
        message = get(input_data, "serviceErrors.0.message", "").replace("\xa0", " ")
        
        if self.not_found_code in code and self.not_found_message in message:
            # Extract Apple service error details
            error_details = {
                "apple_error_code": code,
                "apple_error_message": message,
                "service_errors": input_data.get("serviceErrors", [])
            }
            raise AppleAccountNotFound("Apple ID not found or not supported", error_details)

    def _check_captcha_not_accepted(self, status_code: int, input_data: dict) -> None:
        """Check for CAPTCHA errors - raise specific exception"""
        if status_code != 400:
            return None
            
        code = get(input_data, "service_errors.0.code", "")
        message = get(input_data, "service_errors.0.message", "").replace("\xa0", " ")
        
        if (self.captcha_not_accepted_code in code and 
            self.captcha_not_accepted_message in message):
            error_details = {
                "apple_error_code": code,
                "apple_error_message": message,
                "service_errors": input_data.get("service_errors", [])
            }
            raise SessionCaptchaDecodeError("CAPTCHA solution was incorrect", error_details)

    def _check_for_errors(self, status_code: int, input_data: dict) -> None:
        """Check for Apple service errors - raise specific exception"""
        if status_code != 400:
            return None
            
        code = get(input_data, "service_errors.0.code", "")
        message = get(input_data, "service_errors.0.message", "").replace("\xa0", " ")
        
        if self.error_code in code and self.error_message in message:
            error_details = {
                "apple_error_code": code,
                "apple_error_message": message,
                "service_errors": input_data.get("service_errors", [])
            }
            raise SourceError("Apple service error occurred", error_details)
        
        
    def _extract_account_data(self, input_data: dict) -> Dict[str, Any]:
        """Complete legacy data extraction logic"""
        result: Dict[str, Any] = {}

        name = get(input_data, "name", "") or get(input_data, "account.name", "")
        not_active = self.not_active_message in get(
            input_data, "service_errors.0.message", ""
        )
        birthday_check = get(input_data, "dateLayout")
        reset_password = "reset_password" in str(get(input_data, "recoveryOptions.0", ""))
        
        if name or not_active or birthday_check or reset_password:
            result["result"] = f"'{name}' является AppleID" if name else "Найден"
            result["result_code"] = "FOUND"
            result["not_active"] = self._cast_data(not_active)

        if self._is_hidden_phone(name):
            result["phone"] = self._prepare_phone_or_email(name)

        if self._is_hidden_email(name):
            result["email"] = self._prepare_phone_or_email(name)

        if phone := get(input_data, "trustedPhones.0.number"):
            prepared_phone = self._prepare_phone_or_email(phone)
            if "phone" in result:
                result["phone"] = f'{result["phone"]}, {prepared_phone}'
            else:
                result["phone"] = prepared_phone

        if email := get(input_data, "emailAddress"):
            prepared_email = self._prepare_phone_or_email(email)
            if "email" in result:
                result["email"] = f'{result["email"]}, {prepared_email}'
            else:
                result["email"] = prepared_email

        multi_email = bool(get(input_data, "multipleEmails"))
        result["multi_email"] = self._cast_data(multi_email)

        locked = bool(get(input_data, "supportsUnlock"))
        result["locked"] = self._cast_data(locked)

        auth = get(input_data, "is2FAEligible")
        result["auth"] = "Двухфакторная Аутентификация" if auth else "Только пароль"

        paid = bool(get(input_data, "paidAccount"))
        result["paid"] = self._cast_data(paid)

        return result

    @staticmethod
    def _cast_data(data: bool) -> str:
        return "Да" if data else "Нет"

    @staticmethod
    def _prepare_phone_or_email(phone_or_email: str) -> str:
        prepared = re.sub(r"[\(\)\-\s]", "", phone_or_email)
        return re.sub(r"•", "*", prepared)

    @staticmethod
    def _is_hidden_phone(phone: str) -> bool:
        if "•" not in phone:
            return False
        return bool(re.findall(r"[\d•] \([\d•]{3}\) [\d•]{3}-[\d•]{2}-[\d•]{2}", phone))

    @staticmethod
    def _is_hidden_email(email: str) -> bool:
        if "•" not in email:
            return False
        return bool(re.findall(r"[\w.+-•]+@[\w.+-•]+", email))

    def was_captcha_correct(self, parsed_data: Dict[str, Any]) -> bool:
        """Determine if CAPTCHA was correct based on presence of valid data"""
        return bool(parsed_data.get("result_code") == "FOUND" and parsed_data.get("result"))