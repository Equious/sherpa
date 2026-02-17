"""Extract and normalize location data from application responses"""
import re
from typing import Optional, Dict, List
import pycountry


class LocationExtractor:
    """Extract country/city information from text responses"""

    def __init__(self):
        # Common country name variations and their standard codes
        self.country_aliases = {
            'usa': 'US',
            'united states': 'US',
            'america': 'US',
            'uk': 'GB',
            'united kingdom': 'GB',
            'uae': 'AE',
            'nigeria': 'NG',
            'canada': 'CA',
            'india': 'IN',
            'germany': 'DE',
            'france': 'FR',
            'spain': 'ES',
            'italy': 'IT',
            'brazil': 'BR',
            'argentina': 'AR',
            'mexico': 'MX',
            'australia': 'AU',
            'japan': 'JP',
            'china': 'CN',
            'south korea': 'KR',
            'singapore': 'SG',
            'netherlands': 'NL',
            'switzerland': 'CH',
            'sweden': 'SE',
            'norway': 'NO',
            'denmark': 'DK',
            'finland': 'FI',
            'poland': 'PL',
            'portugal': 'PT',
            'greece': 'GR',
            'turkey': 'TR',
            'south africa': 'ZA',
            'egypt': 'EG',
            'kenya': 'KE',
            'ghana': 'GH',
            'ethiopia': 'ET',
            'pakistan': 'PK',
            'bangladesh': 'BD',
            'indonesia': 'ID',
            'philippines': 'PH',
            'vietnam': 'VN',
            'thailand': 'TH',
            'malaysia': 'MY',
        }

    def extract_country(self, text: str) -> Optional[str]:
        """
        Extract country name from text response.
        Returns ISO 3166-1 alpha-2 country code or None.
        """
        if not text or not isinstance(text, str):
            return None

        text_lower = text.lower()

        # Check for known country aliases
        for alias, code in self.country_aliases.items():
            if alias in text_lower:
                return code

        # Try to find any pycountry recognized country
        try:
            for country in pycountry.countries:
                if country.name.lower() in text_lower:
                    return country.alpha_2
                if hasattr(country, 'official_name') and country.official_name.lower() in text_lower:
                    return country.alpha_2
        except Exception:
            pass

        return None

    def get_country_name(self, country_code: str) -> str:
        """Get full country name from ISO code"""
        try:
            country = pycountry.countries.get(alpha_2=country_code)
            return country.name if country else country_code
        except Exception:
            return country_code

    def extract_city(self, text: str) -> Optional[str]:
        """
        Extract city name from text response.
        This is a simple regex-based approach looking for common patterns.
        """
        if not text or not isinstance(text, str):
            return None

        # Look for patterns like "in [City]" or "[City], [Country]"
        patterns = [
            r'in ([A-Z][a-z]+(?:\s[A-Z][a-z]+)?),',  # "in Lagos,"
            r'based in ([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)',  # "based in Lagos"
            r'from ([A-Z][a-z]+(?:\s[A-Z][a-z]+)?),',  # "from Lagos,"
            r'(?:city of|town of)\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)',  # "city of Lagos"
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)

        return None

    def extract_location_info(self, text: str) -> Dict[str, Optional[str]]:
        """
        Extract both country and city from text.
        Returns dict with 'country_code', 'country_name', and 'city'.
        """
        country_code = self.extract_country(text)
        country_name = self.get_country_name(country_code) if country_code else None
        city = self.extract_city(text)

        return {
            'country_code': country_code,
            'country_name': country_name,
            'city': city
        }
