from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import date
import requests
from bs4 import BeautifulSoup

from .database import count_documents, insert_document, query_documents
from .nlp_engine import nlp_engine
from .schemas import DocumentRecord, SourceType


SEED_RECORDS: list[dict[str, str]] = [
    # --- Semaglutide ---
    {
        "medicine": "Semaglutide",
        "source_type": "medical_article",
        "source_name": "NEJM Clinical Trial Summary",
        "published_at": "2026-07-12",
        "title": "Cardiovascular Outcomes with Once-Weekly Semaglutide in Non-Diabetic Adults",
        "content": "Once-weekly semaglutide demonstrated a 20% reduction in major adverse cardiovascular events alongside sustained weight loss and HbA1c improvement. Mild gastrointestinal nausea occurred during early dose titration in 18% of participants.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/",
    },
    {
        "medicine": "Semaglutide",
        "source_type": "public_discussion",
        "source_name": "Patient Metabolic Forum",
        "published_at": "2026-08-04",
        "title": "Six months on Ozempic: great A1c drop but insurance PA denied twice",
        "content": "My HbA1c dropped from 8.4 to 6.1 and weight loss has been steady, which my endocrinologist is thrilled about. However, prior authorization denials delayed refills for three weeks and out-of-pocket cash pricing over $950 is unaffordable.",
    },
    {
        "medicine": "Semaglutide",
        "source_type": "public_discussion",
        "source_name": "GLP-1 Community Thread",
        "published_at": "2026-09-18",
        "title": "Struggling with persistent nausea and acid reflux after 1mg step-up",
        "content": "Ever since increasing to 1mg, severe nausea, vomiting, and fatigue hit me for three days after every injection. Blood sugar control is excellent, though I had to pause escalation due to GI distress.",
    },
    {
        "medicine": "Semaglutide",
        "source_type": "medical_article",
        "source_name": "Diabetes Care Real-World Cohort",
        "published_at": "2026-10-21",
        "title": "Real-World Persistence and Cost Barriers in GLP-1 Receptor Agonist Prescribing",
        "content": "Registry data across 14,000 patients confirmed strong glycemic control and renal protection benefits. Nevertheless, formulary step-therapy mandates and high deductible copay burdens drove 29% treatment discontinuation at 12 months.",
    },
    {
        "medicine": "Semaglutide",
        "source_type": "public_discussion",
        "source_name": "HCP Prescriber Roundtable",
        "published_at": "2026-11-15",
        "title": "Slow titration plus savings card noticeably improves adherence",
        "content": "Patients who stay on lower starting doses longer report far less nausea and much better tolerability. Combining manufacturer savings card support keeps monthly copay near $25 and prevents premature stopping.",
    },
    {
        "medicine": "Semaglutide",
        "source_type": "medical_article",
        "source_name": "JAMA Gastroenterology Review",
        "published_at": "2026-12-02",
        "title": "Evaluating Gastroparesis and Pancreatitis Signals in Post-Marketing Surveillance",
        "content": "Pharmacovigilance analyses highlight rare gastroparesis and pancreatitis concerns requiring clinician vigilance, though overall cardiovascular and metabolic efficacy remains strongly favorable.",
    },

    # --- Empagliflozin ---
    {
        "medicine": "Empagliflozin",
        "source_type": "medical_article",
        "source_name": "Lancet Cardiorenal Update",
        "published_at": "2026-07-19",
        "title": "Empagliflozin Preserves eGFR and Reduces Heart Failure Readmissions",
        "content": "SGLT2 inhibition with empagliflozin delivered marked cardiovascular mortality benefit and renal protection, slowing eGFR decline in both diabetic and non-diabetic chronic kidney disease cohorts.",
    },
    {
        "medicine": "Empagliflozin",
        "source_type": "public_discussion",
        "source_name": "Heart Failure Support Group",
        "published_at": "2026-08-22",
        "title": "Jardiance improved my breathing and swelling, watch out for hydration",
        "content": "Within a month of starting Jardiance my ankle swelling and shortness of breath improved dramatically. I did experience mild dizziness and a recurrent urinary tract infection early on, and Medicare copay was steep until deductible met.",
    },
    {
        "medicine": "Empagliflozin",
        "source_type": "medical_article",
        "source_name": "Clinical Cardiology Digest",
        "published_at": "2026-10-03",
        "title": "Safety Profile of SGLT2 Inhibitors in Older Multimorbid Adults",
        "content": "Hospitalization for heart failure fell by 30%, while genital mycotic infections and mild volume depletion dizziness were the primary adverse events observed during outpatient follow-up.",
    },
    {
        "medicine": "Empagliflozin",
        "source_type": "public_discussion",
        "source_name": "Type 2 Diabetes Forum",
        "published_at": "2026-11-28",
        "title": "Great blood sugar stability, awaiting generic relief on Medicare Part D",
        "content": "Blood sugar stabilized nicely and my cardiologist praised the kidney protection benefit. Still, Medicare coinsurance remains a steep financial barrier at $180 every refill.",
    },

    # --- Apixaban ---
    {
        "medicine": "Apixaban",
        "source_type": "medical_article",
        "source_name": "Circulation Anticoagulation Journal",
        "published_at": "2026-07-28",
        "title": "Comparative Stroke Prevention and Major Bleeding with Apixaban vs Warfarin",
        "content": "Meta-analysis confirms superior stroke prevention and significantly lower intracranial bleeding compared with warfarin in atrial fibrillation patients, with convenient twice-daily oral dosing requiring no INR labs.",
    },
    {
        "medicine": "Apixaban",
        "source_type": "public_discussion",
        "source_name": "AFib Patient Community",
        "published_at": "2026-09-02",
        "title": "Eliquis gives peace of mind against stroke, but $540 deductible hit hard",
        "content": "No dietary restrictions or weekly blood draws makes Eliquis hugely convenient and protective against stroke. Unfortunately, deductible reset pushed my monthly refill to $540, and easy bruising on my arms is noticeable.",
    },
    {
        "medicine": "Apixaban",
        "source_type": "medical_article",
        "source_name": "Geriatric Pharmacotherapy Bulletin",
        "published_at": "2026-10-14",
        "title": "Gastrointestinal Bleeding Vigilance in Frail Elderly Patients on Factor Xa Inhibitors",
        "content": "While overall stroke efficacy is robust, GI bleed risk and recurrent nosebleeds require renal dose adjustment and periodic hemoglobin checks in frail older adults.",
    },
    {
        "medicine": "Apixaban",
        "source_type": "public_discussion",
        "source_name": "Primary Care Pharmacy Thread",
        "published_at": "2026-12-01",
        "title": "Copay card savings help commercial patients; Part D patients struggle",
        "content": "Commercial insurance patients using the copay card pay $10 per month with excellent adherence, whereas seniors without supplemental coverage frequently abandon refills due to high retail pricing.",
    },

    # --- Atorvastatin ---
    {
        "medicine": "Atorvastatin",
        "source_type": "medical_article",
        "source_name": "European Heart Journal Summary",
        "published_at": "2026-07-10",
        "title": "High-Intensity Atorvastatin Outcomes in Secondary Cardiovascular Prevention",
        "content": "Atorvastatin produced a 48% reduction in LDL cholesterol and substantial reduction in recurrent myocardial infarction. Generic availability makes it one of the most cost-effective cardiovascular therapies worldwide.",
    },
    {
        "medicine": "Atorvastatin",
        "source_type": "public_discussion",
        "source_name": "Cholesterol & Heart Forum",
        "published_at": "2026-08-29",
        "title": "LDL dropped dramatically and generic copay is only $10",
        "content": "My LDL cholesterol dropped from 165 to 78 in eight weeks and my generic copay is only $10 per month. Zero muscle aches on 20mg daily and labs look better than ever.",
    },
    {
        "medicine": "Atorvastatin",
        "source_type": "public_discussion",
        "source_name": "Statin Patient Discussion",
        "published_at": "2026-10-08",
        "title": "Severe leg myalgia and fatigue forced stopping 40mg Lipitor",
        "content": "Even though my lipid panel improved, persistent muscle pain, leg weakness, and elevated CK levels made climbing stairs painful. My doctor discontinued atorvastatin to evaluate alternatives.",
    },
    {
        "medicine": "Atorvastatin",
        "source_type": "medical_article",
        "source_name": "Annals of Internal Medicine",
        "published_at": "2026-11-20",
        "title": "Distinguishing Statin-Associated Muscle Symptoms in Clinical Practice",
        "content": "Blind re-challenge trials indicate true pharmacological myalgia occurs in a smaller fraction than observational reports, supporting dose adjustment before abandoning proven cardiovascular mortality protection.",
    },

    # --- Adalimumab ---
    {
        "medicine": "Adalimumab",
        "source_type": "medical_article",
        "source_name": "Arthritis & Rheumatology Clinical Report",
        "published_at": "2026-07-24",
        "title": "Sustained Joint Remission and Biosimilar Equivalence in Rheumatoid Arthritis",
        "content": "Adalimumab and FDA-approved biosimilars demonstrated durable clinical remission, rapid CRP normalization, and better physical mobility. Latent tuberculosis screening remains mandatory due to opportunistic infection risk.",
    },
    {
        "medicine": "Adalimumab",
        "source_type": "public_discussion",
        "source_name": "Autoimmune & RA Community",
        "published_at": "2026-09-11",
        "title": "Humira gave me my mobility back, though sinus infections and PA hurdles persist",
        "content": "Morning joint stiffness dropped from two hours to almost zero and pain relief has been life-changing. Still, injection site soreness, recurring sinus infections, and annual prior authorization delays create constant stress.",
    },
    {
        "medicine": "Adalimumab",
        "source_type": "medical_article",
        "source_name": "Health Economics & Formulary Journal",
        "published_at": "2026-10-30",
        "title": "Impact of Biosimilar Formulary Transitions on Biologic Affordability",
        "content": "Switching eligible immunology patients to biosimilar adalimumab maintained clinical efficacy while cutting net payer reimbursement costs by over 45% and lowering patient out-of-pocket expenses.",
    },
    {
        "medicine": "Adalimumab",
        "source_type": "public_discussion",
        "source_name": "Crohn's Support Forum",
        "published_at": "2026-11-26",
        "title": "Insurance forced biosimilar switch—surprisingly smooth transition",
        "content": "I was nervous about formulary changes forcing a switch off brand Humira, but remission has stayed rock solid and my monthly copay dropped from $250 to $15.",
    },

    # --- Metformin ---
    {
        "medicine": "Metformin",
        "source_type": "medical_article",
        "source_name": "Endocrine Practice Guidelines",
        "published_at": "2026-07-15",
        "title": "Foundational Role of Metformin Extended-Release in Type 2 Diabetes",
        "content": "Metformin remains a highly cost-effective first-line therapy providing dependable HbA1c lowering, weight neutrality, and favorable cardiovascular outcomes. Extended-release formulation significantly mitigates gastrointestinal diarrhea.",
    },
    {
        "medicine": "Metformin",
        "source_type": "public_discussion",
        "source_name": "Diabetes Daily Discussion",
        "published_at": "2026-08-19",
        "title": "Switching to ER version stopped all stomach cramping and diarrhea",
        "content": "Immediate-release metformin caused terrible diarrhea and GI upset every morning. Switching to extended-release resolved the stomach side effects completely, keeps my blood sugar steady, and costs $4 generic.",
    },
    {
        "medicine": "Metformin",
        "source_type": "public_discussion",
        "source_name": "PCOS & Metabolic Thread",
        "published_at": "2026-10-12",
        "title": "Affordable and reliable, just remember B12 checks",
        "content": "Generic metformin is super affordable with zero prior authorization drama and steady energy improvement. My clinician checks vitamin B12 annually during routine labs.",
    },
    {
        "medicine": "Metformin",
        "source_type": "medical_article",
        "source_name": "Nephrology & Metabolism Brief",
        "published_at": "2026-11-18",
        "title": "Renal Dosing Thresholds and Lactic Acidosis Precautions for Biguanides",
        "content": "Guidelines support safe continuation down to eGFR 30 mL/min with dose reduction, avoiding initiation in severe renal impairment to prevent rare lactic acidosis.",
    },

    # --- Sertraline ---
    {
        "medicine": "Sertraline",
        "source_type": "medical_article",
        "source_name": "Journal of Clinical Psychiatry",
        "published_at": "2026-07-30",
        "title": "Efficacy and Tolerability Profile of Sertraline in Generalized Anxiety and MDD",
        "content": "Sertraline demonstrated strong symptom relief across anxiety and major depressive disorder trials with affordable generic access. Clinicians monitor for initial insomnia, GI nausea, and sexual dysfunction.",
    },
    {
        "medicine": "Sertraline",
        "source_type": "public_discussion",
        "source_name": "Mental Health & SSRI Forum",
        "published_at": "2026-09-07",
        "title": "Week 5 update: anxiety finally quieted down after rough first two weeks",
        "content": "The first ten days brought mild nausea, insomnia, and jitteriness, which made me hesitant. By week five my panic attacks and depressive symptoms improved markedly, sleep stabilized, and generic price is $8.",
    },
    {
        "medicine": "Sertraline",
        "source_type": "public_discussion",
        "source_name": "Patient Medication Reviews",
        "published_at": "2026-10-25",
        "title": "Emotional blunting and sexual side effects prompted dose discussion",
        "content": "Although Zoloft reduced constant worry, persistent emotional blunting, fatigue, and sexual dysfunction made daily quality of life frustrating until we adjusted the regimen.",
    },
    {
        "medicine": "Sertraline",
        "source_type": "medical_article",
        "source_name": "Primary Care Behavioral Health",
        "published_at": "2026-12-03",
        "title": "Adherence Counseling for Early SSRI Adverse Effects Improves 12-Week Retention",
        "content": "Setting realistic expectations around transient GI upset and sleep changes during weeks 1-2 significantly improves patient retention through onset of therapeutic mood benefit.",
    },

    # --- Pembrolizumab ---
    {
        "medicine": "Pembrolizumab",
        "source_type": "medical_article",
        "source_name": "Journal of Clinical Oncology",
        "published_at": "2026-08-08",
        "title": "Five-Year Overall Survival with First-Line Pembrolizumab in NSCLC",
        "content": "PD-1 checkpoint blockade with pembrolizumab achieved durable tumor response and substantial overall survival benefit. Immune-mediated thyroid dysfunction and colitis occurred in a manageable subset.",
    },
    {
        "medicine": "Pembrolizumab",
        "source_type": "public_discussion",
        "source_name": "Oncology Caregiver Network",
        "published_at": "2026-09-24",
        "title": "Scans showed remarkable tumor shrinkage, though colitis needed steroids",
        "content": "Keytruda delivered an incredible tumor response and gave our family real hope. Mid-cycle immune-mediated colitis and severe fatigue led to a brief hospitalization, and insurance copay paperwork was overwhelming.",
    },
    {
        "medicine": "Pembrolizumab",
        "source_type": "medical_article",
        "source_name": "Oncology Payer & Access Review",
        "published_at": "2026-11-09",
        "title": "Financial Toxicity and Prior Authorization Delays in Immuno-Oncology",
        "content": "Despite transformative survival outcomes, specialty tier coinsurance and reimbursement hurdles create significant financial barriers requiring hospital financial navigation teams.",
    },
    {
        "medicine": "Pembrolizumab",
        "source_type": "public_discussion",
        "source_name": "Cancer Survivor Forum",
        "published_at": "2026-12-05",
        "title": "Complete remission at 18 months with manageable thyroid monitoring",
        "content": "Maintained complete remission at 18 months with mostly mild fatigue and routine thyroid hormone replacement. Deeply grateful for the durable survival benefit.",
    },
]


def seed_initial_corpus() -> int:
    if count_documents() > 0:
        return 0

    inserted = 0
    for item in SEED_RECORDS:
        analysis = nlp_engine.analyze(f"{item['title']}. {item['content']}", medicine_hint=item["medicine"])
        canonical_med = nlp_engine.normalize_medicine_name(item["medicine"])
        therapeutic_area = nlp_engine.get_therapeutic_area(canonical_med)
        insert_document(
            medicine=canonical_med,
            therapeutic_area=therapeutic_area,
            title=item["title"],
            content=item["content"],
            source_type=item["source_type"],  # type: ignore[arg-type]
            source_name=item["source_name"],
            url=item.get("url"),
            published_at=item["published_at"],
            analysis=analysis,
        )
        inserted += 1
    return inserted


def collect_from_pubmed(medicine: str, max_results: int = 5) -> dict[str, object]:
    """Fetch real medical article abstracts from NCBI PubMed E-utilities and analyze them."""
    canonical_med = nlp_engine.normalize_medicine_name(medicine)
    therapeutic_area = nlp_engine.get_therapeutic_area(canonical_med)

    esearch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    efetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

    try:
        search_resp = requests.get(
            esearch_url,
            params={
                "db": "pubmed",
                "term": f"{canonical_med}[Title/Abstract] AND (efficacy OR side effects OR adverse OR cost)",
                "retmax": max_results,
                "sort": "relevance",
                "retmode": "json",
            },
            timeout=10,
        )
        search_resp.raise_for_status()
        id_list: list[str] = search_resp.json().get("esearchresult", {}).get("idlist", [])
        if not id_list:
            return {"status": "empty", "collected": 0, "documents": [], "message": f"No PubMed abstracts found for {canonical_med}."}

        fetch_resp = requests.get(
            efetch_url,
            params={"db": "pubmed", "id": ",".join(id_list), "retmode": "xml"},
            timeout=12,
        )
        fetch_resp.raise_for_status()
        root = ET.fromstring(fetch_resp.text)
    except Exception as exc:
        return {
            "status": "error",
            "collected": 0,
            "documents": [],
            "message": f"Unable to reach PubMed E-utilities ({exc}). You can still paste any article or discussion in the analyzer.",
        }

    existing_titles = {d.title.lower() for d in query_documents(medicine=canonical_med, limit=500)}
    created_docs: list[DocumentRecord] = []

    for article in root.findall(".//PubmedArticle"):
        pmid = article.findtext(".//PMID") or ""
        title_el = article.find(".//ArticleTitle")
        title = "".join(title_el.itertext()).strip() if title_el is not None else f"PubMed Study on {canonical_med}"
        abstract_parts = ["".join(el.itertext()).strip() for el in article.findall(".//Abstract/AbstractText")]
        content = " ".join(p for p in abstract_parts if p).strip()
        if not content:
            content = title

        journal = article.findtext(".//Journal/Title") or "PubMed Indexed Journal"
        pub_year = article.findtext(".//JournalIssue/PubDate/Year") or str(date.today().year)
        pub_month_raw = article.findtext(".//JournalIssue/PubDate/Month") or "01"
        month_map = {
            "Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04", "May": "05", "Jun": "06",
            "Jul": "07", "Aug": "08", "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12",
        }
        pub_month = month_map.get(pub_month_raw[:3], pub_month_raw if pub_month_raw.isdigit() else "01").zfill(2)
        published_at = f"{pub_year}-{pub_month}-15"
        if title.lower() in existing_titles:
            continue

        analysis = nlp_engine.analyze(f"{title}. {content}", medicine_hint=canonical_med)
        doc = insert_document(
            medicine=canonical_med,
            therapeutic_area=therapeutic_area,
            title=title[:280],
            content=content[:3000],
            source_type="medical_article",
            source_name=f"PubMed • {journal[:60]}",
            url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else None,
            published_at=published_at,
            analysis=analysis,
        )
        created_docs.append(doc)
        existing_titles.add(title.lower())

    return {
        "status": "ok",
        "collected": len(created_docs),
        "documents": [d.model_dump() for d in created_docs],
        "message": f"Collected and analyzed {len(created_docs)} new PubMed medical article(s) for {canonical_med}.",
    }


def collect_from_url(medicine: str, url: str, source_type: SourceType = "medical_article") -> dict[str, object]:
    """Fetch a public web article or forum page, extract text, and run NLP analysis."""
    canonical_med = nlp_engine.normalize_medicine_name(medicine)
    therapeutic_area = nlp_engine.get_therapeutic_area(canonical_med)

    try:
        resp = requests.get(
            url,
            headers={"User-Agent": "MedPulse-HCP-Intelligence/1.0"},
            timeout=10,
        )
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        title = (soup.title.string.strip() if soup.title and soup.title.string else f"Collected Article on {canonical_med}")[:260]
        paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
        body_text = " ".join(p for p in paragraphs if len(p) > 35)[:3000]
        if len(body_text) < 40:
            body_text = soup.get_text(" ", strip=True)[:2500]
    except Exception as exc:
        return {"status": "error", "collected": 0, "message": f"Failed to fetch URL: {exc}"}

    if len(body_text) < 25:
        return {"status": "error", "collected": 0, "message": "No readable article text found at that URL."}

    analysis = nlp_engine.analyze(f"{title}. {body_text}", medicine_hint=canonical_med)
    doc = insert_document(
        medicine=canonical_med,
        therapeutic_area=therapeutic_area,
        title=title,
        content=body_text,
        source_type=source_type,
        source_name="Web Article Collector",
        url=url,
        published_at=date.today().isoformat(),
        analysis=analysis,
    )
    return {
        "status": "ok",
        "collected": 1,
        "document": doc.model_dump(),
        "message": f"Analyzed and saved web content for {canonical_med}.",
    }
