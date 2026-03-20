import os
from dotenv import load_dotenv

load_dotenv()

def str_to_bool(value):
    """
    Converts a string value to a boolean.
    """
    
    return str(value).lower() in ("true", "1", "yes", "on")

class Config:
    """
    Loads and stores environment variables with type conversion.
    """
    
    def __init__(self):
        self._vars = {
            "DEBUG_MODE": bool,
            "OPENAI_API_KEY": str,
            "MONGO_URI": str,
        }

        for key, typ in self._vars.items():
            val = os.getenv(key)
            if val is None:
                raise EnvironmentError(f"⚠️ Missing required env var: {key}")

            if typ is bool:
                val = str_to_bool(val)
            elif typ is int:
                val = int(val)
            elif typ is float:
                val = float(val)

            setattr(self, key.lower(), val)

config = Config()
