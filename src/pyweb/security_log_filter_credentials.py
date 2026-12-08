import logging,re
class CredentialFilter(logging.Filter):
    def filter(self,record):
        message=record.getMessage()
        message=re.sub(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+","Bearer [REDACTED]",message)
        record.msg=message
        record.args=()
        return True
