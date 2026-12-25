// FSP für ATA in Bayern. Her bilgi resmi LfP kaynağına bağlıdır (kontrol: 25.12.2026).
// Metinler [tr, de] çiftleridir.

const LFP = 'https://www.lfp.bayern.de';

export const CHECKED_ON = '25.12.2026';

export const SOURCES = {
  page: { label: 'LfP: FSP Gesundheitsfachberufe', stand: '04.03.2026', url: `${LFP}/fachsprachenpruefung-gesundheitsfachberufe-bayern/` },
  rules: { label: 'Verfahrensordnung FSP (Version 4)', stand: '02.03.2026', url: `${LFP}/anerkennungsverfahren/Verfahrensordnung_FSP.pdf` },
  criteria: { label: 'Bewertungskriterien', stand: '18.03.2025', url: `${LFP}/wp-content/uploads/2025/03/Bewertungskriterien_Gesundheitsberufe_FSP.pdf` },
  example: { label: 'Beispielprüfung ATA', stand: '08.08.2023', url: `${LFP}/wp-content/uploads/2023/08/Beispielpruefung_ATA.pdf` },
  form: { label: 'Antragsformular', stand: '25.09.2025', url: `${LFP}/wp-content/uploads/2025/09/Antrag_FSP.pdf` },
  faq: { label: 'FAQ', stand: '10.03.2025', url: `${LFP}/wp-content/uploads/2023/10/FAQ_FSP_Stand_20250812.pdf` },
  start: { label: 'Merkblatt Starttermine', stand: '03.04.2025', url: `${LFP}/wp-content/uploads/2025/06/Merkblatt_Starttermine_FSP_Stand_20250403.pdf` },
  recognition: { label: 'LfP: Anerkennung', stand: '21.12.2026', url: `${LFP}/anerkennung/gesundheitsfachberufe/` },
};

export const KEY_FACTS = [
  [['Seviye', 'Niveau'], ['B2 (GER), meslek dili', 'B2 (GER), berufsbezogen']],
  [['Süre', 'Dauer'], ['60 dakika (3 × 20)', '60 Minuten (3 × 20)']],
  [['Ücret', 'Gebühr'], ['350 €, önceden ödenir', '350 €, im Voraus']],
  [['Yer', 'Ort'], ['LfP, Mildred-Scheel-Str. 4, 92224 Amberg', 'LfP, Mildred-Scheel-Str. 4, 92224 Amberg'], [
    ['LfP’nin resmi sayfasında Bayern için başka sınav yeri yazmıyor (kontrol: 25.12.2026).', 'Die LfP-Seite nennt für Bayern keinen anderen Prüfungsort (geprüft am 25.12.2026).'],
    ['Kayıttan önce çalıştığın kuruma veya denklik işlemine bakan memura sormanı tavsiye ederiz.', 'Wir empfehlen, vor der Anmeldung beim Arbeitgeber oder bei der zuständigen Sachbearbeitung nachzufragen.'],
    ['Kesin yer ve saat için sana gelen sınav davetiyesine bak.', 'Verbindlich sind Ort und Uhrzeit in Ihrer Prüfungseinladung.'],
  ]],
];

export const EXAM_PARTS = [
  { id: 't1', minutes: 20, name: 'Fachkraft-Patienten-Gespräch', short: 'Teil 1',
    text: ['Hastayla konuşma: kendini tanıt, soru sor, bilgi ver, danışmanlık yap.', 'Gespräch mit einer Patientin/einem Patienten: vorstellen, befragen, informieren, beraten.'] },
  { id: 't2a', minutes: 10, name: 'Fachkraft-Fachkraft-Gespräch', short: 'Teil 2a',
    text: ['Meslektaşla konuşma, resmi örnekte ameliyat sırasında hasta devri.', 'Gespräch im Team, im offiziellen Beispiel eine Übergabe während der OP.'] },
  { id: 't2b', minutes: 10, name: 'Beobachtung und Einschätzung', short: 'Teil 2b',
    text: ['Bir iş durumunu ATA gözünden anlat, sonra soruları yanıtla.', 'Eine Berufssituation aus Sicht der ATA beschreiben und Fragen beantworten.'] },
  { id: 't3', minutes: 20, name: 'Schriftliche Aufgabe', short: 'Teil 3',
    text: ['Mesleki bir metin yaz, resmi örnekte cerraha e-posta.', 'Einen berufstypischen Text schreiben, im offiziellen Beispiel eine E-Mail.'] },
];

export const SCORE_TABLE = {
  oral: {
    total: 60, pass: 36,
    rows: [
      ['Teil 1: Aufgabenbewältigung', 10], ['Teil 1: Gesprächsführung und Interaktion', 5], ['Teil 1: Fachsprache und Register', 5],
      ['Teil 2a: Aufgabenbewältigung', 5], ['Teil 2b: Aufgabenbewältigung', 5],
      ['Teil 2: Gesprächsführung und Interaktion', 5], ['Teil 2: Fachsprache und Register', 5],
      ['Teil 1 + 2: Phonologische Kompetenzen und Flüssigkeit', 10], ['Teil 1 + 2: Formale Richtigkeit', 10],
    ],
  },
  written: {
    total: 50, pass: 30,
    rows: [
      ['Aufgabenbewältigung und inhaltliche Angemessenheit', 20], ['Kommunikative Gestaltung', 10],
      ['Ausdrucksfähigkeit und terminologisches Vermögen', 10], ['Formale Richtigkeit', 10],
    ],
  },
};

export const INFO_SECTIONS = [
  { title: ['Bayern’de kimler girer?', 'Wer muss in Bayern teilnehmen?'], sources: ['start', 'faq', 'recognition'], items: [
    ['ATA için tanınma başvurusunu 01.03.2023’te veya sonrasında yapanlar kural olarak FSP’ye girer. Genel B2 sertifikası bunun yerine geçmez.', 'Wer den Antrag als ATA am 01.03.2023 oder später stellt, legt in der Regel die FSP ab. Ein allgemeinsprachliches B2-Zertifikat reicht dann nicht.'],
    ['Son kararı tanınma başvurunu yaptığın makam verir. Bavyera’da 01.07.2025’ten beri bu makam LfP’dir.', 'Es entscheidet die zuständige Anerkennungsbehörde. In Bayern ist das seit 01.07.2025 das LfP.'],
    ['FAQ’ye göre gerekmeyen durumlar: Almanca anadil, en az 10 yıl Almanca eğitim veren okul veya Almanca üç yıllık meslek eğitimi.', 'Laut FAQ nicht nötig bei Deutsch als Muttersprache, mindestens 10 Jahren deutschsprachiger Schule oder dreijähriger Berufsausbildung auf Deutsch.'],
    ['Sınava kayıt için dil sertifikası istenmez, ama LfP önceden B2 düzeyinde konuşabilmeni önerir.', 'Für die Anmeldung ist kein Sprachzertifikat nötig; das LfP empfiehlt aber, vorher auf B2 kommunizieren zu können.'],
  ] },
  { title: ['Kayıt nasıl yapılır?', 'Anmeldung'], sources: ['page', 'form', 'faq'], steps: true, items: [
    ['LfP’den e-postayla kişisel LfP-Vorgangsnummer’ini al.', 'Persönliche LfP-Vorgangsnummer per E-Mail erhalten.'],
    ['Antragsformular’ı doldur, imzala ve PDF olarak kontakt-fsp@lfp.bayern.de adresine gönder.', 'Antragsformular ausfüllen, unterschreiben und als PDF an kontakt-fsp@lfp.bayern.de senden.'],
    ['Gelen ödeme yazısındaki 350 €’yu 4 hafta içinde öde.', 'Kostenrechnung über 350 € innerhalb von 4 Wochen bezahlen.'],
    ['Ödeme ulaşınca tarih verilir. Davet en az 2 hafta önce e-postayla gelir.', 'Nach Zahlungseingang wird der Termin vergeben. Die Einladung kommt mindestens 2 Wochen vorher per E-Mail.'],
    ['Tatil gibi müsait olmadığın günleri baştan yaz. Tarih sonradan yalnızca hastalık gibi istisnalarda, belgeyle değişir.', 'Abwesenheiten sofort mitteilen. Eine Verschiebung ist nur im Ausnahmefall mit Nachweis möglich.'],
  ] },
  { title: ['Sınav günü', 'Prüfungstag'], sources: ['page', 'rules', 'faq'], items: [
    ['30 dakika önce orada ol. Yanında Personalausweis, Reisepass veya Aufenthaltstitel olsun.', '30 Minuten vorher da sein. Personalausweis, Reisepass oder Aufenthaltstitel mitbringen.'],
    ['Telefon, elektronik cihaz ve yardımcı kaynak yasak. Not almak serbest, kağıt ve kalem verilir.', 'Handy, Elektronik und Hilfsmittel sind verboten. Notizen sind erlaubt, Schreibmaterial wird gestellt.'],
    ['İki sınav görevlisi var: dil görevlisi sınavı yönetir, meslek görevlisi hastayı ve meslektaşı oynar.', 'Zwei Prüfende: Eine Person prüft die Sprache und leitet die Prüfung, die andere spielt die Gesprächspartner.'],
    ['Yazılı veya sözlü kısımla başlayabilirsin. Bölümlerin konuları birbirinden bağımsızdır.', 'Der Beginn ist mündlich oder schriftlich. Die Teile haben unterschiedliche Themen.'],
    ['Tıbbi bilgin puanlanmaz, yalnızca mesleki dilin değerlendirilir.', 'Fachwissen wird nicht geprüft, nur die berufsbezogene Sprache.'],
  ] },
  { title: ['Sonuç ve tekrar', 'Ergebnis und Wiederholung'], sources: ['page', 'rules', 'faq'], items: [
    ['Sözlü ve yazılı ayrı ayrı en az %60 olmalı. Biri diğerini telafi etmez.', 'Mündlich und schriftlich jeweils mindestens 60 %. Es gibt keinen Ausgleich.'],
    ['Bir kısımdan kalırsan sınavın tamamını tekrarlarsın: yeni başvuru ve yeniden 350 €.', 'Wer einen Teil nicht besteht, wiederholt die ganze Prüfung: neuer Antrag und erneut 350 €.'],
    ['Tekrar sayısı sınırsız. Son denemeden sonra en az 3 ay beklemek önerilir.', 'Unbegrenzt wiederholbar. Empfohlen wird ein Abstand von mindestens 3 Monaten.'],
    ['Sınav dosyanı görmek istersen sonuçtan sonraki 4 hafta içinde başvur.', 'Einsicht in die Prüfungsakte innerhalb von 4 Wochen nach dem Ergebnis beantragen.'],
    ['Habersiz gelmezsen ücret iade edilmez. Hastaysan en geç sınav günü haber ver ve Attest gönder.', 'Bei unentschuldigtem Fehlen wird die Gebühr einbehalten. Bei Krankheit spätestens am Prüfungstag melden und Attest vorlegen.'],
  ] },
  { title: ['Resmi hazırlık önerileri', 'Offizielle Tipps zur Vorbereitung'], sources: ['page', 'faq'], items: [
    ['LfP hazırlık kursu vermez. Almanya’da kendi alanında Praktikum veya Hospitation yapmanı önerir.', 'Das LfP bietet keine Kurse an und empfiehlt Praktika oder Hospitationen in Deutschland.'],
    ['Beispielprüfung ATA’yı açıklamalarıyla oku, konuşmaları canlandır ve yazılı görevi süreyle çalış.', 'Beispielprüfung ATA mit Kommentaren lesen, Gespräche simulieren und die schriftliche Aufgabe üben.'],
    ['Ücreti işveren üstlenebilir (Kostenübernahmeformular). Destek için Agentur für Arbeit’a sor.', 'Der Arbeitgeber kann die Kosten übernehmen (Kostenübernahmeformular). Förderung bei der Agentur für Arbeit erfragen.'],
  ] },
];

// LfP Beispielprüfung ATA'daki durumların kısa özeti. Partner bilgileri alıştırma için eklendi.
export const OFFICIAL_EXAMPLES = {
  t1: {
    title: 'Knie-TEP links in Spinalanästhesie',
    situation: 'Sie arbeiten als ATA im OP-Bereich und führen eine präanästhesiologische Visite durch.',
    facts: ['Name: Ursula Kuchlbauer', 'Geburtsdatum: 25.08.1973', 'Diagnose: Gonarthrose, linkes Kniegelenk', 'Geplante OP: Knie-TEP links', 'Anästhesie: Spinalanästhesie'],
    tasks: ['Begrüßen Sie die Patientin und stellen Sie sich vor.', 'Erfragen Sie Personalien, OP und Anästhesieverfahren, Voroperationen und Allergien.', 'Informieren Sie über den perioperativen Ablauf am OP-Tag.', 'Beraten Sie zum Umgang mit postoperativen Schmerzen.', 'Verabschieden Sie sich.'],
    partner: 'Ursula Kuchlbauer, Patientin',
    partner_notes: 'Hatte vor Jahren eine Blinddarmoperation und danach starke Übelkeit. Reagiert auf Pflaster mit Hautausschlag. Hat Angst, während der OP etwas zu hören oder zu spüren, und möchte wissen, ob sie Schmerzmittel verlangen darf.',
    opening: 'Guten Tag. Ich bin ehrlich gesagt ein bisschen nervös wegen morgen.',
  },
  t2a: {
    title: 'Ablösung während einer Dünndarmresektion',
    situation: 'Während einer laufenden OP werden Sie von Frau Müller abgelöst und übergeben ihr die Patientin.',
    facts: ['Patientin: Sybille Wurzer, 69 Jahre', 'Diagnose: akutes Abdomen bei Mesenterialinfarkt', 'OP: Dünndarmresektion', 'Anästhesie: Allgemeinanästhesie mit RSI, intubiert', 'Vorerkrankung: Vorhofflimmern', 'Allergie: Penicillin', 'Verlauf: Hypotonie unter 80/50 mmHg, unter Katecholaminen über Perfusor normalisiert', 'Blutverlust: 800 ml'],
    tasks: ['Stellen Sie die Patientin vor.', 'Berichten Sie über den Stand der OP.', 'Nennen Sie weitere Parameter, die übergeben werden müssen.', 'Besprechen Sie das Vorgehen nach Ausleitung und Extubation.'],
    partner: 'Frau Müller, Kollegin (ATA)',
    partner_notes: 'Kommt gerade aus einem anderen Saal und kennt die Patientin nicht. Fragt nach dem aktuellen Kreislauf, nach Zugängen und nach der weiteren Versorgung.',
    opening: 'Hallo, ich löse dich ab. Was muss ich über die Patientin wissen?',
  },
  t2b: {
    title: 'Maskenbeatmung bei der Einleitung',
    situation: 'Im Einleitungsraum hält eine Person in OP-Kleidung, mit Haube und Mundschutz, einer liegenden Patientin eine Sauerstoffmaske über das Gesicht. Im offiziellen Beispiel sehen Sie dazu ein Foto.',
    facts: [],
    tasks: ['Beschreiben Sie die Situation aus Sicht der ATA: Tätigkeiten, Emotionen, Umgebung.', 'Beantworten Sie die Fragen der Prüferin.'],
    partner: 'Prüferin',
    partner_notes: 'Fragt nach der Beschreibung, wie sich die Patientin fühlen könnte, wie man sie beruhigt und welche eigenen Erfahrungen der Prüfling mit solchen Situationen hat.',
    opening: 'Bitte beschreiben Sie die Situation aus Ihrer Sicht als ATA.',
  },
  t3: {
    title: 'E-Mail an den Operateur Dr. Weber',
    situation: 'Sie bereiten eine Operation vor. Ihnen fehlen Informationen, deshalb schreiben Sie dem Operateur Dr. Weber eine E-Mail.',
    facts: ['Patientin: Herta Gruber, 79 Jahre', 'Diagnose: Magenkarzinom', 'Geplante OP: subtotale Gastrektomie mit Roux-Y-Gastrojejunostomie'],
    tasks: ['Nennen Sie den Grund Ihres Schreibens und die Diagnose.', 'Beschreiben Sie die geplante OP.', 'Erfragen Sie die fehlenden Informationen für die Vorbereitung.', 'Achten Sie auf passende Anrede und Schlussformel.'],
    partner: 'Dr. Weber, Operateur',
    partner_notes: '',
    opening: '',
  },
};

export const PHRASES = {
  t1: [
    ['Guten Tag, mein Name ist … und ich bin Ihr Anästhesietechnischer Assistent / Ihre Anästhesietechnische Assistentin.', 'İyi günler, adım …, anestezi teknikerinizim.'],
    ['Zur Sicherheit: Können Sie mir bitte Ihren vollständigen Namen und Ihr Geburtsdatum nennen?', 'Güvenlik için adınızı soyadınızı ve doğum tarihinizi söyler misiniz?'],
    ['Wurden Sie schon einmal operiert? Haben Sie die Narkose gut vertragen?', 'Daha önce ameliyat oldunuz mu? Narkozu iyi tolere ettiniz mi?'],
    ['Haben Sie Allergien, zum Beispiel gegen Medikamente, Latex oder Pflaster?', 'İlaç, lateks veya flastere alerjiniz var mı?'],
    ['Ich erkläre Ihnen kurz, wie der Tag der Operation abläuft.', 'Ameliyat gününün nasıl geçeceğini kısaca anlatayım.'],
    ['Ich kann gut verstehen, dass Sie nervös sind. Wir sind die ganze Zeit bei Ihnen.', 'Gergin olmanızı anlıyorum. Sürekli yanınızda olacağız.'],
    ['Bitte melden Sie sich früh, wenn Sie Schmerzen haben. Auf einer Skala von 0 bis 10: Wie stark sind sie?', 'Ağrınız olursa erken haber verin. 0–10 arası ne kadar şiddetli?'],
    ['Haben Sie noch Fragen? Dann wünsche ich Ihnen alles Gute.', 'Başka sorunuz var mı? O zaman size geçmiş olsun, iyi dileklerimi sunarım.'],
  ],
  t2a: [
    ['Ich übergebe dir Frau …, … Jahre alt, mit der Diagnose …', 'Sana … yaşındaki, … tanılı … Hanım’ı devrediyorum.'],
    ['An Vorerkrankungen ist … bekannt. Achtung: Sie hat eine Penicillinallergie.', 'Bilinen ek hastalığı … Dikkat: penisilin alerjisi var.'],
    ['Die Einleitung verlief komplikationslos.', 'İndüksiyon komplikasyonsuz geçti.'],
    ['Intraoperativ kam es zu einer Hypotonie, die wir mit … behandelt haben.', 'Ameliyat sırasında hipotansiyon oldu, … ile tedavi ettik.'],
    ['Der Blutverlust beträgt bisher etwa … Milliliter.', 'Kan kaybı şimdiye kadar yaklaşık … ml.'],
    ['Aktuell ist sie kreislaufstabil.', 'Şu an dolaşımı stabil.'],
    ['Bitte achte besonders auf …', 'Lütfen özellikle … konusuna dikkat et.'],
    ['Habe ich etwas vergessen, oder hast du noch Fragen?', 'Unuttuğum bir şey var mı, sorun var mı?'],
  ],
  t2b: [
    ['Ich befinde mich im Einleitungsraum und bereite … vor.', 'İndüksiyon odasındayım ve … hazırlıyorum.'],
    ['Im Vordergrund steht für mich die Sicherheit der Patientin.', 'Benim için ön planda hastanın güvenliği var.'],
    ['Die Patientin wirkt auf mich angespannt, deshalb …', 'Hasta bana gergin görünüyor, bu yüzden …'],
    ['Ich vermute, dass …', 'Sanırım …'],
    ['In so einer Situation würde ich zuerst …, danach …', 'Böyle bir durumda önce …, sonra … yapardım.'],
    ['Aus meiner Erfahrung hilft es, ruhig zu sprechen und jeden Schritt anzukündigen.', 'Deneyimime göre sakin konuşmak ve her adımı önceden söylemek işe yarar.'],
  ],
  t3: [
    ['Sehr geehrter Herr Dr. …, / Sehr geehrte Frau Dr. …,', 'Sayın Dr. …,'],
    ['ich schreibe Ihnen bezüglich der Patientin …, geboren am …', '… doğumlu hasta … ile ilgili yazıyorum.'],
    ['Bei der Patientin wurde … diagnostiziert. Geplant ist eine …', 'Hastaya … tanısı kondu. … planlanıyor.'],
    ['Für die Vorbereitung benötige ich noch folgende Informationen: …', 'Hazırlık için şu bilgilere ihtiyacım var: …'],
    ['Könnten Sie mir bitte mitteilen, ob …?', '… olup olmadığını bana bildirebilir misiniz?'],
    ['Für eine kurze Rückmeldung bis … wäre ich Ihnen dankbar.', '… tarihine kadar kısa bir dönüş yaparsanız sevinirim.'],
    ['Mit freundlichen Grüßen', 'Saygılarımla'],
  ],
};

export const PLAIN_TERMS = [
  ['Spinalanästhesie', 'Betäubung über den Rücken, die Beine werden gefühllos', 'Spinal anestezi'],
  ['Allgemeinanästhesie', 'Vollnarkose, Sie schlafen tief', 'Genel anestezi'],
  ['Knie-TEP', 'künstliches Kniegelenk', 'Diz protezi'],
  ['Prämedikation', 'Medikament zur Beruhigung vor der OP', 'Premedikasyon'],
  ['Intubation', 'Einführen eines Beatmungsschlauchs in die Luftröhre', 'Entübasyon'],
  ['Extubation', 'Entfernen des Beatmungsschlauchs', 'Ekstübasyon'],
  ['peripherer Venenkatheter', 'dünner Schlauch in der Vene für Medikamente', 'Damar yolu'],
  ['Hypotonie', 'niedriger Blutdruck', 'Düşük tansiyon'],
  ['Hypertonie', 'Bluthochdruck', 'Yüksek tansiyon'],
  ['Vorhofflimmern', 'unregelmäßiger Herzschlag', 'Atriyal fibrilasyon'],
  ['Analgetikum', 'Schmerzmittel', 'Ağrı kesici'],
  ['PONV', 'Übelkeit und Erbrechen nach der Operation', 'Ameliyat sonrası bulantı-kusma'],
  ['nüchtern', 'nichts gegessen und getrunken, nach Vorgabe der Klinik', 'Aç karnına'],
  ['Aufwachraum', 'Raum, in dem Sie nach der OP überwacht werden', 'Uyanma odası'],
];
