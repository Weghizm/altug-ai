// ATA Kenntnisprüfung ve denklik süreci: genel bilgiler, kişisel Bescheid verisi içermez (kontrol: 02.01.2027).
// Metinler [tr, de] çiftleridir.

const LAW = 'https://www.gesetze-im-internet.de';
const LFP = 'https://www.lfp.bayern.de';

export const ATA_CHECKED_ON = '02.01.2027';

export const ATA_SOURCES = {
  law: { label: 'ATA-OTA-G (§§ 38–51)', url: `${LAW}/ata-ota-g/BJNR276810019.html` },
  rules: { label: 'ATA-OTA-APrV (§§ 51–86)', url: `${LAW}/ata-ota-aprv/BJNR229510020.html` },
  kp: { label: 'LfP: Prozess Kenntnisprüfung', stand: '09.02.2026', url: `${LFP}/anerkennungsverfahren/infomaterial/Prozessbeschreibung_Kenntnispruefung_GFB.pdf` },
  faq: { label: 'LfP: FAQ', stand: '17.07.2026', url: `${LFP}/wp-content/uploads/2025/06/FAQ_GFB.pdf` },
  waiver: { label: 'LfP: Merkblatt Verzicht', stand: '16.06.2025', url: `${LFP}/anerkennungsverfahren/gesundheitsfachberufe/merkblaetter/merkblatt_verzicht_auf_gleichwertigkeit.pdf` },
  costs: { label: 'LfP: Merkblatt Kosten', stand: '16.06.2025', url: `${LFP}/anerkennungsverfahren/gesundheitsfachberufe/merkblaetter/merkblatt_kosten.pdf` },
  brandenburg: { label: 'LAVG: FAQ', stand: '05/2025', url: 'https://lavg.brandenburg.de/sixcms/media.php/9/G1-F-12_Drittstaat_FAQ_Anerkennung_ausl%C3%A4ndischer_Gesundheitsfachberufe.pdf' },
  lower: { label: 'Niedersachsen: Hinweisblatt', url: 'https://soziales.niedersachsen.de/download/227442/Hinweisblatt_zum_Anerkennungsverfahren.pdf' },
};

export const EXAM_CARDS = [
  {
    id: 'oral', title: ['Sözlü bölüm', 'Mündlicher Teil'],
    facts: [
      [['Süre', 'Dauer'], ['45–60 dakika', '45–60 Minuten']],
      [['Sınav yapanlar', 'Prüfende'], ['2 kişi, biri okuldan', '2 Personen, eine aus der Schule']],
      [['Kalırsan', 'Bei Nichtbestehen'], ['1 kez tekrar', '1 Wiederholung']],
    ],
    points: [
      ['5 yetkinlik alanından sorulur: 1 (işi planlama ve yapma), 2 (tanı ve tedaviye katılım), 5 (hukuk ve kalite), 6 (hastayla iletişim), 8 (hijyen).', 'Geprüft werden 5 Kompetenzschwerpunkte: 1 (Aufgaben planen und ausführen), 2 (Mitwirkung an Diagnostik und Therapie), 5 (Recht und Qualität), 6 (Kommunikation), 8 (Hygiene).'],
      ['Sonuç geçti veya kaldı şeklindedir.', 'Das Ergebnis lautet bestanden oder nicht bestanden.'],
      ['İki sınav görevlisi anlaşamazsa kararı komisyon başkanı verir. Başkan da soru sorabilir.', 'Sind sich die Prüfenden uneinig, entscheidet der Vorsitz. Auch der Vorsitz darf Fragen stellen.'],
    ],
  },
  {
    id: 'practical', title: ['Pratik bölüm', 'Praktischer Teil'],
    facts: [
      [['Durum sayısı', 'Situationen'], ['2–4 anestezi durumu', '2–4 anästhesiologische Situationen']],
      [['Süre', 'Dauer'], ['Her biri en çok 120 dakika', 'Je höchstens 120 Minuten']],
      [['Kalırsan', 'Bei Nichtbestehen'], ['Kaldığın durumu 1 kez tekrar', 'Betroffene Situation 1-mal wiederholbar']],
    ],
    points: [
      ['Gerçek bir hastanın tedavisi üzerinden yapılır. Hastanın ve sorumlu doktorun onayı gerekir.', 'Geprüft wird an einem konkreten Behandlungsfall. Patient und verantwortlicher Arzt müssen zustimmen.'],
      ['Kaç durum olacağını ve hangi alanlardan geleceğini makam belirler.', 'Anzahl und Schwerpunkte der Situationen legt die Behörde fest.'],
      ['Okuldan bir öğretmen ve klinikten bir görevli değerlendirir, yaptığını neden yaptığını sorabilirler.', 'Es prüfen eine Person aus der Schule und eine aus der Praxis. Sie dürfen Rückfragen zu Ihrem Vorgehen stellen.'],
      ['Her durum ayrı notlanır. En az “ausreichend (4)” gerekir ve hepsini geçmen şarttır.', 'Jede Situation wird einzeln bewertet. Nötig ist mindestens „ausreichend (4)“, und zwar in jeder Situation.'],
    ],
  },
];

export const PROCESS_STEPS = [
  [['Eyaletini seç ve başvur', 'Land wählen und Antrag stellen'],
    ['Çalışmak istediğin eyaletin makamına başvurursun. O eyalette çalışma niyetini de göstermen gerekir, örneğin işveren yazısıyla.', 'Zuständig ist die Behörde des Landes, in dem Sie arbeiten möchten. Diese Absicht müssen Sie belegen, zum Beispiel mit einem Schreiben des Arbeitgebers.']],
  [['Belgeler kontrol edilir', 'Unterlagen werden geprüft'],
    ['Makam 1 ay içinde başvurunu aldığını bildirir ve eksik belgeleri yazar.', 'Die Behörde bestätigt den Eingang innerhalb eines Monats und nennt fehlende Unterlagen.']],
  [['Eğitimin Almanya’dakiyle karşılaştırılır', 'Die Ausbildung wird verglichen'],
    ['Ders, staj ve iş deneyimine bakılır. Yasal süre, belgeler tamamlandıktan sonra en çok 3 aydır. Uygulamada daha uzun sürebilir.', 'Geprüft werden Unterricht, Praxis und Berufserfahrung. Gesetzliche Frist: höchstens 3 Monate ab vollständigen Unterlagen. In der Praxis kann es länger dauern.']],
  [['Karar gelir (Feststellungsbescheid)', 'Der Feststellungsbescheid kommt'],
    ['Eğitimin denkse sınava gerek kalmaz. Önemli fark varsa Bescheid farkları, gerekçeyi ve ne yapman gerektiğini yazar. Karara itiraz edebilirsin, süresi Bescheid’da yazar.', 'Bei Gleichwertigkeit entfällt die Prüfung. Sonst nennt der Bescheid Unterschiede, Gründe und die nötige Maßnahme. Gegen den Bescheid können Sie vorgehen, die Frist steht darin.']],
  [['Sınav mı kurs mu, sen seçersin', 'Sie wählen: Prüfung oder Lehrgang'],
    ['AB dışı diplomada seçim hakkı senindir: Kenntnisprüfung veya Anpassungslehrgang.', 'Bei Abschlüssen aus Drittstaaten haben Sie die Wahl: Kenntnisprüfung oder Anpassungslehrgang.']],
  [['Sınava girersin', 'Sie legen die Prüfung ab'],
    ['Yasa, sınava karardan sonra 6 ay içinde girebilmeni öngörür. Sözlü ve pratik bölümün ikisini de geçmelisin.', 'Die Prüfung soll innerhalb von 6 Monaten nach der Entscheidung möglich sein. Beide Teile müssen bestanden werden.']],
  [['Son belgeler ve Urkunde', 'Letzte Nachweise und Urkunde'],
    ['Dil belgesi, sağlık raporu ve sabıka kaydından sonra meslek iznini (Urkunde) alırsın. Bu izin bütün Almanya’da geçerlidir.', 'Nach Sprachnachweis, ärztlicher Bescheinigung und Führungszeugnis erhalten Sie die Urkunde. Sie gilt in ganz Deutschland.']],
];

export const COMPARE = {
  columns: ['Kenntnisprüfung', 'Anpassungslehrgang'],
  rows: [
    [['Ne yapılır?', 'Was ist das?'], ['Sözlü ve pratik sınav', 'Mündliche und praktische Prüfung'], ['Ders, klinikte çalışma veya ikisi birden', 'Unterricht, praktische Ausbildung oder beides']],
    [['Ne kadar sürer?', 'Dauer'], ['Sözlü 45–60 dakika, pratikte 2–4 durum', 'Mündlich 45–60 Minuten, praktisch 2–4 Situationen'], ['Makam belirler, en çok 3 yıl', 'Legt die Behörde fest, höchstens 3 Jahre']],
    [['Sonunda ne var?', 'Abschluss'], ['İki bölümü de geçmek', 'Beide Teile bestehen'], ['Kursun içeriğinden bir bitiş görüşmesi (Abschlussgespräch)', 'Abschlussgespräch über die Inhalte des Lehrgangs']],
    [['Kalırsan?', 'Nicht bestanden?'], ['Kaldığın bölüm 1 kez tekrar edilir', 'Der nicht bestandene Teil ist 1-mal wiederholbar'], ['Kurs 1 kez uzatılır. Yine olmazsa kurs 1 kez tekrar edilebilir', 'Einmalige Verlängerung. Danach kann der Lehrgang einmal wiederholt werden']],
    [['Ücret örneği (Brandenburg)', 'Kostenbeispiel (Brandenburg)'], ['Yaklaşık 700–900 €', 'Ca. 700–900 €'], ['Yaklaşık 8.000 €’ya kadar', 'Bis ca. 8.000 €']],
  ],
};

export const ATA_SECTIONS = [
  {
    title: ['Hangi belgeler istenir?', 'Welche Unterlagen werden verlangt?'], sources: ['rules', 'lower'],
    items: [
      ['Kimlik veya pasaport ve Almanca özgeçmiş', 'Ausweis oder Pass und Lebenslauf auf Deutsch'],
      ['Diploma, ders ve staj saatlerini gösteren belgeler', 'Diplom und Nachweise über Fächer und Stunden in Theorie und Praxis'],
      ['Varsa iş deneyimi ve kurs belgeleri', 'Falls vorhanden: Nachweise über Berufserfahrung und Fortbildungen'],
      ['Diploma ve deneyim belgelerinin yeminli çevirisi', 'Übersetzungen der Zeugnisse durch vereidigte Übersetzer'],
      ['Daha önce denklik başvurusu yapıp yapmadığına dair beyan', 'Erklärung, ob bereits ein Antrag auf Gleichwertigkeit gestellt wurde'],
      ['Sağlık raporu ve sabıka kaydını erkenden çıkarma. Genelde en sonda istenir ve en çok 3 aylık olmalıdır.', 'Ärztliche Bescheinigung und Führungszeugnis nicht zu früh besorgen: meist erst am Ende nötig und höchstens 3 Monate alt.'],
    ],
  },
  {
    title: ['Sınava kayıt nasıl olur? (Bayern örneği)', 'Anmeldung zur Prüfung (Beispiel Bayern)'], sources: ['kp', 'faq'],
    items: [
      ['Sen veya işverenin bir meslek okuluyla (Berufsfachschule) iletişime geçersiniz. Okula Feststellungsbescheid’ı verirsin.', 'Sie oder Ihr Arbeitgeber kontaktieren eine Berufsfachschule und legen den Feststellungsbescheid vor.'],
      ['Okul ve klinik tarihi belirler. Okul kaydı sınavdan en az 4 hafta önce makama gönderir.', 'Schule und Klinik stimmen den Termin ab. Die Schule meldet die Prüfung spätestens 4 Wochen vorher an.'],
      ['Hazırlık kursu zorunlu değildir, ama tavsiye edilebilir.', 'Ein Vorbereitungskurs ist freiwillig, kann aber sinnvoll sein.'],
      ['Hastaysan sınav başlamadan önce okula haber ver ve doktor raporu al. Önemli bir nedenin olmadan gelmezsen sınavdan kalmış sayılırsın.', 'Bei Krankheit vor Prüfungsbeginn die Schule informieren und ein Attest besorgen. Fehlen ohne wichtigen Grund gilt als nicht bestanden.'],
      ['Tekrar sınavı ancak bütün bölümlere bir kez girdikten sonra yapılır.', 'Wiederholt wird erst, wenn alle Prüfungsteile einmal abgelegt wurden.'],
      ['Tekrarda da kalırsan başvurun reddedilir.', 'Wird auch die Wiederholung nicht bestanden, wird der Antrag abgelehnt.'],
    ],
  },
  {
    title: ['Karşılaştırmadan vazgeçmek (Verzicht)', 'Verzicht auf die Gleichwertigkeitsprüfung'], sources: ['waiver', 'lower'],
    items: [
      ['Bazı eyaletlerde ayrıntılı karşılaştırmadan vazgeçip doğrudan sınav veya kurs isteyebilirsin. Bayern, Hamburg, Niedersachsen ve Sachsen-Anhalt bunu yazıyor.', 'In einigen Ländern können Sie auf den ausführlichen Vergleich verzichten und direkt die Maßnahme wählen. Das nennen Bayern, Hamburg, Niedersachsen und Sachsen-Anhalt.'],
      ['İyi yanı: Daha az belge ve çeviri gerekir, karar daha çabuk çıkabilir.', 'Vorteil: weniger Unterlagen und Übersetzungen, oft ein schnellerer Bescheid.'],
      ['Kötü yanı: Deneyimin dikkate alınmaz, sınav veya kurs daha kapsamlı olabilir.', 'Nachteil: Berufserfahrung zählt nicht, Prüfung oder Lehrgang können umfangreicher werden.'],
      ['Bayern’de bu karar genelde geri alınamaz. Önce danışmanlık al.', 'In Bayern ist der Verzicht grundsätzlich endgültig. Lassen Sie sich vorher beraten.'],
    ],
  },
  {
    title: ['Para desteği ve çalışma', 'Förderung und Arbeiten'], sources: ['costs', 'faq'],
    items: [
      ['Anerkennungszuschuss: başvuru ve çeviri masrafları için en çok 600 €.', 'Anerkennungszuschuss: bis zu 600 € für Verfahren und Übersetzungen.'],
      ['Qualifizierungszuschuss: kurs veya sınav masrafları için ayrı destek.', 'Qualifizierungszuschuss: eigene Förderung für Anpassungsmaßnahmen.'],
      ['Desteği denklik başvurusundan ÖNCE iste, sonradan kabul edilmeyebilir.', 'Förderung VOR dem Antrag auf Anerkennung beantragen.'],
      ['İş arıyorsan önce Arbeitsagentur veya Jobcenter’e sor.', 'Wer arbeitsuchend gemeldet ist, fragt zuerst bei Arbeitsagentur oder Jobcenter.'],
      ['Tanınma tamamlanmadan ATA olarak değil, yalnızca yardımcı (Hilfskraft) olarak çalışabilirsin.', 'Ohne Anerkennung dürfen Sie nur als Hilfskraft arbeiten, nicht als ATA.'],
      ['Ücretsiz danışmanlık: IQ Netzwerk ve ZSBA.', 'Kostenlose Beratung: IQ Netzwerk und ZSBA.'],
    ],
  },
];

// fee: bulunamadıysa null. excerpt: sayfa doğrudan açılamadı, bilgi resmi sayfanın arama özetinden.
export const ATA_STATES = [
  { name: 'Baden-Württemberg', office: 'RP Stuttgart', url: 'https://rp.baden-wuerttemberg.de/fileadmin/RP-Internet/Themenportal/Gesundheit/_DocumentLibraries/Documents/LPA_BerBez-Ausl-ATA_OTA.pdf',
    fee: ['en çok 350 €', 'bis 350 €'],
    note: ['Başvuru postayla. Eyalette işveren ilgisi veya danışmanlık belgesi isteniyor.', 'Antrag per Post. Verlangt wird ein Arbeitgeberinteresse im Land oder ein Beratungsnachweis.'] },
  { name: 'Bayern', office: 'LfP', url: `${LFP}/anerkennung/gesundheitsfachberufe/`,
    fee: ['40–70 € + Urkunde 40 €', '40–70 € + Urkunde 40 €'],
    note: ['İnternetten veya postayla. Başladıktan sonra sınavdan kursa, kurstan sınava geçilemiyor.', 'Online oder per Post. Nach Beginn ist kein Wechsel zwischen Prüfung und Lehrgang möglich.'] },
  { name: 'Berlin', office: 'LAGeSo', url: 'https://service.berlin.de/dienstleistung/331495/', excerpt: true, fee: null,
    note: ['Yurt dışından da başvurulabilir. Formda sınav mı kurs mu istediğini ayrıca bildiriyorsun.', 'Antrag auch aus dem Ausland möglich. Die Wahl der Maßnahme erklären Sie gesondert.'] },
  { name: 'Brandenburg', office: 'LAVG', url: 'https://lavg.brandenburg.de/lavg/de/gesundheit/gesundheitsfachberufe/anerkennungsverfahren-drittstaaten/',
    fee: ['170–845 € + izin 53–226 €', '170–845 € + Erlaubnis 53–226 €'],
    note: ['Bonn’daki ZAB raporu 515 € ve 8–10 ay. B2 belgesi sınavdan önce sunulmalı.', 'ZAB-Gutachten 515 €, 8–10 Monate. B2 muss vor der Prüfung vorliegen.'] },
  { name: 'Bremen', office: 'Senatorin für Gesundheit', url: 'https://www.service.bremen.de/dienstleistungen/anerkennung-als-anaesthesietechnische-assistentin-oder-anaesthesietechnischer-assistent-mit-berufsqualifikation-aus-drittstaaten-beantragen-201047', excerpt: true, fee: null,
    note: ['ATA için ayrı sayfası var. Başvuru yalnızca internetten.', 'Eigene Seite für ATA. Der Antrag ist nur elektronisch möglich.'] },
  { name: 'Hamburg', office: 'Sozialbehörde', url: 'https://www.hamburg.de/service/info/111093595/', excerpt: true,
    fee: ['200–750 €', '200–750 €'],
    note: ['ATA için ayrı sayfası var. Karşılaştırmadan vazgeçip doğrudan sınav veya kurs seçilebiliyor.', 'Eigene Seite für ATA. Ein Verzicht auf die Gleichwertigkeitsprüfung ist möglich.'] },
  { name: 'Hessen', office: 'HLfGP', url: 'https://hlfgp.hessen.de/gesundheitsfachberufe/auslaendische-abschluesse-gesundheitsberufe',
    fee: ['110 € + Urkunde 110 €', '110 € + Urkunde 110 €'],
    note: ['Form internette doldurulur, ama çıktısı ve belgeler yine de postayla gönderilir.', 'Online ausfüllen, trotzdem ausgedruckt mit allen Unterlagen per Post schicken.'] },
  { name: 'Mecklenburg-Vorpommern', office: 'LAGuS', url: 'https://www.lagus.mv-regierung.de/LPH/Auslaendische-Bildungsabschluesse/', excerpt: true, fee: null,
    note: ['ATA sayfasını bulamadık. Aynı yasaya bağlı OTA sayfası sınav veya kurs seçimini yazıyor.', 'Keine eigene ATA-Seite gefunden. Die OTA-Seite (gleiches Gesetz) nennt die Wahl zwischen Prüfung und Lehrgang.'] },
  { name: 'Niedersachsen', office: 'Landesamt für Soziales', url: ATA_SOURCES.lower.url,
    fee: ['yaklaşık 200 €, Verzicht ile 100 € + Urkunde 53 €', 'ca. 200 €, mit Verzicht 100 € + Urkunde 53 €'],
    note: ['ZAB raporu gerekirse 515 € daha. Sınavı geçersen dil şartı da karşılanmış sayılır.', 'Falls nötig, ZAB-Gutachten 515 € extra. Die bestandene Kenntnisprüfung gilt auch als Sprachnachweis.'] },
  { name: 'Nordrhein-Westfalen', office: 'Bezirksregierung Münster (ZAG-PuG)', url: 'https://www.brms.nrw.de/themen/gesundheit-und-soziales/zentrale-anerkennungsstelle-fuer-gesundheitsberufe/zag-pug/faq', excerpt: true,
    fee: ['genelde 112,50–350 €', 'in der Regel 112,50–350 €'],
    note: ['Denkliğe Münster bakıyor. Dosya tamamlandıktan sonra 2–4 ay yazıyor. Okullar sınav için ayrıca ücret alabilir.', 'Münster prüft die Gleichwertigkeit, laut Übersicht 2–4 Monate ab Vollständigkeit. Schulen können für die Prüfung Kosten verlangen.'] },
  { name: 'Rheinland-Pfalz', office: 'LSJV', url: 'https://lsjv.rlp.de/fileadmin/lsjv/Themen/Gesundheit/Gesundheitsberufe/NA-Heilberufe/AB_Antrag_GB_andere.pdf',
    fee: ['50–300 € + izin 44 €', '50–300 € + Erlaubnis 44 €'],
    note: ['Formda ATA adıyla geçiyor. Bonn’dan rapor gerekirse 417 € veya 515 € daha.', 'ATA ist im Formular genannt. Falls nötig, Gutachten aus Bonn für 417 € oder 515 €.'] },
  { name: 'Saarland', office: 'Landesamt für Soziales', url: 'https://www.saarland.de/las/DE/themen/gesundheitsberufe/faq_NAH/faq_NAH', excerpt: true, fee: null,
    note: ['Genel sağlık meslekleri sayfası var, ATA’ya özel bilgi bulamadık.', 'Es gibt eine Seite zu Gesundheitsfachberufen, aber keine eigenen Angaben zu ATA.'] },
  { name: 'Sachsen', office: 'KSV Sachsen', url: 'https://www.koordination-gesundheitsfachberufe.sachsen.de/haeufig-gestellte-fragen-faq-3988.html', excerpt: true, fee: null,
    note: ['Yalnızca geldiğin ülkede bu meslekte kazandığın deneyim sayılıyor, Almanya’daki yardımcı işler sayılmıyor.', 'Es zählt nur Berufserfahrung im Beruf aus dem Herkunftsland, nicht als Hilfskraft in Deutschland.'] },
  { name: 'Sachsen-Anhalt', office: 'Landesamt für Soziales, Jugend und Gesundheit', url: 'https://las.sachsen-anhalt.de/themen/landespruefungsamt-fuer-gesundheitsberufe/nichtakademische-gesundheitsberufe/auslaendische-berufsabschluesse', excerpt: true,
    fee: ['Bescheid 100 € + Urkunde 90 €', 'Bescheid 100 € + Urkunde 90 €'],
    note: ['ATA listede var, ama ücretin ATA için de geçerli olduğu açıkça yazmıyor.', 'ATA steht in der Liste. Ob die Gebühren auch für ATA gelten, ist nicht eindeutig.'] },
  { name: 'Schleswig-Holstein', office: 'SHIBB', url: 'https://www.schleswig-holstein.de/DE/fachinhalte/B/beruflichebildung/anerkennung_Berufsqualifikation_auslaend.html', excerpt: true,
    fee: ['mesleğe göre 60–530 €', 'je nach Beruf 60–530 €'],
    note: ['ATA, makamın baktığı meslekler listesinde var.', 'ATA steht in der Liste der zuständigen Behörde.'] },
  { name: 'Thüringen', office: 'Landesverwaltungsamt', url: 'https://buerger.thueringen.de/kategorie?areaId=&pstCatId=213181445&pstGroupId=', excerpt: true, fee: null,
    note: ['Portalda ATA için hizmet görünüyor, ama ücret ve ayrıntı bulamadık. Makamı önceden teyit et.', 'Das Portal führt eine ATA-Leistung, Gebühren und Details fanden wir nicht. Zuständigkeit bitte vorher bestätigen lassen.'] },
];
