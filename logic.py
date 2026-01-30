import base64
import requests
import mimetypes
import re
import json

# =====================================================
# GLOBAL DEBUG FLAG
# =====================================================
DEBUG = True

def debug(title, data):
    if DEBUG:
        print(f"\n--- {title} ---")
        print(json.dumps(data, indent=2) if isinstance(data, (dict, list)) else data)

# =====================================================
# OCR CONFIG
# =====================================================
KOLOSAL_API_KEY = "kol_eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiM2U3YjRlYzktNTFhZC00MjZkLWFlYjktNWZmZTYzOGI0YzFlIiwia2V5X2lkIjoiMzdhZGRiYTEtYjM3NC00MzkwLTg1ODItODEyNTQ2YjE0ZGYyIiwia2V5X25hbWUiOiJvY3IiLCJlbWFpbCI6ImF2aWdobmFhLnRAZ21haWwuY29tIiwicmF0ZV9saW1pdF9ycHMiOm51bGwsIm1heF9jcmVkaXRfdXNlIjpudWxsLCJjcmVhdGVkX2F0IjoxNzY4MTk2Njk0LCJleHBpcmVzX2F0IjoxNzk5NzMyNjk0LCJpYXQiOjE3NjgxOTY2OTR9.x-T9lBVVK9VqPYXXQCjMp5g5_bCYnhU3xZV9x9lMK8I"
KOLOSAL_OCR_URL = "https://api.kolosal.ai/ocr"

# =====================================================
# IMAGE → BASE64
# =====================================================
def image_to_base64(image_path):
    mime_type, _ = mimetypes.guess_type(image_path)
    if not mime_type:
        raise ValueError("Unsupported image type")
    with open(image_path, "rb") as f:
        return f"data:{mime_type};base64," + base64.b64encode(f.read()).decode()

# =====================================================
# OCR CALL
# =====================================================
def kolosal_ocr(image_path):
    payload = {
        "auto_fix": True,
        "invoice": False,
        "language": "auto",
        "image_data": image_to_base64(image_path)
    }
    headers = {
        "Authorization": f"Bearer {KOLOSAL_API_KEY}",
        "Content-Type": "application/json"
    }
    r = requests.post(KOLOSAL_OCR_URL, json=payload, headers=headers)
    r.raise_for_status()
    return r.json().get("extracted_text", "").lower()

# =====================================================
# LAB PARAMETERS (ALL 14 REPORTS)
# =====================================================
LAB_RANGES = {

# CBC
"hemoglobin": (12, 16),
"rbc": (4.2, 6.1),
"wbc": (4000, 11000),
"platelets": (1.5, 4.5),
"hematocrit": (36, 46),
"mcv": (80, 100),
"mch": (27, 33),
"mchc": (32, 36),
"rdw": (11, 15),
"neutrophils": (40, 75),
"lymphocytes": (20, 45),
"monocytes": (2, 10),
"eosinophils": (1, 6),
"basophils": (0, 2),

# LFT
"bilirubin_total": (0.3, 1.2),
"bilirubin_direct": (0.0, 0.3),
"bilirubin_indirect": (0.2, 0.9),
"sgot": (0, 40),
"sgpt": (0, 40),
"alp": (44, 147),
"albumin": (3.5, 5.5),
"globulin": (2.0, 3.5),

# KFT
"creatinine": (0.6, 1.3),
"urea": (15, 40),
"uric_acid": (3.4, 7.0),

# Diabetes
"fasting_glucose": (70, 100),
"postprandial_glucose": (70, 140),
"random_glucose": (70, 140),
"hba1c": (4.0, 5.6),

# Thyroid
"tsh": (0.4, 4.5),
"t3": (80, 200),
"t4": (5.0, 12.0),

# Lipid
"total_cholesterol": (0, 200),
"ldl": (0, 130),
"hdl": (40, 60),
"triglycerides": (0, 150),
"vldl": (5, 40),

# Electrolytes
"sodium": (135, 145),
"potassium": (3.5, 5.0),
"chloride": (98, 106),
"calcium": (8.5, 10.5),
"magnesium": (1.7, 2.4),
"phosphorus": (2.5, 4.5),

# Iron & Vitamins
"serum_iron": (60, 170),
"ferritin": (30, 400),
"tibc": (240, 450),
"vitamin_b12": (200, 900),
"vitamin_d": (20, 50),
"folate": (2.7, 17),

# Inflammatory
"crp": (0, 5),
"esr": (0, 20),

# Cardiac
"troponin": (0, 0.04),
"ck_mb": (0, 25),
"bnp": (0, 100),

# Coagulation
"inr": (0.8, 1.2),
"pt": (11, 13.5),
"aptt": (25, 35),

# Urine
"urine_protein": (0, 0),
"urine_sugar": (0, 0),
"urine_ketones": (0, 0),

# Hormonal
"prolactin": (4, 23),
"cortisol": (5, 25),
"testosterone": (300, 1000),
"estrogen": (30, 400)
}

# =====================================================
# NORMALIZATION
# =====================================================
def normalize(text):
    labs = {}
    for param in LAB_RANGES:
        m = re.search(rf"{param.replace('_',' ')}[^0-9]*([\d.]+)", text)
        if m:
            labs[param] = float(m.group(1))
    return labs

def status(param, value):
    low, high = LAB_RANGES[param]
    if value < low:
        return "low"
    if value > high:
        return "high"
    return "normal"

# =====================================================
# 75 DISEASE RULES
# =====================================================
DISEASES = {

# CBC (15)
"Anemia": [("hemoglobin","low")],
"Iron Deficiency Anemia": [("hemoglobin","low"),("ferritin","low")],
"Megaloblastic Anemia": [("mcv","high"),("vitamin_b12","low")],
"Normocytic Anemia": [("hemoglobin","low"),("mcv","normal")],
"Polycythemia": [("hematocrit","high")],
"Leukocytosis": [("wbc","high")],
"Leukopenia": [("wbc","low")],
"Neutrophilia": [("neutrophils","high")],
"Neutropenia": [("neutrophils","low")],
"Lymphocytosis": [("lymphocytes","high")],
"Lymphopenia": [("lymphocytes","low")],
"Thrombocytopenia": [("platelets","low")],
"Thrombocytosis": [("platelets","high")],
"Pancytopenia Pattern": [("wbc","low"),("platelets","low"),("hemoglobin","low")],
"Eosinophilia": [("eosinophils","high")],

# LFT (12)
"Jaundice": [("bilirubin_total","high")],
"Hepatitis Pattern": [("sgpt","high"),("sgot","high")],
"Cholestasis": [("alp","high")],
"Alcoholic Liver Injury": [("sgot","high"),("sgpt","high")],
"Acute Hepatitis": [("sgpt","high")],
"Chronic Liver Disease": [("albumin","low")],
"Hypoalbuminemia": [("albumin","low")],
"Direct Hyperbilirubinemia": [("bilirubin_direct","high")],
"Indirect Hyperbilirubinemia": [("bilirubin_indirect","high")],
"Fatty Liver Risk Pattern": [("triglycerides","high")],
"Liver Synthetic Dysfunction": [("albumin","low"),("inr","high")],
"Hepatic Inflammation": [("crp","high")],

# KFT (8)
"Acute Kidney Injury": [("creatinine","high"),("urea","high")],
"Chronic Kidney Disease": [("creatinine","high"),("calcium","low")],
"Renal Impairment": [("creatinine","high")],
"Azotemia": [("urea","high")],
"Hyperuricemia": [("uric_acid","high")],
"Dehydration (Renal)": [("urea","high")],
"Reduced Renal Clearance": [("creatinine","high")],
"Renal Tubular Dysfunction": [("electrolyte","abnormal")],

# Diabetes (5)
"Hypoglycemia": [("fasting_glucose","low")],
"Prediabetes": [("fasting_glucose","high")],
"Diabetes Mellitus": [("hba1c","high")],
"Poor Glycemic Control": [("hba1c","high"),("urine_sugar","high")],
"Diabetic Nephropathy Risk": [("urine_protein","high")],

# Thyroid (6)
"Hypothyroidism": [("tsh","high")],
"Hyperthyroidism": [("tsh","low")],
"Subclinical Hypothyroidism": [("tsh","high"),("t4","normal")],
"Subclinical Hyperthyroidism": [("tsh","low"),("t4","normal")],
"Thyroid Hormone Imbalance": [("t3","abnormal")],
"Non-specific Thyroid Dysfunction": [("tsh","abnormal")],

# Lipid (6)
"Dyslipidemia": [("total_cholesterol","high")],
"Atherogenic Lipid Pattern": [("ldl","high"),("hdl","low")],
"Hypertriglyceridemia": [("triglycerides","high")],
"Low HDL Risk": [("hdl","low")],
"Mixed Hyperlipidemia": [("ldl","high"),("triglycerides","high")],
"Cardiovascular Lipid Risk": [("ldl","high")],

# Electrolytes (7)
"Hyponatremia": [("sodium","low")],
"Hypernatremia": [("sodium","high")],
"Hypokalemia": [("potassium","low")],
"Hyperkalemia": [("potassium","high")],
"Hypocalcemia": [("calcium","low")],
"Hypercalcemia": [("calcium","high")],
"Electrolyte Imbalance Syndrome": [("sodium","abnormal")],

# Vitamins / Iron (6)
"Iron Deficiency": [("ferritin","low")],
"Iron Overload": [("ferritin","high")],
"Vitamin B12 Deficiency": [("vitamin_b12","low")],
"Vitamin D Deficiency": [("vitamin_d","low")],
"Folate Deficiency": [("folate","low")],
"Nutritional Deficiency Pattern": [("vitamin_d","low"),("vitamin_b12","low")],

# Inflammatory (4)
"Acute Inflammation": [("crp","high")],
"Chronic Inflammation": [("esr","high")],
"Systemic Inflammatory Response": [("crp","high"),("wbc","high")],
"Possible Infection / Sepsis Risk": [("crp","high"),("neutrophils","high")],

# Cardiac (3)
"Myocardial Injury": [("troponin","high")],
"Cardiac Stress Pattern": [("ck_mb","high")],
"Heart Failure Risk": [("bnp","high")],

# Coagulation / Urine (3)
"Bleeding Risk": [("inr","high")],
"Proteinuria": [("urine_protein","high")],
"Glycosuria": [("urine_sugar","high")]
}

# =====================================================
# DISEASE INFERENCE
# =====================================================
def infer_diseases(labs):
    results = []

    for disease, rules in DISEASES.items():
        matched = 0
        evidence = []

        for param, expected in rules:
            if param not in labs:
                break

            s = status(param, labs[param])

            if expected == "abnormal":
                if s == "normal":
                    break
            else:
                if s != expected:
                    break

            # Evidence line 1: condition
            evidence.append(f"{param} is {s}")

            # Evidence line 2: severity
            sev = severity(param, labs[param])
            evidence.append(f"severity: {sev}")

            matched += 1

        if matched == len(rules):
            results.append({
                "disease": disease,
                "confidence": confidence_score(
                    matched,
                    len(rules),
                    labs,
                    rules
                ),
                "evidence": evidence
                })


    if not results:
        return [{
            "disease": "No significant abnormality detected",
            "confidence": 95.0,
            "evidence": []
        }]
    results.sort(key=lambda x: x["confidence"], reverse=True)
    return results

def severity(param, value):
    low, high = LAB_RANGES[param]

    if value < low:
        diff = (low - value) / low
    elif value > high:
        diff = (value - high) / high
    else:
        return "Normal"

    if diff < 0.2:
        return "Mild"
    elif diff < 0.5:
        return "Moderate"
    else:
        return "Severe"

def confidence_score(matched, total_rules, labs, rules):
    base = (matched / total_rules) * 70  # up to 70%

    severity_bonus = 0
    for param, _ in rules:
        if param in labs:
            sev = severity(param, labs[param])
            if sev == "Mild":
                severity_bonus += 5
            elif sev == "Moderate":
                severity_bonus += 10
            elif sev == "Severe":
                severity_bonus += 15

    confidence = base + severity_bonus
    return round(min(confidence, 95.0), 1)

from datetime import datetime

# =====================================================
# SHORT SEVERITY ACTIONS + COLORS
# =====================================================
def severity_action_and_color(level):
    mapping = {
        "Normal": ("Routine care", "green"),
        "Moderate": ("Consult doctor", "yellow"),
        "High": ("Seek urgent care", "red")
    }
    return mapping.get(level, ("Routine care", "green"))

# =====================================================
# DISEASE → ID MAP
# EDIT THESE IDS TO MATCH recommendation.json
# =====================================================
DISEASE_ID_MAP = {
    # Core Diseases (0–53)
    "Anemia": 0,
    "Diabetes": 1,
    "Hypertension (High Blood Pressure)": 2,
    "Tuberculosis": 3,
    "Chikungunya": 4,
    "Dengue": 5,
    "Typhoid": 6,
    "Diarrhea": 7,
    "Malnutrition": 8,
    "Cholera": 9,
    "Dehydration": 10,
    "Age-Related Macular Degeneration": 11,
    "Conjunctivitis (Pink Eye)": 12,
    "Asthma": 13,
    "Influenza (Flu)": 14,
    "Pneumonia": 15,
    "Constipation": 16,
    "Sinusitis": 17,
    "Food Poisoning": 18,
    "Fungal Infections": 19,
    "Fatty Liver": 20,
    "Arthritis": 21,
    "Heat Stroke": 22,
    "Hepatitis B": 23,
    "Hepatitis C": 24,
    "Liver Cirrhosis": 25,
    "Alzheimer’s": 26,
    "Gastritis": 27,
    "Peptic Ulcer": 28,
    "Parkinson’s": 29,
    "Breast Cancer": 30,
    "Cervical Cancer": 31,
    "Urinary Tract Infection": 32,
    "Lupus": 33,
    "Scurvy": 34,
    "Ringworm": 35,
    "Nipah Virus Infection": 36,
    "Zika Virus Disease": 37,
    "Yellow Fever": 38,
    "Polycystic Ovary Syndrome": 39,
    "Hypothyroidism": 40,
    "Hyperthyroidism": 41,
    "COPD": 42,
    "Endometriosis": 43,
    "Cataract": 44,
    "HIV/AIDS": 45,
    "Oral Cancer": 46,
    "Stomach Cancer": 47,
    "Liver Cancer": 48,
    "Lung Cancer": 49,
    "Piles": 50,
    "Eczema": 51,
    "Acne": 52,
    "Jaundice": 53,

    # Lab-Pattern Diseases (54–124)
    "Iron Deficiency Anemia": 54,
    "Megaloblastic Anemia": 55,
    "Normocytic Anemia": 56,
    "Polycythemia": 57,
    "Leukocytosis": 58,
    "Leukopenia": 59,
    "Neutrophilia": 60,
    "Neutropenia": 61,
    "Lymphocytosis": 62,
    "Lymphopenia": 63,
    "Thrombocytopenia": 64,
    "Thrombocytosis": 65,
    "Pancytopenia Pattern": 66,
    "Eosinophilia": 67,

    "Hepatitis Pattern": 68,
    "Cholestasis": 69,
    "Alcoholic Liver Injury": 70,
    "Acute Hepatitis": 71,
    "Chronic Liver Disease": 72,
    "Hypoalbuminemia": 73,
    "Direct Hyperbilirubinemia": 74,
    "Indirect Hyperbilirubinemia": 75,
    "Fatty Liver Risk Pattern": 76,
    "Liver Synthetic Dysfunction": 77,
    "Hepatic Inflammation": 78,

    "Acute Kidney Injury": 79,
    "Chronic Kidney Disease": 80,
    "Renal Impairment": 81,
    "Azotemia": 82,
    "Hyperuricemia": 83,
    "Dehydration (Renal)": 84,
    "Reduced Renal Clearance": 85,
    "Renal Tubular Dysfunction": 86,

    "Hypoglycemia": 87,
    "Prediabetes": 88,
    "Diabetes Mellitus": 89,
    "Poor Glycemic Control": 90,
    "Diabetic Nephropathy Risk": 91,

    "Subclinical Hypothyroidism": 92,
    "Subclinical Hyperthyroidism": 93,
    "Thyroid Hormone Imbalance": 94,
    "Non-Specific Thyroid Dysfunction": 95,

    "Dyslipidemia": 96,
    "Atherogenic Lipid Pattern": 97,
    "Hypertriglyceridemia": 98,
    "Low HDL Risk": 99,
    "Mixed Hyperlipidemia": 100,
    "Cardiovascular Lipid Risk": 101,

    "Hyponatremia": 102,
    "Hypernatremia": 103,
    "Hypokalemia": 104,
    "Hyperkalemia": 105,
    "Hypocalcemia": 106,
    "Hypercalcemia": 107,
    "Electrolyte Imbalance Syndrome": 108,

    "Iron Deficiency": 109,
    "Iron Overload": 110,
    "Vitamin B12 Deficiency": 111,
    "Vitamin D Deficiency": 112,
    "Folate Deficiency": 113,
    "Nutritional Deficiency Pattern": 114,

    "Acute Inflammation": 115,
    "Chronic Inflammation": 116,
    "Systemic Inflammatory Response": 117,
    "Possible Infection / Sepsis Risk": 118,

    "Myocardial Injury": 119,
    "Cardiac Stress Pattern": 120,
    "Heart Failure Risk": 121,

    "Bleeding Risk": 122,
    "Proteinuria": 123,
    "Glycosuria": 124,

    # Fallback
    "No significant abnormality detected": 114
}

# =====================================================
# RECOMMENDATION LOADER
# =====================================================
def load_recommendations(path="recommendation.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def get_recommendation(disease_id, lang, rec_data):
    for item in rec_data:
        if item["disease_id"] == disease_id and item["lang"] == lang:
            return item["recommendation"]
    return {"do": [], "dont": [], "home_remedies": []}

# =====================================================
# ADAPTER: confidence → probability
# =====================================================
def adapt_predictions(raw_results):
    adapted = []
    for r in raw_results:
        adapted.append({
            "disease": r["disease"],
            "probability": r["confidence"],
            "evidence": r["evidence"]
        })
    return adapted

# =====================================================
# OVERALL SEVERITY
# =====================================================
def severity_rank(level):
    return {"Normal": 0, "Mild": 1, "Moderate": 2, "Severe": 3}.get(level, 0)

def overall_severity(diagnoses):
    worst = "Normal"

    for d in diagnoses:
        for ev in d.get("evidence", []):
            if "severity:" in ev:
                level = ev.split("severity:")[-1].strip()
                if severity_rank(level) > severity_rank(worst):
                    worst = level

    if worst == "Severe":
        return "High"
    if worst == "Moderate":
        return "Moderate"
    return "Normal"

# =====================================================
# FINAL OUTPUT BUILDER
# =====================================================
def build_final_output(labs, raw_results, lang="en"):
    rec_data = load_recommendations()

    # Convert confidence → probability
    diagnoses = adapt_predictions(raw_results)

    # Top 3
    top = diagnoses[:3]

    # Add rank + disease_id
    for i, d in enumerate(top, start=1):
        d["rank"] = i
        d["disease_id"] = DISEASE_ID_MAP.get(d["disease"], 0)

    # Overall probability
    avg_prob = round(
        sum(d["probability"] for d in top) / len(top),
        1
    ) if top else 0

    # Severity summary
    sev_level = overall_severity(top)
    sev_action, sev_color = severity_action_and_color(sev_level)

    # Recommendation from top disease
    top_id = top[0]["disease_id"] if top else 0
    recommendation = get_recommendation(top_id, lang, rec_data)

    return {
        "input_method": "Report Extraction",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),

        "overall_model_probability_percent": avg_prob,
        "severity_level": sev_level,
        "severity_action": sev_action,
        "severity_color": sev_color,

        "diagnoses": top,

        "disease_specific_recommendation": {
            "source": "top_prediction",
            "lang": lang,
            **recommendation
        },

        "labs": labs
    }
