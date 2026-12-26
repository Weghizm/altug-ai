"""Vaka çeşitliliği: sunucu her üretim için somut bir vaka planı seçer.

Modelden yalnızca "çeşitli ol" diye istemek işe yaramıyor; model her seferinde
prompttaki örneklere yakın aynı vakaları yazıyor. Bu modül ameliyatı, hastayı ve
olayları koddan seçer, son kullanılanları veritabanında tutar ve tekrarları eler.
"""
import json
import random
import re
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

import db

_rng = random.SystemRandom()
HISTORY_LIMIT = 30
SIMILARITY_LIMIT = 0.45
GENERIC_TOPICS = {
    "", "klinik acil vaka", "kaynaklardan rastgele klinik vaka",
    "zufälliger klinischer fall aus den quellen",
}

# (anahtar, alan, aciliyet, ameliyat, en küçük yaş, en büyük yaş, cinsiyet)
_OPERATIONS = [
    ("chole", "viszeral_gefaess", "elective", "Laparoskopische Cholezystektomie", 25, 80, ""),
    ("sigma", "viszeral_gefaess", "elective", "Sigmaresektion bei rezidivierender Divertikulitis", 45, 80, ""),
    ("hemikolektomie", "viszeral_gefaess", "elective", "Rechtsseitige Hemikolektomie bei Kolonkarzinom", 50, 85, ""),
    ("struma", "viszeral_gefaess", "elective", "Thyreoidektomie mit Neuromonitoring", 25, 75, ""),
    ("fundoplikatio", "viszeral_gefaess", "elective", "Laparoskopische Fundoplikatio bei Hiatushernie", 30, 70, ""),
    ("carotis", "viszeral_gefaess", "elective", "Karotis-Thrombendarteriektomie", 60, 85, ""),
    ("bypass", "viszeral_gefaess", "elective", "Femoropoplitealer Bypass bei pAVK", 55, 85, ""),
    ("bauchaorta", "viszeral_gefaess", "elective", "Endovaskuläre Versorgung eines Bauchaortenaneurysmas (EVAR)", 62, 85, ""),
    ("ileus", "viszeral_gefaess", "emergency", "Notfall-Laparotomie bei mechanischem Ileus", 40, 88, ""),
    ("appendix", "viszeral_gefaess", "emergency", "Appendektomie bei perforierter Appendizitis", 18, 60, ""),
    ("ulkus", "viszeral_gefaess", "emergency", "Übernähung eines perforierten Magenulkus", 35, 80, ""),
    ("milz", "viszeral_gefaess", "emergency", "Splenektomie bei Milzruptur nach Sturz", 18, 65, ""),
    ("raaa", "viszeral_gefaess", "emergency", "Offene Versorgung eines rupturierten Bauchaortenaneurysmas", 62, 85, ""),
    ("embolektomie", "viszeral_gefaess", "emergency", "Embolektomie bei akutem Beinarterienverschluss", 55, 88, ""),
    ("huefttep", "unfall_ortho", "elective", "Hüft-TEP bei Coxarthrose", 50, 85, ""),
    ("knietep", "unfall_ortho", "elective", "Knie-TEP bei Gonarthrose", 50, 85, ""),
    ("schulter", "unfall_ortho", "elective", "Schulterarthroskopie mit Rotatorenmanschettennaht", 35, 70, ""),
    ("spondylodese", "unfall_ortho", "elective", "Lumbale Spondylodese in Bauchlage", 40, 75, ""),
    ("bandscheibe", "unfall_ortho", "elective", "Mikrochirurgische Bandscheibenoperation", 25, 65, ""),
    ("schenkelhals", "unfall_ortho", "emergency", "Versorgung einer Schenkelhalsfraktur", 72, 94, ""),
    ("polytrauma", "unfall_ortho", "emergency", "Notfallversorgung bei Polytrauma mit instabilem Becken", 18, 60, ""),
    ("unterschenkel", "unfall_ortho", "emergency", "Versorgung einer offenen Unterschenkelfraktur", 18, 65, ""),
    ("kompartment", "unfall_ortho", "emergency", "Faszienspaltung bei Kompartmentsyndrom", 18, 55, ""),
    ("sectio", "gyn_uro", "elective", "Geplante Sectio caesarea", 22, 42, "weiblich, schwanger"),
    ("hysterektomie", "gyn_uro", "elective", "Laparoskopische Hysterektomie", 38, 68, "weiblich"),
    ("turp", "gyn_uro", "elective", "TUR-Prostata", 60, 86, "männlich"),
    ("turb", "gyn_uro", "elective", "TUR-Blase bei Blasentumor", 50, 86, ""),
    ("nephrektomie", "gyn_uro", "elective", "Tumornephrektomie", 45, 78, ""),
    ("prostatektomie", "gyn_uro", "elective", "Roboterassistierte Prostatektomie", 50, 75, "männlich"),
    ("mamma", "gyn_uro", "elective", "Brusterhaltende Tumorresektion mit Sentinel-Lymphknoten", 35, 78, "weiblich"),
    ("notsectio", "gyn_uro", "emergency", "Notsectio bei pathologischem CTG", 20, 42, "weiblich, schwanger"),
    ("eug", "gyn_uro", "emergency", "Laparoskopie bei rupturierter Extrauteringravidität", 20, 42, "weiblich, 7. SSW"),
    ("hodentorsion", "gyn_uro", "emergency", "Hodenfreilegung bei Hodentorsion", 18, 28, "männlich"),
    ("urosepsis", "gyn_uro", "emergency", "Harnleiterschienung bei Urosepsis durch Ureterstein", 35, 80, ""),
    ("leiste", "ambulant", "elective", "Ambulante Leistenhernien-OP", 20, 70, "männlich"),
    ("kniearthro", "ambulant", "elective", "Ambulante Kniearthroskopie", 18, 60, ""),
    ("hand", "ambulant", "elective", "Karpaltunnelspaltung", 35, 80, ""),
    ("hysteroskopie", "ambulant", "elective", "Ambulante Hysteroskopie mit Abrasio", 30, 70, "weiblich"),
    ("metall", "ambulant", "elective", "Metallentfernung am Sprunggelenk", 20, 65, ""),
    ("weisheit", "ambulant", "elective", "Operative Entfernung mehrerer Weisheitszähne", 18, 35, ""),
    ("abszess", "ambulant", "emergency", "Spaltung eines perianalen Abszesses", 20, 65, ""),
    ("handverletzung", "ambulant", "emergency", "Sehnennaht bei frischer Schnittverletzung der Hand", 18, 65, ""),
    ("nachblutung", "ambulant", "emergency", "Revision bei Nachblutung nach ambulanter Leistenhernien-OP", 30, 70, "männlich"),
    ("tonsillektomie", "hno", "elective", "Tonsillektomie bei chronischer Tonsillitis", 18, 40, ""),
    ("fess", "hno", "elective", "Nasennebenhöhlenoperation (FESS)", 25, 65, ""),
    ("tonsillenblutung", "hno", "emergency", "Blutstillung bei Nachblutung nach Tonsillektomie", 18, 45, ""),
]

_COMORBIDITIES = {
    "young": ["Asthma bronchiale", "Faktor-V-Leiden", "Typ-1-Diabetes mit Insulinpumpe", "Epilepsie unter Lamotrigin",
              "familiäre Belastung für maligne Hyperthermie", "starke PONV-Anamnese und Reisekrankheit",
              "Latexallergie", "Hashimoto-Thyreoiditis", "keine relevanten Vorerkrankungen, aber ausgeprägte Narkoseangst",
              "Adipositas Grad II"],
    "middle": ["arterielle Hypertonie", "obstruktives Schlafapnoe-Syndrom mit CPAP", "Typ-2-Diabetes unter SGLT2-Hemmer",
               "Adipositas Grad III", "Penicillinallergie", "Multiple Sklerose",
               "rheumatoide Arthritis mit eingeschränkter HWS-Beweglichkeit", "chronische Schmerztherapie mit Opioiden",
               "Alkoholabhängigkeit", "bekannt schwieriger Atemweg"],
    "old": ["Vorhofflimmern unter DOAK", "KHK mit Stent und dualer Plättchenhemmung", "COPD GOLD III",
            "chronische Niereninsuffizienz", "Herzschrittmacher", "beginnende Demenz mit Delirrisiko",
            "Aortenklappenstenose", "Parkinson-Syndrom", "Herzinsuffizienz NYHA II–III", "MRSA-Besiedelung"],
    "pregnant": ["Präeklampsie", "Gestationsdiabetes", "Adipositas", "Latexallergie", "Asthma bronchiale",
                 "Thrombozytopenie", "ausgeprägte Angst vor der Regionalanästhesie", "Zustand nach Sectio"],
}

_COMPLICATIONS = [
    "Bronchospasmus", "Anaphylaxie nach Antibiotikagabe", "unerwartet schwierige Intubation", "akute Hypotonie nach Einleitung",
    "starke Blutung", "Laryngospasmus bei der Ausleitung", "neu aufgetretene Tachyarrhythmie", "Bradykardie",
    "Restrelaxierung", "maligne Hyperthermie", "akzidentelle Hypothermie", "Aspiration", "Awareness-Verdacht",
    "Ausfall des Narkosegeräts", "Diskonnektion des Beatmungssystems", "Hypoglykämie", "paravasal liegender Venenzugang",
    "postoperatives Delir im Aufwachraum", "Shivering und starke Schmerzen im Aufwachraum",
]
_SAFETY = [
    "Seitenangabe im OP-Plan widerspricht dem Aufklärungsbogen", "Einwilligung ist nicht unterschrieben",
    "Betäubungsmittelbestand stimmt nicht mit dem BtM-Buch überein", "Patientenarmband fehlt",
    "dokumentierte Allergie fehlt auf der Checkliste", "Patient spricht kaum Deutsch und ein Angehöriger soll übersetzen",
    "unbeschriftete Spritze liegt auf dem Narkosewagen", "Patient widerruft kurz vor der Einleitung seine Zustimmung",
    "Patientenverfügung wird erst im OP bekannt", "ein Gerät soll ohne vorherige Einweisung benutzt werden",
    "ein Mitarbeiter fragt auf dem Flur nach Patientendaten", "eine ärztliche Anordnung erscheint der ATA fehlerhaft",
    "Blutkonserve und Begleitschein stimmen nicht überein",
]
_TEAM = [
    "OTA und ATA benötigen gleichzeitig Hilfe bei der Vorbereitung", "Chirurgin drängt auf Verkürzung des Team-Time-Outs",
    "Berufsanfänger wirkt überfordert und traut sich nicht nachzufragen", "unvollständige Übergabe beim Schichtwechsel",
    "zwei Säle fordern gleichzeitig dieselbe ATA an", "Anästhesist reagiert gereizt auf einen Sicherheitshinweis",
    "Aufwachraum ist voll und lehnt die Übernahme ab", "Angehörige verlangen lautstark Auskunft",
    "Auszubildende wird vor dem Patienten kritisiert", "Lagerung wird zwischen Pflege, OP-Team und Anästhesie strittig diskutiert",
    "Patientin weint und möchte nicht allein bleiben", "Meinungsverschiedenheit über die Reihenfolge des OP-Programms",
]
_HYGIENE = [
    "fehlende Händedesinfektion vor Patientenkontakt", "Nadelstichverletzung beim Entsorgen einer Kanüle",
    "steriles Set mit beschädigter Verpackung", "MRSA-Status wird erst im Saal bekannt",
    "Videolaryngoskop wurde nicht vollständig aufbereitet", "unsterile Berührung bei der ZVK-Anlage",
    "Propofol wurde vor Stunden aufgezogen und nicht beschriftet", "Kollegin trägt Ring und künstliche Fingernägel",
    "Flächendesinfektion zwischen zwei Eingriffen wurde ausgelassen", "Mehrfachentnahme aus einer Einzeldosis-Ampulle",
    "abgelaufenes Sterilgutdatum", "Bruch der sterilen Abdeckung bei der Spinalanästhesie",
]
_SETTINGS = [
    "Einleitungsraum eines Zentral-OPs", "Einleitung direkt im OP-Saal, weil der Einleitungsraum belegt ist",
    "kleines Krankenhaus im Bereitschaftsdienst", "Universitätsklinik mit Hybrid-OP", "letzter Programmpunkt am späten Nachmittag",
    "Wochenenddienst mit reduzierter Besetzung", "erster Programmpunkt am Montagmorgen", "Saal mit neuem, ungewohntem Narkosegerät",
]
_AMBULANT_SETTINGS = ["Tagesklinik", "ambulantes OP-Zentrum", "Praxis-OP mit kleinem Aufwachbereich",
                      "ambulanter Eingriff im Krankenhaus"]


def is_generic_topic(topic: Optional[str]) -> bool:
    return (topic or "").strip().lower() in GENERIC_TOPICS


def init_table():
    conn = db.get_db_connection()
    try:
        conn.execute("""CREATE TABLE IF NOT EXISTS generated_cases (
            id TEXT PRIMARY KEY, user_id TEXT NOT NULL, kind TEXT NOT NULL,
            title TEXT NOT NULL, blueprint_json TEXT NOT NULL, story TEXT NOT NULL, created_at TEXT NOT NULL
        )""")
        conn.commit()
    finally:
        conn.close()


def recent_cases(user_id: str) -> List[Dict[str, Any]]:
    """Kullanıcının bütün modlardaki son vakaları, yeniden eskiye."""
    init_table()
    conn = db.get_db_connection()
    try:
        rows = conn.execute("SELECT kind, title, blueprint_json, story FROM generated_cases WHERE user_id = ? "
                            "ORDER BY created_at DESC, rowid DESC LIMIT ?", (user_id, HISTORY_LIMIT)).fetchall()
    finally:
        conn.close()
    return [{"kind": r["kind"], "title": r["title"], "blueprint": json.loads(r["blueprint_json"]),
             "story": r["story"]} for r in rows]


def remember_case(user_id: str, kind: str, title: str, blueprint: Dict[str, Any], story: str):
    init_table()
    conn = db.get_db_connection()
    try:
        conn.execute("INSERT INTO generated_cases VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (str(uuid.uuid4()), user_id, kind, str(title or "")[:200],
                      json.dumps(blueprint, ensure_ascii=False), str(story or "")[:6000], datetime.now().isoformat()))
        conn.execute("DELETE FROM generated_cases WHERE user_id = ? AND id NOT IN (SELECT id FROM generated_cases "
                     "WHERE user_id = ? ORDER BY created_at DESC, rowid DESC LIMIT ?)", (user_id, user_id, HISTORY_LIMIT))
        conn.commit()
    finally:
        conn.close()


def _least_recent(options: List[str], used: List[str]) -> str:
    """Hiç kullanılmayanlardan rastgele seç; hepsi kullanıldıysa en eski üçte birden seç."""
    fresh = [o for o in options if o not in used]
    if fresh:
        return _rng.choice(fresh)
    by_age = sorted(options, key=used.index, reverse=True)
    return _rng.choice(by_age[:max(1, len(by_age) // 3)])


def make_blueprint(history: List[Dict[str, Any]], topic: str = "", urgency: str = "auto",
                   domain_id: Optional[str] = None) -> Dict[str, Any]:
    def used(field):
        return [h["blueprint"].get(field) for h in history if h["blueprint"].get(field)]

    plan: Dict[str, Any] = {}
    if is_generic_topic(topic):
        pool = [o for o in _OPERATIONS
                if (not domain_id or o[1] == domain_id) and (urgency not in ("elective", "emergency") or o[2] == urgency)]
        by_key = {o[0]: o for o in pool}
        key, _, op_urgency, operation, low, high, sex = by_key[_least_recent(list(by_key), used("operation_key"))]
        age = _rng.randint(low, high)
        if "schwanger" in sex.lower():
            group = "pregnant"
        else:
            group = "young" if age < 40 else "middle" if age < 65 else "old"
        plan.update(operation_key=key, operation=operation, urgency=op_urgency, age=age,
                    sex=sex or _rng.choice(["weiblich", "männlich"]))
        plan["comorbidity"] = _least_recent(_COMORBIDITIES[group], used("comorbidity"))
    else:
        # Konuyu kullanıcı seçti: ameliyat sabit, geri kalan her şey değişir.
        plan["operation"] = topic.strip()
        if urgency in ("elective", "emergency"):
            plan["urgency"] = urgency
        groups = {"18–39 Jahre": "young", "40–64 Jahre": "middle", "65–88 Jahre": "old"}
        plan["age_group"] = _least_recent(list(groups), used("age_group"))
        plan["comorbidity"] = _least_recent(_COMORBIDITIES[groups[plan["age_group"]]], used("comorbidity"))
    settings = _AMBULANT_SETTINGS if domain_id == "ambulant" else _SETTINGS
    if plan.get("urgency") == "elective":  # planlı ameliyat nöbette yapılmaz
        settings = [x for x in settings if "dienst" not in x]
    plan["setting"] = _least_recent(settings, used("setting"))
    plan["complication"] = _least_recent(_COMPLICATIONS, used("complication"))
    plan["safety_event"] = _least_recent(_SAFETY, used("safety_event"))
    plan["team_event"] = _least_recent(_TEAM, used("team_event"))
    plan["hygiene_event"] = _least_recent(_HYGIENE, used("hygiene_event"))
    return plan


def blueprint_instruction(plan: Dict[str, Any], history: List[Dict[str, Any]]) -> str:
    patient = f"{plan['age']} Jahre, {plan['sex']}" if "age" in plan else plan["age_group"]
    lines = [
        "\n### VERBINDLICHER FALLPLAN FÜR DIESE PRÜFUNG (hat Vorrang vor allen Beispielen oben):",
        f"- Eingriff / Thema: {plan['operation']}",
        f"- Patient: {patient}",
        f"- Leitende Vorerkrankung / Besonderheit: {plan['comorbidity']}",
        f"- Setting: {plan['setting']}",
        f"- Zentrale Komplikation: {plan['complication']}",
        f"- Sicherheits-/Rechtsaspekt: {plan['safety_event']}",
        f"- Kommunikations-/Teamsituation: {plan['team_event']}",
        f"- Hygieneaspekt: {plan['hygiene_event']}",
    ]
    if plan.get("urgency"):
        lines.append("- Dringlichkeit: " + ("Notfall" if plan["urgency"] == "emergency" else "elektiv"))
    lines += [
        "Ändere den Eingriff nicht. Ist ein anderer Punkt klinisch unplausibel, ersetze nur diesen Punkt durch "
        "eine passende, seltenere Alternative. Klinische Richtigkeit geht immer vor Vielfalt.",
        "Richte Fragen und Musterlösungen konkret an DIESEM Fall aus, keine austauschbaren Standardfragen.",
        "Beispiele im Ausgabeformat zeigen nur die Form. Übernimm daraus keine Inhalte.",
        "Falls Lehrbuchauszüge angegeben sind, nutze ihr Fachwissen; der Eingriff bleibt wie im Fallplan. "
        "Übernimm keine längeren wörtlichen Buchpassagen.",
    ]
    titles = [h["title"] for h in history if h["title"]][:12]
    if titles:
        lines.append("Bereits gestellte Fälle, die NICHT wiederholt oder nur leicht abgewandelt werden dürfen:")
        lines += [f"  * {title}" for title in titles]
    return "\n".join(lines) + "\n"


def _words(text: str) -> set:
    return set(re.findall(r"\w{5,}", str(text).lower()))


def too_similar(story: str, history: List[Dict[str, Any]]) -> bool:
    words = _words(story)
    if len(words) < 15:
        return False
    for item in history:
        other = _words(item["story"])
        if len(other) >= 15 and len(words & other) / len(words | other) > SIMILARITY_LIMIT:
            return True
    return False


async def generate_varied(user_id: str, kind: str, call, extract, topic: str = "", urgency: str = "auto",
                          domain_id: Optional[str] = None):
    """Plan seç, üret, tekrarsa bir kez yeni planla yeniden üret.

    call(plan, instruction) modeli çağırır; extract(result) -> (başlık, öykü).
    Dönüş: (sonuç, hâlâ_benzer_mi)
    """
    history = recent_cases(user_id)
    similar = False
    for attempt in range(2):
        plan = make_blueprint(history, topic, urgency, domain_id)
        try:
            candidate = await call(plan, blueprint_instruction(plan, history))
        except Exception:
            if attempt == 0:
                raise
            break  # İkinci deneme kotaya takıldıysa ilk vakayı kaybetme.
        result = candidate
        title, story = extract(result)
        similar = too_similar(story, history)
        remember_case(user_id, kind, title, plan, story)
        if not similar:
            break
        history = recent_cases(user_id)
    return result, similar
