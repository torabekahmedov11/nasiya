import logging
from config import ESKIZ_EMAIL, ESKIZ_PASSWORD

# This is a stub for the Eskiz API to be implemented later when credentials are provided
class EskizSMSGateway:
    def __init__(self, email: str, password: str):
        self.email = email
        self.password = password
        self.token = None
        self._authenticate()
        
    def _authenticate(self):
        # Stub: send request to login endpoint
        # Example: response = requests.post("https://notify.eskiz.uz/api/auth/login", data={'email': self.email, 'password': self.password})
        if self.email and self.password:
            self.token = "dummy_token"
            logging.info("Authenticated with Eskiz Gateway.")
        else:
            logging.warning("Eskiz credentials missing. Running in stub mode.")
            
    def send_sms(self, phone: str, message: str) -> bool:
        if not self.token:
            logging.info(f"[STUB] Token is missing. Simulating sending SMS to {phone}: {message}")
            return True
            
        logging.info(f"[STUB] Sending real SMS to {phone}: {message}")
        # Real send request: 
        # headers = {'Authorization': f'Bearer {self.token}'}
        # data = {'mobile_phone': phone.replace('+', ''), 'message': message, 'from': '4546'}
        # response = requests.post("https://notify.eskiz.uz/api/message/sms/send", headers=headers, data=data)
        
        return True

eskiz_gateway = EskizSMSGateway(ESKIZ_EMAIL, ESKIZ_PASSWORD)
