"""
chunk_documents.py
==================
Reads each .txt scheme file, splits it into SECTION-level chunks
(200–400 words each), attaches rich metadata to every chunk,
and writes all chunks to  data/chunks.json  for inspection.

Run:  python scripts/chunk_documents.py
"""

import os
import re
import json
from pathlib import Path

DOCS_DIR   = Path(__file__).parent.parent / "documents"
OUTPUT     = Path(__file__).parent.parent / "data" / "chunks.json"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

# ── Metadata catalogue ────────────────────────────────────────────────────────
# Every file gets a fixed metadata block.
# Keys used downstream for filtering:
#   scheme       – canonical scheme id (snake_case)
#   full_name    – human-readable name
#   type         – broad category for filtering
#   state        – "karnataka" | "all_india"
#   govt         – "central" | "state" | "central_state"
#   tags         – list of keywords a farmer might say
#   crops        – crops explicitly covered (empty = all crops)
#   infra        – infrastructure topics covered
FILE_META = {
    # ── CENTRAL SCHEMES ──────────────────────────────────────────────────────
    "pm_kisan": {
        "scheme":    "PM-KISAN",
        "full_name": "Pradhan Mantri Kisan Samman Nidhi",
        "type":      "income_support",
        "state":     "all_india",
        "govt":      "central",
        "tags":      ["income support","6000 per year","cash transfer","dbt","all farmers","samman nidhi"],
        "crops":     [],
        "infra":     [],
    },
    "pmfby_crop_insurance": {
        "scheme":    "PMFBY",
        "full_name": "Pradhan Mantri Fasal Bima Yojana",
        "type":      "crop_insurance",
        "state":     "all_india",
        "govt":      "central",
        "tags":      ["crop insurance","fasal bima","natural disaster","premium","kharif","rabi","claim"],
        "crops":     ["paddy","ragi","maize","cotton","groundnut","sugarcane","tomato","onion","banana","wheat"],
        "infra":     [],
    },
    "kcc_kisan_credit_card": {
        "scheme":    "KCC",
        "full_name": "Kisan Credit Card",
        "type":      "agricultural_loan",
        "state":     "all_india",
        "govt":      "central",
        "tags":      ["loan","credit card","kcc","4 percent interest","crop loan","working capital","input loan"],
        "crops":     [],
        "infra":     [],
    },
    "pmksy_irrigation": {
        "scheme":    "PMKSY",
        "full_name": "Pradhan Mantri Krishi Sinchayee Yojana",
        "type":      "irrigation",
        "state":     "all_india",
        "govt":      "central_state",
        "tags":      ["drip irrigation","sprinkler","micro irrigation","water conservation","farm pond","har khet ko pani"],
        "crops":     [],
        "infra":     ["drip irrigation","sprinkler","farm pond","water storage","bore well"],
    },
    "pm_kusum_solar_pump": {
        "scheme":    "PM-KUSUM",
        "full_name": "Pradhan Mantri Kisan Urja Suraksha evam Utthan Mahabhiyan",
        "type":      "solar_irrigation",
        "state":     "all_india",
        "govt":      "central_state",
        "tags":      ["solar pump","solar panel","irrigation pump","diesel pump replace","10 percent farmer","free electricity"],
        "crops":     [],
        "infra":     ["solar pump","pump set","irrigation"],
    },
    "smam_farm_equipment": {
        "scheme":    "SMAM",
        "full_name": "Sub-Mission on Agricultural Mechanisation",
        "type":      "farm_equipment",
        "state":     "all_india",
        "govt":      "central",
        "tags":      ["tractor","power tiller","harvester","rotavator","thresher","sprayer","machinery","equipment subsidy"],
        "crops":     [],
        "infra":     ["tractor","power tiller","harvester","rotavator","thresher"],
    },
    "nhm_horticulture": {
        "scheme":    "NHM",
        "full_name": "National Horticulture Mission / MIDH",
        "type":      "horticulture",
        "state":     "all_india",
        "govt":      "central_state",
        "tags":      ["horticulture","fruits","vegetables","flowers","plantation","poly house","nursery","orchard"],
        "crops":     ["mango","banana","grapes","pomegranate","tomato","onion","potato","flowers","coconut","arecanut","pepper","cardamom"],
        "infra":     ["poly house","net house","shade net","pack house"],
    },
    "pkvy_organic_farming": {
        "scheme":    "PKVY",
        "full_name": "Paramparagat Krishi Vikas Yojana",
        "type":      "organic_farming",
        "state":     "all_india",
        "govt":      "central",
        "tags":      ["organic farming","natural farming","pgs certification","vermicompost","chemical free","organic subsidy"],
        "crops":     [],
        "infra":     ["vermicompost unit"],
    },
    "aif_agri_infrastructure_fund": {
        "scheme":    "AIF",
        "full_name": "Agriculture Infrastructure Fund",
        "type":      "infrastructure_loan",
        "state":     "all_india",
        "govt":      "central",
        "tags":      ["cold storage","warehouse","pack house","infrastructure loan","3 percent interest","interest subvention"],
        "crops":     [],
        "infra":     ["cold storage","warehouse","pack house","processing unit"],
    },

    # ── KARNATAKA STATE SCHEMES ───────────────────────────────────────────────
    "ka_krishi_bhagya": {
        "scheme":    "Krishi_Bhagya",
        "full_name": "Krishi Bhagya — Farm Pond and Micro-Irrigation Scheme",
        "type":      "irrigation",
        "state":     "karnataka",
        "govt":      "state",
        "tags":      ["farm pond","krishi honda","rainwater harvest","rainfed","80 percent subsidy","polythene lining","dryland"],
        "crops":     ["ragi","paddy","maize","vegetables","groundnut","areca"],
        "infra":     ["farm pond","water storage","drip irrigation","pump set","shade net"],
    },
    "ka_ganga_kalyana_borewell": {
        "scheme":    "Ganga_Kalyana",
        "full_name": "Ganga Kalyana Yojana — Free Borewell and Pump Scheme",
        "type":      "irrigation",
        "state":     "karnataka",
        "govt":      "state",
        "tags":      ["borewell","bore well","free borewell","pump set","minority","sc st","groundwater","electrification","lift irrigation"],
        "crops":     [],
        "infra":     ["borewell","bore well","pump set","electrification","lift irrigation"],
    },
    "ka_raitha_siri_millet": {
        "scheme":    "Raitha_Siri",
        "full_name": "Raitha Siri — Minor Millet Promotion Scheme",
        "type":      "income_support",
        "state":     "karnataka",
        "govt":      "state",
        "tags":      ["raitha siri","millet","ragi","10000 per hectare","cash incentive","dbt","navane","haraka","finger millet"],
        "crops":     ["ragi","foxtail millet","kodo millet","proso millet","browntop millet","little millet","barnyard millet"],
        "infra":     [],
    },
    "ka_bhoochetana_soil_health": {
        "scheme":    "Bhoochetana",
        "full_name": "Bhoochetana — Soil Health and Productivity Programme",
        "type":      "soil_health",
        "state":     "karnataka",
        "govt":      "state",
        "tags":      ["soil testing","soil health card","micronutrient","zinc","boron","free testing","bhoochetana","fertilizer recommendation"],
        "crops":     ["paddy","ragi","maize","arecanut","coffee","tomato","groundnut"],
        "infra":     [],
    },
    "ka_pashu_bhagya_livestock": {
        "scheme":    "Pashu_Bhagya",
        "full_name": "Pashu Bhagya — Karnataka Livestock Development Scheme",
        "type":      "livestock",
        "state":     "karnataka",
        "govt":      "state",
        "tags":      ["dairy","cow","buffalo","sheep","goat","poultry","animal husbandry","kmf","milk","livestock loan","pashu bhagya"],
        "crops":     [],
        "infra":     ["dairy unit","poultry unit","sheep unit","goat unit"],
    },
    "ka_mechanisation_seeds_inputs": {
        "scheme":    "KA_Mechanisation",
        "full_name": "Karnataka Farm Mechanisation + Seed and Input Subsidy",
        "type":      "farm_equipment",
        "state":     "karnataka",
        "govt":      "state",
        "tags":      ["tractor subsidy","90 percent sc st","power tiller","seed subsidy","bio fertilizer","certified seeds","krishi yantra dhare","equipment hire"],
        "crops":     ["ragi","paddy","maize","groundnut","sunflower","pulses"],
        "infra":     ["tractor","power tiller","thresher","seed drill","sprayer","poly house"],
    },
    "ka_coffee_board_schemes": {
        "scheme":    "Coffee_Board",
        "full_name": "Coffee Board of India Schemes — Hassan / Sakleshpur",
        "type":      "plantation",
        "state":     "karnataka",
        "govt":      "central",
        "tags":      ["coffee","sakleshpur","alur","belur","cgrc","replanting","rejuvenation","coffee insurance","coffee msp","robusta","arabica"],
        "crops":     ["coffee","pepper","cardamom"],
        "infra":     ["pulping machine","drip irrigation","drying platform","shade tree"],
    },
    "ka_crop_scheme_mapping": {
        "scheme":    "Crop_Scheme_Index",
        "full_name": "Hassan District — Crop to Scheme Quick Reference Index",
        "type":      "index",
        "state":     "karnataka",
        "govt":      "state",
        "tags":      ["ragi schemes","paddy schemes","coffee schemes","arecanut schemes","sugarcane","maize","tomato","borewell","farm pond","equipment","livestock","hassan","crop mapping"],
        "crops":     ["ragi","paddy","coffee","arecanut","sugarcane","maize","tomato","banana","coconut","horsegram","pepper","groundnut"],
        "infra":     ["borewell","farm pond","drip","solar pump","tractor","dairy"],
    },
}

# ── Section splitter ──────────────────────────────────────────────────────────
# Matches lines like:  "BENEFIT:", "ELIGIBILITY:", "HOW TO APPLY:", etc.
SECTION_PATTERN = re.compile(
    r'^(SCHEME NAME|OVERVIEW|BENEFIT|ELIGIBILITY|REQUIRED DOCUMENTS|'
    r'HOW TO APPLY|IMPORTANT NOTES|RELATED SCHEMES|COMPONENTS.*|'
    r'SECTION \d+.*|SCHEME \d+.*|CROP:.*|INFRASTRUCTURE CATEGORY:.*|'
    r'WHAT YOU GET.*|SUBSIDY.*|HOW TO.*|CONTACT.*|DOCUMENTS NEEDED.*|'
    r'COMBINE WITH.*|STEP \d+.*|SCHEME \w+.*)\s*$',
    re.IGNORECASE
)


def word_count(text: str) -> int:
    return len(text.split())


def split_into_sections(raw: str) -> list[tuple[str, str]]:
    """
    Returns list of (section_header, section_body) tuples.
    Lines starting with '---' are separators — ignored.
    Lines matching SECTION_PATTERN become new section headers.
    """
    sections = []
    current_header = "GENERAL"
    current_lines  = []

    for line in raw.splitlines():
        line_stripped = line.strip()

        if not line_stripped or line_stripped.startswith("---"):
            continue

        if SECTION_PATTERN.match(line_stripped):
            # Save previous section if it has content
            body = " ".join(current_lines).strip()
            if body:
                sections.append((current_header, body))
            current_header = line_stripped.rstrip(":")
            current_lines  = []
        else:
            current_lines.append(line_stripped)

    # Last section
    body = " ".join(current_lines).strip()
    if body:
        sections.append((current_header, body))

    return sections


def split_long_section(header: str, body: str, max_words: int = 350) -> list[str]:
    """
    If a section body is over max_words, split it into sub-chunks
    at paragraph / sentence boundaries.  Each sub-chunk keeps the header.
    """
    if word_count(body) <= max_words:
        return [body]

    # Split on double newlines first, then sentences
    paragraphs = [p.strip() for p in body.split("  ") if p.strip()]
    chunks = []
    current = []
    current_wc = 0

    for para in paragraphs:
        para_wc = word_count(para)
        if current_wc + para_wc > max_words and current:
            chunks.append(" ".join(current))
            current = [para]
            current_wc = para_wc
        else:
            current.append(para)
            current_wc += para_wc

    if current:
        chunks.append(" ".join(current))

    return chunks if chunks else [body]


def build_chunk_text(scheme_name: str, section: str, body: str) -> str:
    """
    Format the final chunk text that will be embedded.
    Schema tag at top ensures LLM can always attribute the source.
    """
    return f"[SCHEME: {scheme_name}]\n[SECTION: {section}]\n{body}"


# ── Main ─────────────────────────────────────────────────────────────────────
def run():
    all_chunks = []
    chunk_id   = 0

    for txt_file in sorted(DOCS_DIR.glob("*.txt")):
        stem = txt_file.stem          # e.g. "pm_kisan"
        meta = FILE_META.get(stem)

        if meta is None:
            print(f"  [SKIP] No metadata for {txt_file.name} — add to FILE_META")
            continue

        raw      = txt_file.read_text(encoding="utf-8")
        sections = split_into_sections(raw)

        file_chunks = 0
        for (header, body) in sections:
            sub_bodies = split_long_section(header, body, max_words=350)

            for i, sub_body in enumerate(sub_bodies):
                wc = word_count(sub_body)
                if wc < 30:           # skip tiny noise chunks
                    continue

                chunk_text = build_chunk_text(meta["scheme"], header, sub_body)

                chunk = {
                    "id":        f"chunk_{chunk_id:04d}",
                    "text":      chunk_text,
                    "word_count": wc,

                    # ── Metadata stored in ChromaDB alongside the vector ──
                    "metadata": {
                        "scheme":    meta["scheme"],
                        "full_name": meta["full_name"],
                        "section":   header,
                        "type":      meta["type"],
                        "state":     meta["state"],
                        "govt":      meta["govt"],
                        "tags":      ", ".join(meta["tags"]),
                        "crops":     ", ".join(meta["crops"]),
                        "infra":     ", ".join(meta["infra"]),
                        "source_file": txt_file.name,
                    }
                }
                all_chunks.append(chunk)
                chunk_id    += 1
                file_chunks += 1

        print(f"  {txt_file.name:45s} → {file_chunks:3d} chunks")

    OUTPUT.write_text(json.dumps(all_chunks, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n{'─'*55}")
    print(f"  Total chunks written : {len(all_chunks)}")
    print(f"  Average words/chunk  : {sum(c['word_count'] for c in all_chunks)//len(all_chunks)}")
    print(f"  Output               : {OUTPUT}")

    # Word count distribution
    buckets = {"<100":0, "100-200":0, "200-350":0, ">350":0}
    for c in all_chunks:
        w = c["word_count"]
        if w < 100:         buckets["<100"]   += 1
        elif w < 200:       buckets["100-200"] += 1
        elif w <= 350:      buckets["200-350"] += 1
        else:               buckets[">350"]   += 1
    print(f"  Word-count buckets   : {buckets}")


if __name__ == "__main__":
    run()
