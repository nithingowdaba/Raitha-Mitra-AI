"""
intent_parser.py
================
Pre-processing layer that runs BEFORE vector retrieval.

Takes a raw farmer query like:
  "I have 2 acres in Holenarasipur, I grow ragi, no water, what can I do?"

Extracts:
  {
    "crops":    ["ragi"],
    "state":    "karnataka",
    "district": "hassan",
    "taluk":    "holenarasipur",
    "infra_needs": ["irrigation","farm_pond"],
    "problem_type": ["irrigation","income_support"],
    "land_acres": 2.0,
    "category":  "sc_st" | "minority" | "general",
    "enriched_query": "<augmented query for embedding>"
  }

This enriched query is what gets embedded → better retrieval.
Metadata filters narrow the ChromaDB search before similarity scoring.
"""

import re
from typing import Optional

# ── Keyword maps ──────────────────────────────────────────────────────────────

CROP_KEYWORDS: dict[str, list[str]] = {
    "ragi":        ["ragi","finger millet","ರಾಗಿ","navane","navane millet"],
    "paddy":       ["paddy","rice","bhatta","ಭತ್ತ","dhan"],
    "maize":       ["maize","corn","makka jowar","ಮೆಕ್ಕೆ"],
    "sugarcane":   ["sugarcane","kabbu","ಕಬ್ಬು","sugar cane"],
    "coffee":      ["coffee","ಕಾಫಿ","robusta","arabica"],
    "arecanut":    ["arecanut","areca","adike","ಅಡಿಕೆ","supari","betel nut"],
    "pepper":      ["pepper","black pepper","kalu menasu","ಕಾಳುಮೆಣಸು"],
    "coconut":     ["coconut","thengu","ತೆಂಗು","nariyal"],
    "banana":      ["banana","baale","ಬಾಳೆ","plantain"],
    "tomato":      ["tomato","tamato","ಟೊಮೆಟೊ"],
    "onion":       ["onion","eerulli","ಈರುಳ್ಳಿ","pyaaz"],
    "groundnut":   ["groundnut","peanut","kadalekai","ಕಡಲೆಕಾಯಿ"],
    "horsegram":   ["horsegram","huruli","ಹುರುಳಿ","kulthi"],
    "vegetables":  ["vegetable","sabji","ತರಕಾರಿ","garden"],
    "cotton":      ["cotton","hatti","ಹತ್ತಿ"],
    "sunflower":   ["sunflower","suryakanti","ಸೂರ್ಯಕಾಂತಿ"],
    "cardamom":    ["cardamom","elakki","ಏಲಕ್ಕಿ","elaichi"],
    "mango":       ["mango","maavinkai","ಮಾವಿನ"],
    "flowers":     ["flower","hoovu","ಹೂವು","marigold","rose","jasmine","gerbera"],
}

INFRA_KEYWORDS: dict[str, list[str]] = {
    "borewell":     ["bore well","borewell","bore","boring","groundwater well","ಕೊಳವೆ ಬಾವಿ"],
    "open_well":    ["open well","well","baavi","ಬಾವಿ","kua"],
    "farm_pond":    ["farm pond","pond","krishi honda","water tank","water storage","kere","ಕೆರೆ","rainwater"],
    "drip":         ["drip","drip irrigation","trickle","drip system","ಹನಿ ನೀರಾವರಿ"],
    "sprinkler":    ["sprinkler","sprinkler irrigation","fuvvara"],
    "solar_pump":   ["solar pump","solar","kusum","solar panel","ಸೌರ ಪಂಪ್"],
    "pump_set":     ["pump","pump set","motor pump","diesel pump","engine"],
    "tractor":      ["tractor","tilling","ploughing","ಟ್ರ್ಯಾಕ್ಟರ್"],
    "harvester":    ["harvester","combine","reaper","cutting machine","harvest"],
    "power_tiller": ["power tiller","tiller","mini tractor","cultivator"],
    "cold_storage":  ["cold storage","cold room","refrigeration","storage"],
    "poly_house":   ["poly house","polyhouse","greenhouse","net house","shade net"],
    "dairy":        ["cow","buffalo","dairy","milk","cattle","ಹಸು","ಎಮ್ಮೆ"],
    "livestock":    ["sheep","goat","poultry","hen","chicken","pig","livestock","ಕುರಿ","ಆಡು"],
    "warehouse":    ["warehouse","storage","godown","silo"],
}

PROBLEM_KEYWORDS: dict[str, list[str]] = {
    "irrigation":      ["no water","water problem","water scarcity","dry","drought","irrigation","no rain","no irrigation","no borewell","no well","thirst","niru","ನೀರಿಲ್ಲ"],
    "income_support":  ["income","money","support","cash","financial help","no money","need money","poor","ಹಣ","ಆದಾಯ"],
    "crop_insurance":  ["insurance","crop loss","rain damage","flood damage","pest","disease","hailstorm","failed crop","crop failure","bima","ಬೆಳೆ ವಿಮೆ"],
    "loan":            ["loan","credit","borrow","KCC","advance","debt","interest","bank","ಸಾಲ"],
    "subsidy":         ["subsidy","help","scheme","benefit","government help","yojana","ಸಹಾಯ","ಸಬ್ಸಿಡಿ"],
    "soil_health":     ["low yield","soil problem","soil test","fertilizer","micronutrient","yellow leaves","poor growth","zinc","ಮಣ್ಣು","ಇಳುವರಿ"],
    "organic":         ["organic","natural farming","no chemical","bio","ಸಾವಯವ"],
    "equipment":       ["equipment","machine","tractor","tiller","harvester","tool","labour","ಯಂತ್ರ"],
    "livestock":       ["cow","buffalo","dairy","milk","sheep","goat","poultry","animal","ಪಶು"],
    "market":          ["sell","price","market","msp","apmc","rate","ಮಾರುಕಟ್ಟೆ","ಬೆಲೆ"],
}

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "sc_st":    ["sc","st","scheduled caste","scheduled tribe","dalit","harijan","adivasi","obc","backward","ಪರಿಶಿಷ್ಟ"],
    "minority": ["muslim","christian","minority","islam","church"],
    "women":    ["woman","women","female","mahila","ಮಹಿಳೆ"],
}

TALUK_KEYWORDS: dict[str, list[str]] = {
    "holenarasipur": ["holenarasipur","hole narasipura","hn pura"],
    "arakalagudu":   ["arakalagudu","arkalgud","arakalgud"],
    "channarayapatna": ["channarayapatna","channarayanpet","chanarayanpet"],
    "sakleshpur":    ["sakleshpur","sakleshpura","saklespur"],
    "belur":         ["belur"],
    "alur":          ["alur"],
    "hassan":        ["hassan city","hassan town","hassan taluk"],
    "arkalgud":      ["arkalgud"],
}

LAND_PATTERN = re.compile(
    r'(\d+(?:\.\d+)?)\s*(?:acres?|acre|ಎಕರೆ|hectares?|hectare|ಹೆಕ್ಟೇರ್|guntas?)',
    re.IGNORECASE
)

# ── Core extraction function ───────────────────────────────────────────────────

def parse_intent(query: str, profile: dict | None = None) -> dict:
    """
    Extracts structured intent from a farmer's free-text query.

    profile (optional, from UI sidebar):
        { state, crops, land_size_acres, land_ownership, taluk, community }

    Returns:
        {
            crops         : list[str],
            infra_needs   : list[str],
            problem_types : list[str],
            community     : str,
            taluk         : str,
            state         : str,
            land_acres    : float | None,
            metadata_filter : dict,   ← passed to ChromaDB .where()
            enriched_query  : str,    ← embedded instead of raw query
        }
    """
    q = query.lower()
    profile = profile or {}

    # ── Extract crops ─────────────────────────────────────────────────────────
    crops = set()
    for crop, kws in CROP_KEYWORDS.items():
        if any(kw in q for kw in kws):
            crops.add(crop)
    # merge with profile
    for c in profile.get("crops", []):
        crops.add(c.lower())

    # ── Extract infra needs ───────────────────────────────────────────────────
    infra_needs = set()
    for infra, kws in INFRA_KEYWORDS.items():
        if any(kw in q for kw in kws):
            infra_needs.add(infra)

    # ── Extract problem types ─────────────────────────────────────────────────
    problem_types = set()
    for prob, kws in PROBLEM_KEYWORDS.items():
        if any(kw in q for kw in kws):
            problem_types.add(prob)

    # ── Extract community ─────────────────────────────────────────────────────
    community = profile.get("community", "general")
    for cat, kws in CATEGORY_KEYWORDS.items():
        if any(kw in q for kw in kws):
            community = cat
            break

    # ── Extract taluk ─────────────────────────────────────────────────────────
    taluk = profile.get("taluk", "")
    for t, kws in TALUK_KEYWORDS.items():
        if any(kw in q for kw in kws):
            taluk = t
            break

    # ── Extract land area ─────────────────────────────────────────────────────
    land_acres: Optional[float] = profile.get("land_size_acres")
    m = LAND_PATTERN.search(query)
    if m:
        val = float(m.group(1))
        unit = m.group(0).lower()
        if "hectare" in unit:
            val = val * 2.47
        land_acres = val

    # ── State detection ───────────────────────────────────────────────────────
    state = profile.get("state", "karnataka").lower()
    if "karnataka" in q or "hassan" in q or any(t in q for t in TALUK_KEYWORDS):
        state = "karnataka"

    # ── Build ChromaDB metadata filter ───────────────────────────────────────
    # Only filter on state if we are sure (don't accidentally exclude central schemes)
    metadata_filter = {}
    if state == "karnataka":
        # Include both karnataka-only AND all_india schemes
        # ChromaDB doesn't support OR on metadata easily, so we skip state filter
        # and rely on enriched query + retrieval to surface right docs
        pass  # no state filter — get both central and state schemes

    # ── Build enriched query for embedding ───────────────────────────────────
    extras = []
    if crops:
        extras.append(f"crops: {', '.join(sorted(crops))}")
    if infra_needs:
        extras.append(f"infrastructure needed: {', '.join(sorted(infra_needs))}")
    if problem_types:
        extras.append(f"problem: {', '.join(sorted(problem_types))}")
    if community != "general":
        extras.append(f"community: {community}")
    if taluk:
        extras.append(f"taluk: {taluk}, district: hassan, state: karnataka")
    if land_acres:
        size = "small" if land_acres <= 2.5 else "medium" if land_acres <= 5 else "large"
        extras.append(f"land: {land_acres:.1f} acres ({size} farmer)")

    enriched_query = query
    if extras:
        enriched_query = query + "\n" + " | ".join(extras)

    return {
        "crops":           sorted(crops),
        "infra_needs":     sorted(infra_needs),
        "problem_types":   sorted(problem_types),
        "community":       community,
        "taluk":           taluk,
        "state":           state,
        "land_acres":      land_acres,
        "metadata_filter": metadata_filter,
        "enriched_query":  enriched_query,
    }


# ── Quick test ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    test_queries = [
        "I have 2 acres in Holenarasipur, I grow ragi, no water, what can I do?",
        "I am a SC farmer. I want to dig a bore well for my paddy field.",
        "My coffee plantation in Sakleshpur is old. What replanting help is available?",
        "I want to buy a tractor. I am a small farmer.",
        "My ragi yield is very low. Soil seems bad. Any help?",
        "Borewell subsidy for minority farmers in Hassan?",
        "I want to start a dairy unit with 2 cows.",
        "Crop insurance for arecanut in Karnataka?",
    ]

    print("\n" + "="*60)
    for q in test_queries:
        result = parse_intent(q)
        print(f"\nQUERY : {q}")
        print(f"  Crops        : {result['crops']}")
        print(f"  Infra needs  : {result['infra_needs']}")
        print(f"  Problem types: {result['problem_types']}")
        print(f"  Community    : {result['community']}")
        print(f"  Taluk        : {result['taluk']}")
        print(f"  Land acres   : {result['land_acres']}")
        print(f"  Enriched Q   : {result['enriched_query'][:120]}...")
