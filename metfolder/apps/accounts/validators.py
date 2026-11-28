import re
from django.core.exceptions import ValidationError


class ComplexPasswordValidator:
    """8+ characters with upper case, lower case, a number and a symbol."""
    def validate(self, password, user=None):
        ok = (len(password) >= 8 and re.search(r"[A-Z]", password) and re.search(r"[a-z]", password)
              and re.search(r"\d", password) and re.search(r"[^A-Za-z0-9]", password))
        if not ok:
            raise ValidationError("Use 8+ characters with upper case, lower case, a number and a symbol.",
                                  code="password_too_simple")

    def get_help_text(self):
        return "Your password needs 8+ characters with upper case, lower case, a number and a symbol."
