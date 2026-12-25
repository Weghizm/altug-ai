"""
RP Stuttgart (Referat 98) & ATA-OTA-APrV (§§ 66, 68, 69)
ATA Kenntnisprüfung Müfredat ve Sınav Yönetmeliği Referans Verisi.
"""

RP_STUTTGART_CONFIG = {
    "authority": "Regierungspräsidium Stuttgart – Referat 98 (Landesanerkennungsstelle für Gesundheitsberufe)",
    "legal_basis": "§ 1 Abs. 2 Nr. 1, § 38 Abs. 1, § 43 Nr. 1 ATA-OTA-G | § 66 Nr. 1, §§ 68–69 ATA-OTA-APrV",
    "passing_grade_max": 4.0,
    "oral_exam": {
        "duration_minutes": "45–60",
        "format_de": "Strukturiertes Fachgespräch anhand eines Fallbeispiels (Vorbereitungszeit + Fallbesprechung)",
        "format_tr": "Vaka Örneği (Fallbeispiel) Hazırlığı + Komisyon Önünde Yapılandırılmış Sözlü Görüşme",
    },
    "practical_exam": {
        "required_situations": 2,
        "max_minutes_per_situation": 120,
        "rule_de": "Jede einzelne Prüfungssituation muss separat mit mindestens 'ausreichend' (4,0) bestanden werden.",
        "rule_tr": "Seçilen 2 durumun her biri ayrı ayrı en az 'ausreichend' (4,0) ile geçilmelidir.",
    },
}

ORAL_KOMPETENZBEREICHE = [
    {
        "id": "KB1",
        "code": "Kompetenzbereich 1",
        "hours": 200,
        "title_de": "Berufsbezogene Aufgaben im ambulanten und stationären Bereich eigenverantwortlich strukturieren, planen und ausführen",
        "title_tr": "Ayaktan ve yatarak tedavi alanında mesleki görevleri bağımsız planlama, yapılandırma ve yürütme",
        "focus_topics": [
            "DGAI-Gerätecheck & Narkosearbeitsplatz-Vorbereitung",
            "Präoperative Checkliste, Nüchternheitsregeln (6h/2h), Lagerung",
            "Ablaufplanung Einleitung – Aufrechterhaltung – Ausleitung",
            "Ambulantes Operieren & Entlassungskriterien (PADSS)",
        ],
    },
    {
        "id": "KB2",
        "code": "Kompetenzbereich 2",
        "hours": 100,
        "title_de": "Bei der medizinischen Diagnostik und Therapie mitwirken und ärztliche Anordnungen eigenständig durchführen",
        "title_tr": "Tıbbi tanı ve tedaviye katılım ve hekim istemlerini bağımsız uygulama",
        "focus_topics": [
            "Anästhesiepharmakologie (Propofol, Sufentanil, Remifentanil, Rocuronium, Sugammadex)",
            "Atemwegsmanagement (ITN, Larynxmaske, Videolaryngoskopie, RSI)",
            "Regionalanästhesie (Spinal, PDA, Plexus) & Komplikationen (LAST)",
            "Notfallmanagement (Maligne Hyperthermie, Anaphylaxie, Laryngospasmus, Blutung)",
        ],
    },
    {
        "id": "KB5",
        "code": "Kompetenzbereich 5",
        "hours": 50,
        "title_de": "Das eigene Handeln an rechtlichen Vorgaben und Qualitätskriterien ausrichten",
        "title_tr": "Kendi eylemlerini hukuki düzenlemelere ve kalite kriterlerine göre yönlendirme",
        "focus_topics": [
            "ATA-OTA-G Aufgabenbereich, Delegations- & Remonstrationspflicht",
            "BtMG (Betäubungsmittelgesetz) – Dokumentation & Verwahrung",
            "Aufklärung & Einwilligung (§ 630d/e BGB), Schweigepflicht (§ 203 StGB)",
            "WHO Team Time-Out, CIRS, MPBetreibV & Geräteeinweisung",
        ],
    },
    {
        "id": "KB6",
        "code": "Kompetenzbereich 6",
        "hours": 50,
        "title_de": "Mit Patientinnen und Patienten aller Altersstufen und deren Bezugspersonen unter Berücksichtigung soziologischer, psychologischer, kognitiver, kultureller und ethischer Aspekte kommunizieren",
        "title_tr": "Her yaştan hasta ve yakınlarıyla sosyolojik, psikolojik, bilişsel, kültürel ve etik açıdan iletişim kurma",
        "focus_topics": [
            "Angstabbau in der Einleitung & empathische Begleitung",
            "Pädiatrische vs. geriatrische Patienten (Delir-Prophylaxe)",
            "Sprachbarrieren, kulturelle/religiöse Aspekte (z. B. Zeugen Jehovas)",
            "Strukturierte Übergabe im Aufwachraum (SBAR-Schema)",
        ],
    },
    {
        "id": "KB8",
        "code": "Kompetenzbereich 8",
        "hours": 50,
        "title_de": "Hygienische Arbeitsweisen umfassend beherrschen und beachten",
        "title_tr": "Hijyenik çalışma yöntemlerine tam hakimiyet ve uyum (RKI & ZSVA/AEMP)",
        "focus_topics": [
            "5 Momente der Händehygiene (WHO) & Basishygiene im OP",
            "Aseptisches Arbeiten bei ZVK, Arterie, Spinalanästhesie & PDA",
            "Aufbereitung von Medizinprodukten (AEMP / ZSVA, KRINKO/BfArM)",
            "Umgang mit multiresistenten Erregern (MRSA, VRE, 4MRGN) im OP",
        ],
    },
]

# Kısa adlar soru etiketlerinde kullanılır.
KB_SHORT_DE = {
    "KB1": "Strukturieren, Planen & Ausführen",
    "KB2": "Diagnostik, Therapie & Pharmakologie",
    "KB3": "Interprofessionelles Handeln",
    "KB4": "Berufliche Entwicklung & Selbstverständnis",
    "KB5": "Rechtliche Vorgaben & Qualität",
    "KB6": "Kommunikation",
    "KB7": "Krisen- & Katastrophensituationen",
    "KB8": "Hygiene & Infektionsschutz",
}

# Varsayılan sınav planında yer almayan, ama bir Bescheid'da çıkabilecek alanlar.
# Saatleri kişiye göre değişir, bu yüzden varsayılan saat yoktur.
EXTRA_KOMPETENZBEREICHE = [
    {
        "id": "KB3",
        "code": "Kompetenzbereich 3",
        "hours": 0,
        "title_de": "Interdisziplinäres und interprofessionelles Handeln verantwortlich mitgestalten",
        "title_tr": "Disiplinler ve meslekler arası çalışmayı sorumlulukla birlikte yürütme",
        "focus_topics": [
            "Zusammenarbeit im OP-Team (ATA, OTA, Pflege, Ärzte)",
            "Schnittstellen & strukturierte Übergaben",
            "Konfliktlösung & Crew Resource Management (CRM)",
        ],
    },
    {
        "id": "KB4",
        "code": "Kompetenzbereich 4",
        "hours": 0,
        "title_de": "Verantwortung für die Entwicklung der eigenen Persönlichkeit übernehmen (lebenslanges Lernen), berufliches Selbstverständnis entwickeln und berufliche Anforderungen bewältigen",
        "title_tr": "Kişisel gelişim ve yaşam boyu öğrenme, mesleki kimlik ve mesleki yükle baş etme",
        "focus_topics": [
            "Fortbildung & evidenzbasiertes Arbeiten",
            "Reflexion des eigenen Handelns & Anleitung von Auszubildenden",
            "Stressbewältigung & Gesundheitsschutz",
        ],
    },
    {
        "id": "KB7",
        "code": "Kompetenzbereich 7",
        "hours": 0,
        "title_de": "In lebensbedrohlichen Krisen- und Katastrophensituationen zielgerichtet handeln",
        "title_tr": "Hayatı tehdit eden kriz ve afet durumlarında hedefe yönelik davranma",
        "focus_topics": [
            "Reanimation (ERC) & Notfallteam",
            "Brandschutz & Evakuierung im OP",
            "Massenanfall von Verletzten & Ausfall von Strom oder Gasen",
        ],
    },
]
ALL_KOMPETENZBEREICHE = sorted(ORAL_KOMPETENZBEREICHE + EXTRA_KOMPETENZBEREICHE, key=lambda kb: kb["id"])

PRACTICAL_DOMAINS = [
    {
        "id": "viszeral_gefaess",
        "title_de": "Viszeralchirurgie oder Gefäßchirurgie",
        "title_tr": "Viseral Cerrahi veya Damar Cerrahisi",
        "hours_reference": 280,
        "typical_ops": [
            "Laparoskopische Cholezystektomie",
            "Hemikolektomie / Sigmaresektion",
            "Notfall-Laparotomie bei Ileus (RSI)",
            "Carotis-TEA oder Aortenaneurysma / Gefäßbypass",
        ],
    },
    {
        "id": "unfall_ortho",
        "title_de": "Unfallchirurgie oder Orthopädie",
        "title_tr": "Travmatoloji veya Ortopedi",
        "hours_reference": 280,
        "typical_ops": [
            "Hüft-TEP / Knie-TEP (Spinal- oder Allgemeinanästhesie)",
            "Schenkelhalsfraktur beim geriatrischen Patienten",
            "Schulter-Arthroskopie (Interscalenäre Plexusblockade + ITN)",
            "Polytrauma-Erstversorgung im Schockraum / OP",
        ],
    },
    {
        "id": "gyn_uro",
        "title_de": "Gynäkologie oder Urologie",
        "title_tr": "Jinekoloji veya Üroloji",
        "hours_reference": 200,
        "typical_ops": [
            "Sectio caesarea (Spinalanästhesie vs. Notsectio-RSI)",
            "Laparoskopische Hysterektomie (Trendelenburg-Lagerung)",
            "TUR-Prostata / TUR-Blase (TUR-Syndrom-Überwachung)",
            "Nephrektomie / Ureterorenoskopie (URS)",
        ],
    },
    {
        "id": "ambulant",
        "title_de": "Ambulante Operation (Krankenhaus / Tagesklinik / Praxis)",
        "title_tr": "Ayaktan / Günübirlik Operasyon (Hastane / Gün Kliniği / Muayenehane)",
        "hours_reference": 160,
        "typical_ops": [
            "Ambulante Leistenhernien-OP (Larynxmaske / TIVA)",
            "Knie-Arthroskopie ambulant (Fast-Track-Anästhesie)",
            "Metallentfernung / Handchirurgie (Axilläre Plexusblockade)",
            "Ausschabung (Abrasio) / Hysteroskopie ambulant",
        ],
    },
]

PRACTICAL_PHASES = [
    {
        "id": "vorbereitung",
        "step": 1,
        "title_de": "Vorbereitung, Gerätecheck & Patientensicherheit",
        "title_tr": "Hazırlık, Cihaz Kontrolü & Hasta Güvenliği",
    },
    {
        "id": "einleitung",
        "step": 2,
        "title_de": "Narkoseeinleitung & Atemwegsmanagement",
        "title_tr": "Anestezi İndüksiyonu & Havayolu Yönetimi",
    },
    {
        "id": "aufrechterhaltung",
        "step": 3,
        "title_de": "Aufrechterhaltung & Komplikationsmanagement",
        "title_tr": "Anestezi İdamesi & Komplikasyon Yönetimi",
    },
    {
        "id": "ausleitung",
        "step": 4,
        "title_de": "Ausleitung, Aufwachraum & Übergabe / Dokumentation",
        "title_tr": "Uyandırma, Derlenme Odası & Teslim / Belgeleme",
    },
]


def get_curriculum_payload() -> dict:
    return {
        "config": RP_STUTTGART_CONFIG,
        "oral_kompetenzbereiche": ORAL_KOMPETENZBEREICHE,
        "all_kompetenzbereiche": ALL_KOMPETENZBEREICHE,
        "practical_domains": PRACTICAL_DOMAINS,
        "practical_phases": PRACTICAL_PHASES,
    }
