DESKTOP_UAS = [
    #"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edg/126.0.0.0 Chrome/126.0.0.0 Safari/537.36",
]

STRONG_SELECTORS = [
    'iframe[src*="captcha"]',
    'script[src*="recaptcha"]',
    'script[src*="hcaptcha"]',
    'div.g-recaptcha',
    '[id*="cf-chl-"], [class*="cf-chl-"]',   # Cloudflare challenge
    '#challenge-running, #cf-please-wait',   # Cloudflare interstitial
    '[id*="captcha"], [class*="captcha"]',   # widgets explícitos
    'form[action*="/captcha"]',
]

STRONG_TEXT_REGEX = [
    r"\bverify you are (a )?human\b",
    r"\baccess denied\b",
    r"\battention required\b",
    r"\brotbot check\b",
]

ENSURE_SELECTORS = [
    ".vehicle-card-details-container h2 a",
    "a.button-inven.button3",
]

KNOWN_BRANDS = [
    "Acura", "Alfa Romeo", "Audi", "BMW", "Chevrolet", "Chrysler", "Dodge", "Ford",
    "GMC", "Honda", "Hyundai", "Infiniti", "Jaguar", "Jeep", "Kia", "Land Rover",
    "Lexus", "Mazda", "Mercedes-Benz", "Mini", "Mitsubishi", "Nissan", "Porsche",
    "Ram", "Subaru", "Tesla", "Toyota", "Volkswagen", "Volvo"
]