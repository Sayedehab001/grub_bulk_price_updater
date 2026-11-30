from __future__ import annotations

from typing import Optional

try:
    import jwt
except ImportError:
    jwt = None


class TokenValidationResult:
    def __init__(self, is_valid: bool, actual_email: Optional[str],
                 expected_email: str, claims: Optional[dict], error: Optional[str]):
        self.is_valid = is_valid
        self.actual_email = actual_email
        self.expected_email = expected_email
        self.claims = claims
        self.error = error


class TokenValidator:
    @staticmethod
    def validate(token: str, partner_id: str, email: str) -> TokenValidationResult:
        expected_email = f"{partner_id}_{email}"
        if jwt is None:
            return TokenValidationResult(False, None, expected_email, None, "PyJWT is not installed. Run: pip install PyJWT")

        try:
            claims = jwt.decode(token, options={"verify_signature": False})
        except Exception as exc:
            return TokenValidationResult(False, None, expected_email, None, f"Could not decode token: {exc}")

        actual_email = claims.get("email", "")
        return TokenValidationResult(actual_email == expected_email, actual_email, expected_email, claims, None)
