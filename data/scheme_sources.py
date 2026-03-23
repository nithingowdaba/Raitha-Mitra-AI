"""
data/scheme_sources.py
Scheme metadata used by the Streamlit UI sidebar.
"""

SCHEME_SOURCES = [
    # Central Government Schemes
    {"scheme_name": "PM-KISAN",      "full_name": "Pradhan Mantri Kisan Samman Nidhi",           "category": "income_support",     "tags": ["cash transfer", "6000 per year", "all farmers", "dbt"]},
    {"scheme_name": "PMFBY",         "full_name": "Pradhan Mantri Fasal Bima Yojana",             "category": "crop_insurance",     "tags": ["crop insurance", "natural disaster", "kharif", "rabi"]},
    {"scheme_name": "KCC",           "full_name": "Kisan Credit Card",                            "category": "agricultural_loan",  "tags": ["loan", "4 percent interest", "crop loan", "working capital"]},
    {"scheme_name": "PMKSY",         "full_name": "Pradhan Mantri Krishi Sinchayee Yojana",       "category": "irrigation",         "tags": ["drip irrigation", "sprinkler", "farm pond", "water"]},
    {"scheme_name": "PM-KUSUM",      "full_name": "PM Kisan Urja Suraksha evam Utthan Mahabhiyan","category": "solar_irrigation",   "tags": ["solar pump", "10 percent farmer", "free electricity"]},
    {"scheme_name": "SMAM",          "full_name": "Sub-Mission on Agricultural Mechanisation",    "category": "farm_equipment",     "tags": ["tractor", "power tiller", "harvester", "equipment"]},
    {"scheme_name": "NHM",           "full_name": "National Horticulture Mission (MIDH)",         "category": "horticulture",       "tags": ["fruits", "vegetables", "flowers", "poly house"]},
    {"scheme_name": "PKVY",          "full_name": "Paramparagat Krishi Vikas Yojana",             "category": "organic_farming",    "tags": ["organic", "natural farming", "pgs certification"]},
    {"scheme_name": "AIF",           "full_name": "Agriculture Infrastructure Fund",              "category": "infrastructure_loan","tags": ["cold storage", "warehouse", "pack house", "loan"]},
    # Karnataka State Schemes
    {"scheme_name": "Krishi_Bhagya", "full_name": "Krishi Bhagya — Farm Pond Scheme",            "category": "irrigation",         "tags": ["farm pond", "rainwater", "rainfed", "80 percent subsidy"]},
    {"scheme_name": "Ganga_Kalyana", "full_name": "Ganga Kalyana Yojana — Free Borewell",         "category": "irrigation",         "tags": ["borewell", "free", "sc st", "minority", "pump set"]},
    {"scheme_name": "Raitha_Siri",   "full_name": "Raitha Siri — Millet Promotion Scheme",       "category": "income_support",     "tags": ["ragi", "millet", "10000 per hectare", "cash incentive"]},
    {"scheme_name": "Bhoochetana",   "full_name": "Bhoochetana — Soil Health Programme",         "category": "soil_health",        "tags": ["soil testing", "free", "micronutrient", "zinc"]},
    {"scheme_name": "Pashu_Bhagya",  "full_name": "Pashu Bhagya — Livestock Development",        "category": "livestock",          "tags": ["dairy", "cow", "buffalo", "sheep", "goat", "poultry"]},
    {"scheme_name": "KA_Mechanisation","full_name":"Karnataka Farm Mechanisation + Seed Subsidy", "category": "farm_equipment",     "tags": ["90 percent sc st", "tractor", "seed subsidy"]},
    {"scheme_name": "Coffee_Board",  "full_name": "Coffee Board of India Schemes",               "category": "plantation",         "tags": ["coffee", "sakleshpur", "replanting", "cgrc"]},
    {"scheme_name": "Crop_Scheme_Index","full_name":"Hassan District — Crop to Scheme Index",    "category": "reference",          "tags": ["hassan", "crop mapping", "all schemes"]},
]

CROP_TO_SCHEMES = {
    "ragi":       ["Raitha_Siri", "PM-KISAN", "PMFBY", "KCC", "Krishi_Bhagya", "Bhoochetana"],
    "paddy":      ["PM-KISAN", "PMFBY", "KCC", "PMKSY", "Bhoochetana"],
    "maize":      ["PM-KISAN", "PMFBY", "KCC", "Bhoochetana"],
    "sugarcane":  ["PM-KISAN", "PMFBY", "KCC", "PMKSY"],
    "coffee":     ["Coffee_Board", "KCC", "PMKSY", "NHM"],
    "arecanut":   ["NHM", "PMKSY", "PM-KUSUM", "KCC", "PMFBY"],
    "pepper":     ["NHM", "KCC", "PMFBY"],
    "cardamom":   ["NHM", "KCC"],
    "coconut":    ["NHM", "PMKSY", "PM-KUSUM"],
    "banana":     ["NHM", "PMKSY", "PMFBY", "KCC"],
    "tomato":     ["NHM", "PMKSY", "PMFBY", "KCC"],
    "onion":      ["NHM", "PMFBY", "PM-KISAN"],
    "groundnut":  ["PM-KISAN", "PMFBY", "KCC", "Bhoochetana"],
    "horsegram":  ["PM-KISAN", "PMFBY"],
    "vegetables": ["NHM", "PMKSY", "PMFBY", "KCC"],
    "flowers":    ["NHM", "PMKSY"],
    "mango":      ["NHM", "PMKSY", "PMFBY"],
    "cotton":     ["PM-KISAN", "PMFBY", "KCC"],
    "sunflower":  ["PM-KISAN", "PMFBY", "KCC"],
    "other":      ["PM-KISAN", "PMFBY", "KCC"],
}
