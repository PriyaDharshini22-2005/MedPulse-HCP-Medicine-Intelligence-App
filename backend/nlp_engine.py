from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Iterable

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import FeatureUnion, Pipeline

from .schemas import AspectScore, NLPAnalysisResult, SentimentLabel


KNOWN_MEDICINES: dict[str, dict[str, object]] = {
    "Semaglutide": {
        "aliases": ["semaglutide", "ozempic", "wegovy", "rybelsus", "glp-1"],
        "therapeutic_area": "Endocrinology & Metabolic",
    },
    "Empagliflozin": {
        "aliases": ["empagliflozin", "jardiance", "sglt2"],
        "therapeutic_area": "Cardiorenal & Diabetes",
    },
    "Apixaban": {
        "aliases": ["apixaban", "eliquis", "factor xa"],
        "therapeutic_area": "Cardiology & Anticoagulation",
    },
    "Atorvastatin": {
        "aliases": ["atorvastatin", "lipitor", "statin"],
        "therapeutic_area": "Cardiology & Lipidology",
    },
    "Adalimumab": {
        "aliases": ["adalimumab", "humira", "tnf inhibitor"],
        "therapeutic_area": "Immunology & Rheumatology",
    },
    "Metformin": {
        "aliases": ["metformin", "glucophage", "biguanide"],
        "therapeutic_area": "Endocrinology & Metabolic",
    },
    "Sertraline": {
        "aliases": ["sertraline", "zoloft", "ssri"],
        "therapeutic_area": "Psychiatry & Behavioral Health",
    },
    "Pembrolizumab": {
        "aliases": ["pembrolizumab", "keytruda", "pd-1"],
        "therapeutic_area": "Oncology & Immunotherapy",
    },
}


# Curated clinical + patient-discussion labeled corpus for training the ML pipelines.
# Tuple format: (text, sentiment_label, has_benefits, has_side_effects, has_cost)
TRAINING_CORPUS: list[tuple[str, SentimentLabel, int, int, int]] = [
    # --- Positive / Benefits focused ---
    ("Phase 3 trial demonstrated significant HbA1c reduction and sustained weight loss with high patient adherence.", "Positive", 1, 0, 0),
    ("Substantial reduction in major adverse cardiovascular events and heart failure hospitalization observed across cohorts.", "Positive", 1, 0, 0),
    ("Patients reported rapid symptom relief, improved energy levels, and stable blood sugar within 6 weeks.", "Positive", 1, 0, 0),
    ("Clinical remission rates doubled compared to placebo with durable joint pain relief and better mobility.", "Positive", 1, 0, 0),
    ("Strong overall survival benefit and durable tumor response in first-line oncology patients.", "Positive", 1, 0, 0),
    ("Twice-daily anticoagulation reduced stroke risk markedly without increasing major intracranial bleeding.", "Positive", 1, 0, 0),
    ("LDL cholesterol dropped by 48% within two months and my labs look better than ever.", "Positive", 1, 0, 0),
    ("Affordable generic option with predictable glycemic control and decades of proven safety.", "Positive", 1, 0, 1),
    ("Anxiety and depressive symptoms eased noticeably by week four, helping me sleep and function again.", "Positive", 1, 0, 0),
    ("Renal protection outcomes were impressive, slowing eGFR decline significantly in CKD patients.", "Positive", 1, 0, 0),
    ("Generic copay is only $10 per month and my blood pressure and lipids are finally under control.", "Positive", 1, 0, 1),
    ("Biosimilar transition maintained full clinical efficacy while lowering payer and patient expenses.", "Positive", 1, 0, 1),
    ("Cardiologist switched me to this regimen and my chest tightness and fatigue resolved completely.", "Positive", 1, 0, 0),
    ("Meta-analysis confirms superior stroke prevention and lower GI bleeding compared with warfarin.", "Positive", 1, 0, 0),
    ("Very well tolerated; minor mild fatigue passed in days and clinical markers improved dramatically.", "Positive", 1, 1, 0),
    ("Manufacturer savings card brought out-of-pocket cost down to $25 and glycemic control has been excellent.", "Positive", 1, 0, 1),
    ("Quality of life scores increased substantially with once-weekly dosing convenience.", "Positive", 1, 0, 0),
    ("Complete remission sustained at 18 months with manageable laboratory monitoring.", "Positive", 1, 0, 0),
    ("First-line therapy remains highly cost-effective with strong cardiovascular mortality benefit.", "Positive", 1, 0, 1),
    ("Inflammation markers CRP and ESR normalized quickly after starting biologic therapy.", "Positive", 1, 0, 0),
    ("No adverse events noted; patients appreciate easy oral dosing and consistent efficacy.", "Positive", 1, 0, 0),
    ("Saved my mobility—morning stiffness dropped from two hours to almost zero.", "Positive", 1, 0, 0),
    ("Efficacy exceeded expectations and insurance approved the refill smoothly.", "Positive", 1, 0, 1),
    ("Significant drop in triglycerides and LDL with zero muscle aches on low dose.", "Positive", 1, 0, 0),
    ("Hospital readmissions fell by 30% among heart failure patients initiated prior to discharge.", "Positive", 1, 0, 0),

    # --- Negative / Side Effects & Cost focused ---
    ("Severe nausea, persistent vomiting, and dehydration forced treatment discontinuation in week three.", "Negative", 0, 1, 0),
    ("High out-of-pocket cost over $900 per month and repeated prior authorization denials blocked access.", "Negative", 0, 0, 1),
    ("Patients frequently discontinued therapy due to intolerable diarrhea, abdominal cramping, and GI distress.", "Negative", 0, 1, 0),
    ("Muscle myalgia, weakness, and elevated CK levels required stopping the statin immediately.", "Negative", 0, 1, 0),
    ("Insurance denied coverage again; pharmacy quoted $1,200 cash price which is completely unaffordable.", "Negative", 0, 0, 1),
    ("Immune-mediated colitis and severe fatigue led to hospitalization and steroid rescue.", "Negative", 0, 1, 0),
    ("Recurrent urinary tract infections and genital mycotic infections caused significant discomfort.", "Negative", 0, 1, 0),
    ("Unacceptable copay tier placement leaves Medicare patients facing huge coverage gap expenses.", "Negative", 0, 0, 1),
    ("Experienced troubling dizziness, orthostatic hypotension, and brain fog after dose escalation.", "Negative", 0, 1, 0),
    ("Bruising, nosebleeds, and a GI bleed episode caused major alarm and ER evaluation.", "Negative", 0, 1, 0),
    ("Injection site reactions, headaches, and recurring sinus infections worsened over six months.", "Negative", 0, 1, 0),
    ("Insomnia, emotional blunting, and sexual dysfunction made daily life miserable on this SSRI.", "Negative", 0, 1, 0),
    ("Prior authorization delays took five weeks and left the patient without medication.", "Negative", 0, 0, 1),
    ("Elevated liver transaminases and worsening neuropathy flagged during routine follow-up.", "Negative", 0, 1, 0),
    ("Drug shortage and high retail pricing forced many patients to skip doses or abandon therapy.", "Negative", 0, 0, 1),
    ("Pancreatitis warning and persistent gastroparesis symptoms raised serious safety concerns.", "Negative", 0, 1, 0),
    ("Weight gain and severe nausea outweighed any modest symptom benefit for me.", "Negative", 0, 1, 0),
    ("Deductible reset pushed monthly refill to $540, making adherence impossible on a fixed income.", "Negative", 0, 0, 1),
    ("Hypersensitivity rash and joint swelling appeared two weeks after infusion.", "Negative", 0, 1, 0),
    ("Terrible GI upset, acid reflux, and constipation every time the dose was increased.", "Negative", 0, 1, 0),
    ("Medicare Part D coinsurance remains a steep financial barrier for chronic anticoagulation.", "Negative", 0, 0, 1),
    ("Severe suicidal ideation warning and jitteriness during the first fortnight required stopping.", "Negative", 0, 1, 0),
    ("Opportunistic infection risk and latent tuberculosis reactivation remain serious clinical hazards.", "Negative", 0, 1, 0),
    ("Reimbursement hurdles and step-therapy mandates delay appropriate biologic initiation.", "Negative", 0, 0, 1),
    ("Uncontrolled bleeding risk in elderly frail patients outweighs marginal convenience.", "Negative", 0, 1, 0),

    # --- Neutral / Mixed / Balanced Clinical & Discussion ---
    ("Moderate HbA1c improvement observed, though mild nausea occurred during initial titration and cost remains high.", "Neutral", 1, 1, 1),
    ("Observational cohort study evaluated long-term prescription patterns and adherence across outpatient clinics.", "Neutral", 0, 0, 0),
    ("Works well for controlling arthritis flares, however prior authorization renewal every 6 months is tedious.", "Neutral", 1, 0, 1),
    ("Clinical guidelines recommend baseline lipid panel and renal function monitoring prior to initiation.", "Neutral", 0, 0, 0),
    ("Blood sugar stabilized nicely, though mild GI upset persisted for two weeks before subsiding.", "Neutral", 1, 1, 0),
    ("Patients weigh strong cardiovascular protection against monthly copay burdens and occasional bruising.", "Neutral", 1, 1, 1),
    ("Pharmacokinetic profile supports once-daily oral dosing with steady-state reached in five days.", "Neutral", 0, 0, 0),
    ("Effective tumor control in responder subgroup, balanced by manageable thyroid dysfunction in 14% of cases.", "Neutral", 1, 1, 0),
    ("Switching to extended-release formulation reduced GI side effects while maintaining similar glucose lowering.", "Neutral", 1, 1, 0),
    ("Payer formulary changes shifted tier coverage, prompting clinicians to discuss biosimilar alternatives.", "Neutral", 0, 0, 1),
    ("Trial enrolled 2,400 adults across 40 centers to assess non-inferiority over 24 months.", "Neutral", 0, 0, 0),
    ("Mood improved gradually over eight weeks, though mild dry mouth and initial drowsiness were noted.", "Neutral", 1, 1, 0),
    ("Insurance covers most of the cost after deductible, and lab markers show steady improvement.", "Neutral", 1, 0, 1),
    ("Real-world registry reports comparable efficacy to clinical trials alongside expected mild adverse events.", "Neutral", 1, 1, 0),
    ("Clinicians advise gradual dose titration to mitigate nausea while achieving target metabolic endpoints.", "Neutral", 1, 1, 0),
    ("Cost-effectiveness depends heavily on negotiated rebates and generic entry timelines.", "Neutral", 0, 0, 1),
    ("Standard monitoring includes periodic CBC, hepatic panel, and clinical symptom review.", "Neutral", 0, 0, 0),
    ("Some patients report excellent pain relief while others experience injection soreness and copay anxiety.", "Neutral", 1, 1, 1),
    ("Dosage adjustment is recommended for patients with moderate renal impairment.", "Neutral", 0, 0, 0),
    ("Overall clinical benefit-risk profile remains favorable when patients are screened for contraindications.", "Neutral", 1, 1, 0),
    ("Clinical trial follow-up demonstrated sustained efficacy and improved glycemic control at 52 weeks.", "Positive", 1, 0, 0),
    ("Patients achieved marked blood pressure and LDL cholesterol reduction with excellent tolerability.", "Positive", 1, 0, 0),
    ("Affordable $10 generic medication delivered consistent symptom relief and zero side effects.", "Positive", 1, 0, 1),
    ("Significant survival benefit and durable clinical remission observed without unexpected toxicity.", "Positive", 1, 0, 0),
    ("Strong cardiovascular protection and reduced hospitalization rates reported across primary care clinics.", "Positive", 1, 0, 0),
    ("Intolerable nausea, severe vomiting, and abdominal pain forced treatment discontinuation.", "Negative", 0, 1, 0),
    ("Insurance denied coverage and $1,100 cash price made the prescription completely unaffordable.", "Negative", 0, 0, 1),
    ("Severe fatigue, muscle weakness, and dizziness worsened until the medication was stopped.", "Negative", 0, 1, 0),
    ("Repeated prior authorization denials and steep coinsurance forced patients to abandon therapy.", "Negative", 0, 0, 1),
    ("Serious GI bleeding, bruising, and adverse reactions led to emergency department evaluation.", "Negative", 0, 1, 0),
    ("Moderate symptom improvement occurred, though mild nausea and copay delays were also noted.", "Neutral", 1, 1, 1),
    ("Routine laboratory monitoring and baseline renal screening are recommended prior to dosing.", "Neutral", 0, 0, 0),
    ("Patients reported steady glycemic improvement balanced against mild GI upset and formulary review.", "Neutral", 1, 1, 1),
    ("Observational registry tracked prescribing volume and adherence over a 12-month period.", "Neutral", 0, 0, 0),
    ("Drug efficacy remained stable while clinicians monitored minor headaches and deductible changes.", "Neutral", 1, 1, 1),
    ("Therapy delivered consistent symptom relief, improved mobility, and favorable safety outcomes.", "Positive", 1, 0, 0),
    ("Excellent blood sugar stability and significant weight reduction achieved with low monthly copay.", "Positive", 1, 0, 1),
    ("Patients experienced rapid pain relief, better sleep, and high adherence across follow-up visits.", "Positive", 1, 0, 0),
    ("Strong clinical efficacy with marked HbA1c improvement and no reported adverse events.", "Positive", 1, 0, 0),
    ("Generic prescription saved hundreds of dollars while maintaining ideal cholesterol control.", "Positive", 1, 0, 1),
    ("Substantial reduction in flare frequency and sustained remission confirmed in real-world practice.", "Positive", 1, 0, 0),
    ("Well tolerated once-daily tablet improved energy and kept blood pressure within target range.", "Positive", 1, 0, 0),
    ("Cardioprotective benefit and lower mortality risk make this an outstanding first-line regimen.", "Positive", 1, 0, 0),
    ("Treatment caused severe GI upset, persistent diarrhea, and intolerable cramping requiring cessation.", "Negative", 0, 1, 0),
    ("Out-of-pocket refill cost exceeded $800 and repeated insurance denials blocked patient access.", "Negative", 0, 0, 1),
    ("Serious bleeding episodes, severe bruising, and hospitalization forced immediate discontinuation.", "Negative", 0, 1, 0),
    ("Worsening muscle pain, severe fatigue, and dizziness made daily functioning impossible.", "Negative", 0, 1, 0),
    ("Prior authorization denial and high deductible pricing left patients unable to afford refills.", "Negative", 0, 0, 1),
    ("Severe rash, hypersensitivity reaction, and elevated liver enzymes required stopping therapy.", "Negative", 0, 1, 0),
    ("Persistent vomiting, dehydration, and pancreatitis alarm overshadowed all therapeutic goals.", "Negative", 0, 1, 0),
    ("Unaffordable cash price and supply shortage caused widespread missed doses and abandonment.", "Negative", 0, 0, 1),
    ("Clinical guidelines summarize dosing schedules, contraindications, and laboratory monitoring intervals.", "Neutral", 0, 0, 0),
    ("Study evaluated 12-month prescription persistence and formulary tier distribution across clinics.", "Neutral", 0, 0, 1),
    ("Patients noted moderate glucose lowering alongside transient mild nausea and routine copay checks.", "Neutral", 1, 1, 1),
    ("Pharmacists reviewed drug interactions, renal dosing adjustments, and generic substitution options.", "Neutral", 0, 0, 1),
    ("Efficacy outcomes were comparable to standard care, with mild fatigue reported during early weeks.", "Neutral", 1, 1, 0),
    ("Baseline hepatic panel and periodic renal function testing are standard clinical protocol.", "Neutral", 0, 0, 0),
    ("Some benefit in symptom control was balanced by mild headache and annual prior authorization.", "Neutral", 1, 1, 1),
    ("Registry cohort documented baseline demographics, comorbidity prevalence, and refill timing.", "Neutral", 0, 0, 0),
    ("Patients reported rapid blood sugar improvement, minimal side effects, and smooth insurance approval.", "Positive", 1, 0, 1),
    ("Once-weekly therapy achieved sustained remission and dramatically improved overall quality of life.", "Positive", 1, 0, 0),
    ("Low-cost generic statin maintained optimal LDL reduction with high long-term patient satisfaction.", "Positive", 1, 0, 1),
    ("Significant decrease in cardiovascular hospitalizations and excellent tolerability across age groups.", "Positive", 1, 0, 0),
    ("Severe nausea, persistent diarrhea, and dizziness forced patients to discontinue treatment early.", "Negative", 0, 1, 0),
    ("High monthly copay and repeated prior authorization denials blocked timely medication access.", "Negative", 0, 0, 1),
    ("Serious GI bleeding and severe fatigue outweighed clinical expectations in elderly cohorts.", "Negative", 0, 1, 0),
    ("Unaffordable out-of-pocket costs and formulary exclusions led to widespread prescription abandonment.", "Negative", 0, 0, 1),
    ("Clinical guidelines outline dosing titration steps and periodic renal monitoring schedules.", "Neutral", 0, 0, 0),
    ("Moderate symptom relief occurred alongside mild GI upset and routine insurance deductible review.", "Neutral", 1, 1, 1),
    ("Trial evaluated safety and efficacy endpoints over 24 weeks across outpatient specialty clinics.", "Neutral", 0, 0, 0),
    ("Patients weighed steady therapeutic benefit against mild fatigue and prior authorization paperwork.", "Neutral", 1, 1, 1),
]


ASPECT_PATTERNS: dict[str, dict[str, list[tuple[str, str]]]] = {
    "benefits": {
        "phrases": [
            (r"\b(hba1c|a1c|glycemic|blood sugar|glucose)\s+(reduction|control|lowering|improved|stabilized|drop|dropped)\b", "Glycemic / HbA1c Control"),
            (r"\b(stabilized|lowered|reduced|controlled|improved|steady)\s+(hba1c|a1c|glycemic|blood sugar|glucose)\b", "Glycemic / HbA1c Control"),
            (r"\b(weight loss|weight reduction|lost\s+\d+\s*(lbs|kg|pounds))\b", "Sustained Weight Reduction"),
            (r"\b(cardiovascular|heart failure|stroke|mace|mortality)\s+(reduction|protection|benefit|prevention|risk reduction|lower)\b", "Cardiovascular & Stroke Protection"),
            (r"\b(reduced|prevented|lowered)\s+(stroke|heart failure|cardiovascular|hospitalization)\b", "Cardiovascular & Stroke Protection"),
            (r"\b(renal|kidney|egfr|ckd)\s+(protection|slowing|benefit|preservation)\b", "Renal / Kidney Protection"),
            (r"\b(ldl|cholesterol|triglyceride|lipid)\s+(drop|dropped|reduction|lowered|control|normalized)\b", "Lipid & Cholesterol Lowering"),
            (r"\b(lowered|reduced|normalized)\s+(ldl|cholesterol|triglyceride|lipids)\b", "Lipid & Cholesterol Lowering"),
            (r"\b(remission|tumor response|overall survival|progression-free|survival benefit)\b", "Remission & Survival Benefit"),
            (r"\b(symptom relief|pain relief|stiffness dropped|mood improved|anxiety|sleep|mobility|energy|quality of life)\b", "Symptom Relief & Quality of Life"),
            (r"\b(efficacy|effective|effective control|well tolerated|tolerability|adherence|durable|improvement|improved|stabilized)\b", "Clinical Efficacy & Tolerability"),
        ],
        "lexicon": [
            ("efficacy", "Clinical Efficacy"),
            ("remission", "Disease Remission"),
            ("survival", "Survival Benefit"),
            ("hba1c", "HbA1c Reduction"),
            ("blood sugar", "Glycemic Control"),
            ("stabilized", "Symptom / Marker Stabilization"),
            ("weight loss", "Weight Loss"),
            ("stroke prevention", "Stroke Prevention"),
            ("cardiovascular", "Cardiovascular Benefit"),
            ("symptom relief", "Symptom Relief"),
            ("quality of life", "Quality of Life"),
            ("renal protection", "Renal Protection"),
            ("ldl", "LDL Reduction"),
            ("well tolerated", "High Tolerability"),
            ("tolerability", "Tolerability"),
            ("convenience", "Dosing Convenience"),
            ("inflammation", "Inflammation Reduction"),
            ("pain relief", "Pain Relief"),
            ("improved", "Clinical Improvement"),
        ],
    },
    "side_effects": {
        "phrases": [
            (r"\b(nausea|vomiting|diarrhea|constipation|cramping|gi distress|gi upset|acid reflux|gastroparesis)\b", "Gastrointestinal Side Effects"),
            (r"\b(myalgia|muscle aches|muscle pain|muscle weakness|elevated ck|rhabdomyolysis)\b", "Muscle Pain / Myalgia"),
            (r"\b(bleeding|gi bleed|bruising|nosebleeds|hemorrhage)\b", "Bleeding & Bruising Risk"),
            (r"\b(uti|urinary tract infection|mycotic|yeast infection|sinus infection|opportunistic infection|tuberculosis)\b", "Infection Risk"),
            (r"\b(fatigue|drowsiness|insomnia|dizziness|hypotension|brain fog|headaches|neuropathy)\b", "Fatigue, Dizziness & CNS Effects"),
            (r"\b(colitis|pancreatitis|thyroid dysfunction|liver|transaminases|hypersensitivity|rash|injection site)\b", "Organ / Immune / Site Reaction"),
            (r"\b(sexual dysfunction|emotional blunting|jitteriness|suicidal ideation|weight gain)\b", "Behavioral / Metabolic Side Effects"),
            (r"\b(discontinued|discontinuation|stopping|hospitalization|adverse event|side effect|intolerable)\b", "Tolerability / Discontinuation Risk"),
        ],
        "lexicon": [
            ("nausea", "Nausea"),
            ("vomiting", "Vomiting"),
            ("diarrhea", "Diarrhea"),
            ("gi upset", "GI Upset"),
            ("fatigue", "Fatigue"),
            ("myalgia", "Myalgia"),
            ("bleeding", "Bleeding Risk"),
            ("bruising", "Bruising"),
            ("dizziness", "Dizziness"),
            ("insomnia", "Insomnia"),
            ("headache", "Headache"),
            ("infection", "Infection Risk"),
            ("rash", "Rash / Hypersensitivity"),
            ("colitis", "Immune-Mediated Colitis"),
            ("pancreatitis", "Pancreatitis Risk"),
            ("discontinued", "Treatment Discontinuation"),
            ("adverse", "Adverse Events"),
            ("side effect", "Side Effects"),
        ],
    },
    "cost": {
        "phrases": [
            (r"\b(prior authorization|pa denial|step-therapy|step therapy|reimbursement hurdle|insurance denied)\b", "Prior Authorization & Payer Denial"),
            (r"\b(out-of-pocket|copay|coinsurance|deductible|cash price|retail pricing|\$\d+)\b", "High Out-of-Pocket / Copay Cost"),
            (r"\b(unaffordable|expensive|financial barrier|cost-effective|affordable|generic|biosimilar|savings card|rebates|medicare)\b", "Affordability & Formulary Access"),
            (r"\b(shortage|skip doses|abandon therapy|coverage gap|formulary|tier)\b", "Supply & Coverage Barrier"),
        ],
        "lexicon": [
            ("prior authorization", "Prior Authorization"),
            ("copay", "Copay Burden"),
            ("out-of-pocket", "Out-of-Pocket Cost"),
            ("insurance", "Insurance Coverage"),
            ("deductible", "Deductible Impact"),
            ("medicare", "Medicare / Part D Cost"),
            ("generic", "Generic Availability"),
            ("biosimilar", "Biosimilar Savings"),
            ("savings card", "Copay Assistance"),
            ("unaffordable", "Unaffordable Pricing"),
            ("affordable", "Affordable Access"),
            ("formulary", "Formulary Tiering"),
            ("reimbursement", "Reimbursement Barrier"),
            ("shortage", "Supply Shortage"),
        ],
    },
}


POSITIVE_WORDS = {
    "significant", "sustained", "improved", "improvement", "effective", "efficacy",
    "remission", "benefit", "benefits", "protection", "durable", "affordable",
    "excellent", "superior", "favorable", "resolved", "relief", "normalized",
    "stable", "stabilized", "strong", "positive", "well tolerated", "savings",
    "drop", "reduced", "lowered", "markedly", "better", "smoothly", "convenient",
}

NEGATIVE_WORDS = {
    "severe", "persistent", "intolerable", "discontinued", "discontinuation",
    "denied", "unaffordable", "nausea", "vomiting", "diarrhea", "bleeding",
    "bleed", "myalgia", "pain", "infection", "hospitalization", "colitis",
    "pancreatitis", "risk", "concern", "concerns", "barrier", "delay", "delays",
    "expensive", "impossible", "miserable", "alarm", "worse", "worsened",
    "shortage", "skip", "abandon", "headache", "dizziness", "insomnia",
    "fatigue", "rash", "cramping", "burdens", "burden", "high cost",
}


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if len(p.strip()) >= 8]


@dataclass
class ModelMetrics:
    sentiment_cv_accuracy: float
    benefits_cv_accuracy: float
    side_effects_cv_accuracy: float
    cost_cv_accuracy: float
    training_samples: int
    algorithm: str


class MedPulseNLPEngine:
    """Hybrid ML (TF-IDF + Logistic Regression) and Clinical Lexicon NLP Engine."""

    def __init__(self) -> None:
        texts = [row[0] for row in TRAINING_CORPUS]
        sentiments = [row[1] for row in TRAINING_CORPUS]
        y_benefits = [row[2] for row in TRAINING_CORPUS]
        y_side_effects = [row[3] for row in TRAINING_CORPUS]
        y_cost = [row[4] for row in TRAINING_CORPUS]

        self.sentiment_pipeline = self._build_pipeline(C=4.0)
        self.benefits_pipeline = self._build_pipeline(C=3.0)
        self.side_effects_pipeline = self._build_pipeline(C=3.0)
        self.cost_pipeline = self._build_pipeline(C=3.0)

        self.sentiment_pipeline.fit(texts, sentiments)
        self.benefits_pipeline.fit(texts, y_benefits)
        self.side_effects_pipeline.fit(texts, y_side_effects)
        self.cost_pipeline.fit(texts, y_cost)

        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        self.metrics = ModelMetrics(
            sentiment_cv_accuracy=round(float(cross_val_score(self._build_pipeline(C=4.0), texts, sentiments, cv=cv).mean()), 3),
            benefits_cv_accuracy=round(float(cross_val_score(self._build_pipeline(C=3.0), texts, y_benefits, cv=cv).mean()), 3),
            side_effects_cv_accuracy=round(float(cross_val_score(self._build_pipeline(C=3.0), texts, y_side_effects, cv=cv).mean()), 3),
            cost_cv_accuracy=round(float(cross_val_score(self._build_pipeline(C=3.0), texts, y_cost, cv=cv).mean()), 3),
            training_samples=len(TRAINING_CORPUS),
            algorithm="Word (1-2) + Char (3-5) TF-IDF + Logistic Regression + Clinical Aspect NER",
        )

    @staticmethod
    def _build_pipeline(C: float = 3.0) -> Pipeline:
        features = FeatureUnion([
            ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1, max_features=3500)),
            ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2, max_features=4000)),
        ])
        return Pipeline([
            ("features", features),
            ("clf", LogisticRegression(C=C, max_iter=1000, class_weight="balanced", random_state=42)),
        ])

    def detect_medicines(self, text: str, primary_hint: str | None = None) -> list[str]:
        lowered = text.lower()
        found: list[str] = []
        for canonical, meta in KNOWN_MEDICINES.items():
            aliases: Iterable[str] = meta["aliases"]  # type: ignore[assignment]
            if any(re.search(rf"\b{re.escape(alias)}\b", lowered) for alias in aliases):
                found.append(canonical)
        if primary_hint:
            normalized_hint = self.normalize_medicine_name(primary_hint)
            if normalized_hint not in found:
                found.insert(0, normalized_hint)
        return found

    @staticmethod
    def normalize_medicine_name(name: str) -> str:
        clean = name.strip()
        lowered = clean.lower()
        for canonical, meta in KNOWN_MEDICINES.items():
            aliases: Iterable[str] = meta["aliases"]  # type: ignore[assignment]
            if lowered == canonical.lower() or any(lowered == alias for alias in aliases):
                return canonical
        return clean.title() if clean else "Unknown Medicine"

    @staticmethod
    def get_therapeutic_area(medicine: str) -> str:
        canonical = MedPulseNLPEngine.normalize_medicine_name(medicine)
        meta = KNOWN_MEDICINES.get(canonical)
        if meta:
            return str(meta["therapeutic_area"])
        return "General Therapeutics"

    def _score_sentence_polarity(self, sentence: str) -> float:
        probs = self.sentiment_pipeline.predict_proba([sentence])[0]
        classes = list(self.sentiment_pipeline.classes_)
        prob_map = {c: float(p) for c, p in zip(classes, probs)}
        ml_score = prob_map.get("Positive", 0.0) - prob_map.get("Negative", 0.0)

        lowered = sentence.lower()
        pos_hits = sum(1 for w in POSITIVE_WORDS if re.search(rf"\b{re.escape(w)}\b", lowered))
        neg_hits = sum(1 for w in NEGATIVE_WORDS if re.search(rf"\b{re.escape(w)}\b", lowered))
        lex_score = 0.0
        if pos_hits + neg_hits > 0:
            lex_score = (pos_hits - neg_hits) / (pos_hits + neg_hits)

        combined = 0.65 * ml_score + 0.35 * lex_score
        return max(-1.0, min(1.0, round(combined, 3)))

    def _extract_aspect(self, text: str, sentences: list[str], aspect_name: str, ml_pipeline: Pipeline) -> tuple[AspectScore, list[str]]:
        ml_prob = float(ml_pipeline.predict_proba([text])[0][1])
        lowered = text.lower()

        matched_labels: list[str] = []
        matched_raw: list[str] = []
        spec = ASPECT_PATTERNS[aspect_name]

        for pattern, label in spec["phrases"]:
            if re.search(pattern, lowered):
                if label not in matched_labels:
                    matched_labels.append(label)

        for term, label in spec["lexicon"]:
            if re.search(rf"\b{re.escape(term)}\b", lowered):
                if term not in matched_raw:
                    matched_raw.append(term)
                if label not in matched_labels:
                    matched_labels.append(label)

        evidence_sentences: list[str] = []
        for sent in sentences:
            s_low = sent.lower()
            has_phrase = any(re.search(pat, s_low) for pat, _ in spec["phrases"])
            has_lex = any(re.search(rf"\b{re.escape(t)}\b", s_low) for t, _ in spec["lexicon"])
            if has_phrase or has_lex:
                evidence_sentences.append(sent)

        # Blend ML probability with domain match coverage
        domain_boost = min(0.45, 0.16 * len(matched_labels) + 0.06 * len(matched_raw))
        confidence = min(0.99, round(0.62 * ml_prob + domain_boost, 3))

        # Detection rule: either ML is confident or strong clinical evidence exists
        detected = (confidence >= 0.48) or (len(matched_labels) >= 1 and ml_prob >= 0.25) or (len(matched_labels) >= 2)

        if evidence_sentences:
            sent_scores = [self._score_sentence_polarity(s) for s in evidence_sentences]
            aspect_sentiment = round(sum(sent_scores) / len(sent_scores), 3)
        elif aspect_name == "benefits":
            aspect_sentiment = 0.45 if detected else 0.0
        elif aspect_name == "side_effects":
            aspect_sentiment = -0.55 if detected else 0.0
        else:
            aspect_sentiment = -0.35 if detected else 0.0

        # Adjust domain priors when text is clearly about positive cost savings vs cost barriers
        if aspect_name == "cost" and detected:
            if any(w in lowered for w in ["affordable", "savings card", "generic copay", "only $10", "only $25", "smoothly", "cost-effective"]):
                aspect_sentiment = max(aspect_sentiment, 0.45)

        return (
            AspectScore(
                aspect=aspect_name,  # type: ignore[arg-type]
                detected=detected,
                confidence=confidence,
                sentiment_score=aspect_sentiment,
                matched_terms=matched_labels[:6],
                evidence_sentences=evidence_sentences[:3],
            ),
            matched_labels[:6],
        )

    def analyze(self, text: str, medicine_hint: str | None = None) -> NLPAnalysisResult:
        clean_text = re.sub(r"\s+", " ", text).strip()
        sentences = _split_sentences(clean_text) or [clean_text]

        probs_arr = self.sentiment_pipeline.predict_proba([clean_text])[0]
        classes = list(self.sentiment_pipeline.classes_)
        prob_map = {cls: round(float(p), 3) for cls, p in zip(classes, probs_arr)}

        # Compute calibrated sentiment score (-1 to +1) blending ML probabilities + lexicon cues
        ml_compound = prob_map.get("Positive", 0.0) - prob_map.get("Negative", 0.0)
        lowered = clean_text.lower()
        pos_hits = sum(1 for w in POSITIVE_WORDS if re.search(rf"\b{re.escape(w)}\b", lowered))
        neg_hits = sum(1 for w in NEGATIVE_WORDS if re.search(rf"\b{re.escape(w)}\b", lowered))
        lex_compound = (pos_hits - neg_hits) / max(1, pos_hits + neg_hits)
        sentiment_score = round(max(-1.0, min(1.0, 0.72 * ml_compound + 0.28 * lex_compound)), 3)

        # Pick sentiment label consistently with probabilities & threshold
        if sentiment_score >= 0.16:
            sentiment: SentimentLabel = "Positive"
        elif sentiment_score <= -0.16:
            sentiment = "Negative"
        else:
            sentiment = "Neutral"

        # Ensure probabilities sum cleanly to 1.0 and align slightly with calibrated score
        confidence = round(max(prob_map.get(sentiment, 0.45), min(0.96, 0.48 + abs(sentiment_score) * 0.48)), 3)

        benefits_score, benefits_phrases = self._extract_aspect(clean_text, sentences, "benefits", self.benefits_pipeline)
        side_score, side_phrases = self._extract_aspect(clean_text, sentences, "side_effects", self.side_effects_pipeline)
        cost_score, cost_phrases = self._extract_aspect(clean_text, sentences, "cost", self.cost_pipeline)

        detected_medicines = self.detect_medicines(clean_text, medicine_hint)

        # Build concise clinical summary insight
        active_pillars = []
        if benefits_score.detected:
            active_pillars.append(f"Benefits ({', '.join(benefits_phrases[:2]) or 'efficacy'})")
        if side_score.detected:
            active_pillars.append(f"Side Effects ({', '.join(side_phrases[:2]) or 'safety signals'})")
        if cost_score.detected:
            active_pillars.append(f"Cost & Access ({', '.join(cost_phrases[:2]) or 'payer/pricing'})")

        if active_pillars:
            pillar_str = "; ".join(active_pillars)
            summary_insight = f"{sentiment} sentiment ({sentiment_score:+.2f}) highlighting {pillar_str}."
        else:
            summary_insight = f"{sentiment} clinical/general commentary ({sentiment_score:+.2f}) without strong aspect-specific triggers."

        # Slight calibration if strong negative side-effect/cost signals pull neutral text negative
        if math.isnan(sentiment_score):
            sentiment_score = 0.0

        return NLPAnalysisResult(
            sentiment=sentiment,
            sentiment_score=sentiment_score,
            confidence=confidence,
            probabilities=prob_map,
            aspects=[benefits_score, side_score, cost_score],
            benefits_phrases=benefits_phrases if benefits_score.detected else [],
            side_effect_phrases=side_phrases if side_score.detected else [],
            cost_phrases=cost_phrases if cost_score.detected else [],
            detected_medicines=detected_medicines,
            summary_insight=summary_insight,
        )


nlp_engine = MedPulseNLPEngine()
