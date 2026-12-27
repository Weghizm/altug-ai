// Sözlü ve pratik sınav kalıpları. Yalnızca kalıp bölümü açılınca indirilir (bkz. ExamPhrases.jsx).
// Başlık: { de, tr, en, fa, ar } · Kalıp: [Hochdeutsch, Umgangssprache ('' = yok), tr, en, fa, ar]

const HYGIENE = {
  id: 'hygiene',
  title: { de: 'Hygiene', tr: 'Hijyen', en: 'Hygiene', fa: 'بهداشت', ar: 'النظافة والتعقيم' },
  items: [
    ['Vor dem Patientenkontakt führe ich eine hygienische Händedesinfektion durch.', 'Bevor ich an den Patienten gehe, desinfiziere ich mir die Hände.', 'Hastaya dokunmadan önce ellerimi hijyenik olarak dezenfekte ederim.', 'I disinfect my hands before patient contact.', 'پیش از تماس با بیمار دست‌هایم را ضدعفونی می‌کنم.', 'أعقّم يديّ قبل ملامسة المريض.'],
    ['Ich halte die Einwirkzeit des Desinfektionsmittels ein.', 'Ich lasse das Mittel erst richtig einwirken.', 'Dezenfektanın etki süresine uyarım.', 'I observe the contact time of the disinfectant.', 'زمان اثر مادهٔ ضدعفونی‌کننده را رعایت می‌کنم.', 'ألتزم بمدة تأثير المطهّر.'],
    ['Ich prüfe Verpackung, Indikator und Verfallsdatum des Sterilguts.', 'Ich schaue, ob die Packung heil und noch haltbar ist.', 'Steril malzemenin ambalajını, indikatörünü ve son kullanma tarihini kontrol ederim.', 'I check the packaging, indicator and expiry date of sterile items.', 'بسته‌بندی، نشانگر و تاریخ انقضای وسایل استریل را بررسی می‌کنم.', 'أفحص الغلاف والمؤشر وتاريخ انتهاء صلاحية المواد المعقمة.'],
    ['Das Material ist nicht mehr steril. Ich verwerfe es und hole neues.', 'Das ist unsteril, das kommt weg. Ich hole ein neues.', 'Malzeme artık steril değil. Atıp yenisini alıyorum.', 'This item is no longer sterile. I discard it and get a new one.', 'این وسیله دیگر استریل نیست. آن را کنار می‌گذارم و نو می‌آورم.', 'لم تعد هذه الأداة معقمة. أتخلص منها وأحضر غيرها.'],
    ['Darf ich Sie kurz auf die Händedesinfektion aufmerksam machen?', 'Kurz noch die Hände desinfizieren, bitte.', 'El dezenfeksiyonunu kısaca hatırlatabilir miyim?', 'May I briefly remind you about hand disinfection?', 'اجازه هست ضدعفونی دست را یادآوری کنم؟', 'هل لي أن أذكّركم بتعقيم اليدين؟'],
    ['Handschuhe ersetzen die Händedesinfektion nicht.', 'Auch mit Handschuhen muss man sich die Hände desinfizieren.', 'Eldiven, el dezenfeksiyonunun yerini tutmaz.', 'Gloves do not replace hand disinfection.', 'دستکش جای ضدعفونی دست را نمی‌گیرد.', 'القفازات لا تغني عن تعقيم اليدين.'],
  ],
};

export const EXAM_PHRASES = {
  oral: [
    {
      id: 'einstieg',
      title: { de: 'Fall vorstellen', tr: 'Vakayı sunma', en: 'Presenting the case', fa: 'معرفی مورد', ar: 'عرض الحالة' },
      items: [
        ['Guten Tag, mein Name ist … Ich stelle Ihnen nun den Fall vor.', 'Hallo, ich bin … Ich erzähle Ihnen jetzt kurz, worum es geht.', 'İyi günler, adım … Şimdi size vakayı sunacağım.', 'Good morning, my name is … I will now present the case.', 'روز بخیر، نام من … است. اکنون مورد را معرفی می‌کنم.', 'طاب يومكم، اسمي … سأعرض عليكم الحالة الآن.'],
        ['Es handelt sich um eine Patientin / einen Patienten im Alter von … Jahren.', 'Es geht um eine Frau / einen Mann, … Jahre alt.', 'Hasta … yaşında bir kadın / erkek.', 'The patient is a woman / man aged …', 'بیمار یک زن / مرد … ساله است.', 'المريض امرأة / رجل بعمر … سنة.'],
        ['Geplant ist folgender Eingriff: …', 'Gemacht werden soll: …', 'Planlanan ameliyat: …', 'The planned procedure is: …', 'عمل برنامه‌ریزی‌شده: …', 'العملية المقررة هي: …'],
        ['Als Vorerkrankungen sind … bekannt.', 'Sie / Er hat schon länger …', 'Bilinen ek hastalıkları: …', 'Known pre-existing conditions are …', 'بیماری‌های زمینه‌ای شناخته‌شده: …', 'الأمراض السابقة المعروفة: …'],
        ['Für die Anästhesie ist besonders relevant, dass …', 'Für die Narkose ist vor allem wichtig, dass …', 'Anestezi açısından özellikle önemli olan …', 'It is particularly relevant for anaesthesia that …', 'آنچه برای بیهوشی اهمیت ویژه دارد این است که …', 'المهم للتخدير على وجه الخصوص أن …'],
        ['Daraus ergeben sich aus meiner Sicht drei Schwerpunkte: …', 'Für mich sind hier drei Sachen wichtig: …', 'Bence buradan üç ana nokta çıkıyor: …', 'In my view, this leads to three key points: …', 'به نظر من سه نکتهٔ اصلی از این نتیجه می‌شود: …', 'أرى أن هناك ثلاث نقاط أساسية: …'],
        ['Zusammenfassend liegt ein erhöhtes Risiko für … vor.', 'Kurz gesagt: Man muss hier mit … rechnen.', 'Özetle … açısından artmış risk var.', 'In summary, there is an increased risk of …', 'به‌طور خلاصه خطر … افزایش یافته است.', 'باختصار، هناك خطر متزايد لحدوث …'],
      ],
    },
    {
      id: 'nachfragen',
      title: { de: 'Nachfragen & Zeit gewinnen', tr: 'Soru sorma ve zaman kazanma', en: 'Asking back & gaining time', fa: 'پرسیدن دوباره و گرفتن زمان', ar: 'الاستيضاح وكسب الوقت' },
      items: [
        ['Könnten Sie die Frage bitte wiederholen?', 'Können Sie das bitte noch mal sagen?', 'Soruyu tekrar eder misiniz lütfen?', 'Could you please repeat the question?', 'ممکن است سؤال را تکرار کنید؟', 'هل يمكنكم إعادة السؤال من فضلكم؟'],
        ['Habe ich Sie richtig verstanden, dass Sie nach … fragen?', 'Sie meinen also …, richtig?', 'Doğru anladıysam … hakkında soruyorsunuz?', 'Have I understood correctly that you are asking about …?', 'درست فهمیدم که دربارهٔ … می‌پرسید؟', 'هل فهمت بشكل صحيح أنكم تسألون عن …؟'],
        ['Einen Moment bitte, ich ordne kurz meine Gedanken.', 'Moment, ich überlege kurz.', 'Bir dakika lütfen, düşüncelerimi toparlıyorum.', 'One moment please, let me organise my thoughts.', 'یک لحظه لطفاً، افکارم را مرتب می‌کنم.', 'لحظة من فضلكم، أرتّب أفكاري.'],
        ['Könnten Sie die Frage bitte etwas anders formulieren?', 'Können Sie das bitte anders sagen?', 'Soruyu biraz farklı ifade edebilir misiniz?', 'Could you please rephrase the question?', 'ممکن است سؤال را به شکل دیگری بیان کنید؟', 'هل يمكنكم صياغة السؤال بطريقة أخرى؟'],
        ['Möchten Sie, dass ich darauf näher eingehe?', 'Soll ich dazu noch mehr sagen?', 'Bunu biraz daha açmamı ister misiniz?', 'Would you like me to go into more detail?', 'می‌خواهید بیشتر توضیح بدهم؟', 'هل تودون أن أتوسع في ذلك؟'],
        ['Beziehen Sie sich auf die Zeit vor oder nach der Einleitung?', 'Meinen Sie vor oder nach der Einleitung?', 'İndüksiyondan öncesini mi sonrasını mı kastediyorsunuz?', 'Do you mean before or after induction?', 'منظورتان پیش از القای بیهوشی است یا پس از آن؟', 'هل تقصدون قبل بدء التخدير أم بعده؟'],
      ],
    },
    {
      id: 'struktur',
      title: { de: 'Antwort strukturieren', tr: 'Cevabı düzenleme', en: 'Structuring the answer', fa: 'ساختار دادن به پاسخ', ar: 'تنظيم الإجابة' },
      items: [
        ['Zunächst würde ich …, anschließend … und zum Schluss …', 'Erst mache ich …, dann … und am Ende …', 'Önce …, ardından … ve son olarak … yapardım.', 'First I would …, then … and finally …', 'نخست …، سپس … و در پایان … را انجام می‌دهم.', 'أولًا أقوم بـ …، ثم …، وأخيرًا …'],
        ['Ich gehe dabei systematisch vor.', 'Ich mache das Schritt für Schritt.', 'Bunu sistematik şekilde yaparım.', 'I proceed systematically.', 'در این کار نظام‌مند پیش می‌روم.', 'أعمل في ذلك بشكل منهجي.'],
        ['Oberste Priorität hat die Sicherheit der Patientin / des Patienten.', 'Am wichtigsten ist, dass der Patientin / dem Patienten nichts passiert.', 'En büyük öncelik hastanın güvenliğidir.', 'Patient safety is the top priority.', 'ایمنی بیمار بالاترین اولویت را دارد.', 'سلامة المريض هي الأولوية القصوى.'],
        ['Dabei sind mehrere Aspekte zu berücksichtigen: erstens …, zweitens …', 'Da muss man an mehrere Sachen denken: erstens …, zweitens …', 'Burada birkaç nokta dikkate alınmalı: birincisi …, ikincisi …', 'Several aspects need to be considered: first …, second …', 'در اینجا باید چند جنبه را در نظر گرفت: یکم …، دوم …', 'يجب مراعاة عدة جوانب: أولًا …، ثانيًا …'],
        ['Bezogen auf diesen Fall bedeutet das: …', 'Für unseren Fall heißt das: …', 'Bu vaka için bunun anlamı: …', 'Applied to this case, this means: …', 'در این مورد یعنی: …', 'بالنسبة لهذه الحالة يعني ذلك: …'],
        ['Ein weiterer wichtiger Punkt ist …', 'Was auch noch wichtig ist: …', 'Bir diğer önemli nokta …', 'Another important point is …', 'نکتهٔ مهم دیگر … است.', 'نقطة مهمة أخرى هي …'],
        ['Einerseits …, andererseits …', 'Auf der einen Seite …, aber auf der anderen …', 'Bir yandan …, diğer yandan …', 'On the one hand …, on the other hand …', 'از یک سو …، از سوی دیگر …', 'من ناحية …، ومن ناحية أخرى …'],
      ],
    },
    {
      id: 'begruenden',
      title: { de: 'Begründen', tr: 'Gerekçe gösterme', en: 'Giving reasons', fa: 'دلیل آوردن', ar: 'التعليل' },
      items: [
        ['Ich entscheide mich für dieses Vorgehen, weil …', 'Ich mache das so, weil …', 'Bu yolu seçiyorum, çünkü …', 'I choose this approach because …', 'این روش را انتخاب می‌کنم، چون …', 'أختار هذا الإجراء لأن …'],
        ['Aufgrund der Vorerkrankung besteht die Gefahr, dass …', 'Wegen der Krankheit kann es passieren, dass …', 'Ek hastalık nedeniyle … tehlikesi var.', 'Because of the pre-existing condition there is a risk that …', 'به‌دلیل بیماری زمینه‌ای این خطر وجود دارد که …', 'بسبب المرض السابق هناك خطر أن …'],
        ['Ziel dieser Maßnahme ist es, … zu vermeiden.', 'Damit will ich verhindern, dass …', 'Bu önlemin amacı … durumunu önlemektir.', 'The aim of this measure is to avoid …', 'هدف این اقدام پیشگیری از … است.', 'الهدف من هذا الإجراء هو تجنب …'],
        ['Das ist notwendig, da sonst … droht.', 'Das muss sein, sonst kommt es zu …', 'Bu gerekli, aksi hâlde … riski doğar.', 'This is necessary, otherwise there is a risk of …', 'این کار لازم است، وگرنه خطر … وجود دارد.', 'هذا ضروري، وإلا فهناك خطر حدوث …'],
        ['Der Vorteil besteht darin, dass …; nachteilig ist …', 'Gut daran ist, dass …; nicht so gut ist …', 'Avantajı …; dezavantajı ise …', 'The advantage is that …; a disadvantage is …', 'مزیت آن این است که …؛ عیب آن … است.', 'الميزة هي أن …؛ أما العيب فهو …'],
        ['Welches Vorgehen gewählt wird, hängt von … ab.', 'Kommt darauf an: …', 'Hangi yolun seçileceği … durumuna bağlıdır.', 'Which approach is chosen depends on …', 'انتخاب روش به … بستگی دارد.', 'يعتمد اختيار الإجراء على …'],
      ],
    },
    {
      id: 'sicherheit',
      title: { de: 'Patientensicherheit', tr: 'Hasta güvenliği', en: 'Patient safety', fa: 'ایمنی بیمار', ar: 'سلامة المريض' },
      items: [
        ['Mir fällt eine Unstimmigkeit auf. Deshalb unterbreche ich den Ablauf.', 'Da stimmt etwas nicht. Wir stoppen kurz.', 'Bir tutarsızlık fark ediyorum. Bu yüzden süreci durduruyorum.', 'I notice a discrepancy, so I interrupt the process.', 'متوجه یک ناهماهنگی می‌شوم، پس روند را متوقف می‌کنم.', 'ألاحظ عدم تطابق، لذلك أوقف سير العمل.'],
        ['Ich gleiche Patientenarmband, Akte und Einwilligung miteinander ab.', 'Ich vergleiche Armband, Akte und Einwilligung.', 'Hasta bilekliği, dosya ve onam formunu karşılaştırırım.', 'I compare the wristband, the notes and the consent form.', 'دستبند بیمار، پرونده و رضایت‌نامه را با هم تطبیق می‌دهم.', 'أقارن سوار المريض والملف وإقرار الموافقة.'],
        ['Die Einleitung beginnt erst, wenn die Frage eindeutig geklärt ist.', 'Solange das nicht klar ist, fangen wir nicht an.', 'Bu konu netleşmeden indüksiyona başlanmaz.', 'Induction only starts once this has been clearly resolved.', 'تا این موضوع روشن نشود، القای بیهوشی آغاز نمی‌شود.', 'لا يبدأ التخدير إلا بعد توضيح الأمر تمامًا.'],
        ['Ich informiere umgehend die zuständige Anästhesistin / den zuständigen Anästhesisten.', 'Ich sage sofort der Ärztin / dem Arzt Bescheid.', 'Sorumlu anestezi hekimine hemen haber veririm.', 'I immediately inform the anaesthetist in charge.', 'فوراً به پزشک بیهوشی مسئول اطلاع می‌دهم.', 'أُبلغ طبيب التخدير المسؤول فورًا.'],
        ['Medikamente bereite ich nach dem Vier-Augen-Prinzip vor.', 'Bei Medikamenten schaut immer noch jemand mit drauf.', 'İlaçları çift kontrol ilkesine göre hazırlarım.', 'I prepare medication using a two-person check.', 'داروها را با کنترل دو نفره آماده می‌کنم.', 'أُحضّر الأدوية وفق مبدأ التدقيق من شخصين.'],
        ['Den Vorfall melde ich über das CIRS, damit wir daraus lernen.', 'Ich melde das, damit es nicht noch mal passiert.', 'Olayı CIRS üzerinden bildiririm, böylece ders çıkarırız.', 'I report the incident through CIRS so that we can learn from it.', 'رویداد را در سامانهٔ CIRS گزارش می‌کنم تا از آن بیاموزیم.', 'أُبلغ عن الحادثة عبر نظام CIRS لنتعلم منها.'],
      ],
    },
    {
      id: 'recht',
      title: { de: 'Recht & Zuständigkeit', tr: 'Hukuk ve yetki', en: 'Law & responsibility', fa: 'قانون و مسئولیت', ar: 'القانون والمسؤولية' },
      items: [
        ['Die Aufklärung ist eine ärztliche Aufgabe. Ich prüfe, ob sie dokumentiert ist.', 'Aufklären muss die Ärztin / der Arzt. Ich schaue, ob alles unterschrieben ist.', 'Aydınlatma hekimin görevidir. Ben belgelenip belgelenmediğini kontrol ederim.', 'Obtaining informed consent is a doctor’s task. I check that it is documented.', 'آگاه‌سازی بیمار وظیفهٔ پزشک است. من ثبت آن را بررسی می‌کنم.', 'إعلام المريض مهمة الطبيب. وأنا أتحقق من توثيقه.'],
        ['Ohne ärztliche Anordnung verabreiche ich keine Medikamente.', 'Ohne Anordnung gebe ich nichts.', 'Hekim istemi olmadan ilaç vermem.', 'I do not give medication without a doctor’s order.', 'بدون دستور پزشک دارو نمی‌دهم.', 'لا أعطي أي دواء دون أمر طبي.'],
        ['Diese Aufgabe darf ich nur übernehmen, wenn ich sie sicher beherrsche.', 'Ich mache das nur, wenn ich es wirklich kann.', 'Bu görevi yalnızca güvenle yapabiliyorsam üstlenebilirim.', 'I may only take on this task if I can perform it safely.', 'این کار را تنها در صورتی می‌پذیرم که بر آن مسلط باشم.', 'لا أتولى هذه المهمة إلا إذا كنت أتقنها بأمان.'],
        ['Ich unterliege der Schweigepflicht und gebe keine Auskunft an Unbefugte.', 'Dazu darf ich leider nichts sagen.', 'Sır saklama yükümlülüğüm var, yetkisiz kişilere bilgi vermem.', 'I am bound by confidentiality and give no information to unauthorised people.', 'من ملزم به رازداری هستم و به افراد غیرمجاز اطلاعات نمی‌دهم.', 'أنا ملزم بالسرية المهنية ولا أعطي معلومات لغير المخوّلين.'],
        ['Der Wille der Patientin / des Patienten ist zu respektieren.', 'Was die Patientin / der Patient will, zählt.', 'Hastanın iradesine saygı gösterilmelidir.', 'The patient’s wishes must be respected.', 'باید به خواست بیمار احترام گذاشت.', 'يجب احترام إرادة المريض.'],
        ['Ich dokumentiere die Maßnahme zeitnah und vollständig.', 'Ich schreibe alles gleich auf.', 'Yapılanı zamanında ve eksiksiz belgelerim.', 'I document the measure promptly and completely.', 'اقدام را به‌موقع و کامل ثبت می‌کنم.', 'أوثّق الإجراء في حينه وبشكل كامل.'],
      ],
    },
    {
      id: 'team',
      title: { de: 'Team & Konflikte', tr: 'Ekip ve çatışma', en: 'Team & conflict', fa: 'تیم و تعارض', ar: 'الفريق والخلافات' },
      items: [
        ['Ich spreche das Problem ruhig und sachlich an.', 'Ich sage das ganz in Ruhe.', 'Sorunu sakin ve nesnel şekilde dile getiririm.', 'I address the problem calmly and objectively.', 'مشکل را آرام و منطقی مطرح می‌کنم.', 'أطرح المشكلة بهدوء وموضوعية.'],
        ['Ich habe Bedenken und bitte um eine kurze Unterbrechung.', 'Stopp, da habe ich kein gutes Gefühl.', 'Endişelerim var, kısa bir ara rica ediyorum.', 'I have concerns and ask for a short pause.', 'نگرانی دارم و خواهش می‌کنم کمی توقف کنیم.', 'لديّ مخاوف وأطلب توقفًا قصيرًا.'],
        ['Lassen Sie uns das bitte nach dem Eingriff unter vier Augen besprechen.', 'Reden wir nachher zu zweit darüber?', 'Bunu lütfen ameliyattan sonra baş başa konuşalım.', 'Let us discuss this in private after the procedure, please.', 'لطفاً این را پس از عمل، خصوصی صحبت کنیم.', 'لنناقش هذا على انفراد بعد العملية من فضلكم.'],
        ['Ich merke, dass du unsicher bist. Wie kann ich dich unterstützen?', 'Alles gut? Soll ich dir helfen?', 'Emin olmadığını fark ediyorum. Sana nasıl destek olabilirim?', 'I notice you are unsure. How can I support you?', 'می‌بینم مطمئن نیستی. چطور می‌توانم کمکت کنم؟', 'ألاحظ أنك غير واثق. كيف يمكنني مساعدتك؟'],
        ['Ich wiederhole die Anordnung, damit keine Missverständnisse entstehen.', 'Ich sage es noch mal, damit es klar ist: …', 'Yanlış anlaşılma olmasın diye istemi tekrar ediyorum.', 'I repeat the order to avoid misunderstandings.', 'دستور را تکرار می‌کنم تا سوءتفاهم پیش نیاید.', 'أكرر الأمر الطبي لتجنب سوء الفهم.'],
        ['Vor Patientinnen und Patienten tragen wir keine Konflikte aus.', 'Vor dem Patienten streiten wir nicht.', 'Hastaların önünde çatışma yaşamayız.', 'We do not argue in front of patients.', 'جلوی بیماران با هم بحث نمی‌کنیم.', 'لا نتجادل أمام المرضى.'],
      ],
    },
    {
      id: 'notfall',
      title: { de: 'Komplikation erklären', tr: 'Komplikasyonu anlatma', en: 'Explaining a complication', fa: 'توضیح عارضه', ar: 'شرح المضاعفات' },
      items: [
        ['Ich erkenne die Situation als Notfall und rufe sofort Hilfe.', 'Das ist ein Notfall, ich hole sofort Hilfe.', 'Durumun acil olduğunu anlar, hemen yardım çağırırım.', 'I recognise this as an emergency and call for help at once.', 'وضعیت را اورژانسی تشخیص می‌دهم و فوراً کمک می‌خواهم.', 'أدرك أن الحالة طارئة وأطلب المساعدة فورًا.'],
        ['Ich orientiere mich am ABCDE-Schema.', 'Ich gehe nach ABCDE vor.', 'ABCDE şemasına göre ilerlerim.', 'I follow the ABCDE approach.', 'طبق روش ABCDE پیش می‌روم.', 'أتّبع نهج ABCDE.'],
        ['Typische Anzeichen dafür sind …', 'Das merkt man an …', 'Bunun tipik belirtileri …', 'Typical signs of this are …', 'نشانه‌های معمول آن … است.', 'العلامات النموذجية لذلك هي …'],
        ['Als mögliche Ursachen kommen … infrage.', 'Das kann an … liegen.', 'Olası nedenler: …', 'Possible causes are …', 'علت‌های احتمالی: …', 'الأسباب المحتملة هي …'],
        ['Parallel dazu bereite ich die Notfallmedikamente auf Anordnung vor.', 'Gleichzeitig mache ich nach Anordnung die Notfallmedikamente fertig.', 'Aynı anda hekim istemiyle acil ilaçları hazırlarım.', 'At the same time I prepare the emergency drugs as ordered.', 'هم‌زمان داروهای اورژانسی را طبق دستور آماده می‌کنم.', 'وفي الوقت نفسه أُحضّر أدوية الطوارئ حسب الأمر الطبي.'],
        ['Anschließend überprüfe ich, ob die Maßnahme wirkt.', 'Dann schaue ich, ob es hilft.', 'Ardından önlemin etkili olup olmadığını kontrol ederim.', 'I then check whether the measure is working.', 'سپس بررسی می‌کنم که آیا اقدام مؤثر بوده است.', 'بعد ذلك أتحقق من فعالية الإجراء.'],
      ],
    },
    HYGIENE,
    {
      id: 'unsicher',
      title: { de: 'Wenn ich unsicher bin', tr: 'Emin olmadığımda', en: 'When I am unsure', fa: 'وقتی مطمئن نیستم', ar: 'عندما لا أكون متأكدًا' },
      items: [
        ['Das kann ich im Moment nicht sicher beantworten. Ich würde in der SOP nachsehen.', 'Das weiß ich gerade nicht genau. Ich würde nachschauen.', 'Şu an buna kesin cevap veremiyorum. SOP’a bakardım.', 'I cannot answer that with certainty right now. I would check the SOP.', 'الان نمی‌توانم با اطمینان پاسخ بدهم. به SOP مراجعه می‌کنم.', 'لا أستطيع الإجابة بيقين الآن. سأراجع إجراءات العمل (SOP).'],
        ['Ich möchte mich korrigieren: Gemeint ist …', 'Moment, das war falsch. Ich meine …', 'Düzeltmek istiyorum: Kastettiğim …', 'I would like to correct myself: I mean …', 'می‌خواهم حرفم را اصلاح کنم: منظورم … است.', 'أود أن أصحح كلامي: أقصد …'],
        ['Mir fehlt gerade der Fachbegriff. Ich beschreibe es: …', 'Mir fällt das Wort nicht ein. Das ist das, womit man …', 'Terim şu an aklıma gelmiyor. Şöyle açıklayayım: …', 'The technical term escapes me. Let me describe it: …', 'اصطلاح تخصصی یادم نیست. توضیح می‌دهم: …', 'لا يحضرني المصطلح الآن. سأصفه: …'],
        ['Im Zweifel ziehe ich eine erfahrene Kollegin / einen erfahrenen Kollegen hinzu.', 'Wenn ich nicht sicher bin, frage ich jemanden mit mehr Erfahrung.', 'Şüphede kalırsam deneyimli bir meslektaşı çağırırım.', 'If in doubt, I involve an experienced colleague.', 'در صورت تردید از همکار باتجربه کمک می‌گیرم.', 'عند الشك أستعين بزميل ذي خبرة.'],
        ['Soweit ich weiß, …', 'Ich glaube, …', 'Bildiğim kadarıyla …', 'As far as I know, …', 'تا آنجا که می‌دانم …', 'على حد علمي …'],
        ['Darf ich auf diesen Punkt später zurückkommen?', 'Kann ich das später noch sagen?', 'Bu noktaya sonra dönebilir miyim?', 'May I come back to this point later?', 'اجازه هست بعداً به این نکته برگردم؟', 'هل يمكنني العودة إلى هذه النقطة لاحقًا؟'],
      ],
    },
    {
      id: 'schluss',
      title: { de: 'Abschluss', tr: 'Bitirme', en: 'Closing', fa: 'پایان', ar: 'الختام' },
      items: [
        ['Zusammenfassend lässt sich sagen, dass …', 'Kurz gesagt: …', 'Özetle şunu söyleyebilirim: …', 'In summary, …', 'به‌طور خلاصه می‌توان گفت …', 'خلاصة القول …'],
        ['Entscheidend sind für mich Sicherheit, Kommunikation und Dokumentation.', 'Am Ende zählt für mich: sicher arbeiten, reden, aufschreiben.', 'Benim için belirleyici olan güvenlik, iletişim ve belgelemedir.', 'What matters most to me is safety, communication and documentation.', 'برای من ایمنی، ارتباط و مستندسازی تعیین‌کننده است.', 'الأهم بالنسبة لي هو السلامة والتواصل والتوثيق.'],
        ['Damit habe ich die wesentlichen Punkte genannt.', 'Das waren die wichtigsten Punkte.', 'Böylece önemli noktaları belirtmiş oldum.', 'That covers the main points.', 'به این ترتیب نکات اصلی را گفتم.', 'بذلك أكون قد ذكرت النقاط الأساسية.'],
        ['Gern ergänze ich noch etwas, falls Sie es wünschen.', 'Wenn Sie möchten, sage ich noch etwas dazu.', 'İsterseniz memnuniyetle ekleme yaparım.', 'I am happy to add more if you wish.', 'اگر بخواهید با کمال میل بیشتر توضیح می‌دهم.', 'يسعدني أن أضيف المزيد إن رغبتم.'],
        ['Vielen Dank für das Gespräch.', 'Danke schön!', 'Görüşme için çok teşekkür ederim.', 'Thank you very much for the discussion.', 'از گفت‌وگو بسیار سپاسگزارم.', 'شكرًا جزيلًا على هذه المناقشة.'],
      ],
    },
  ],
  practical: [
    {
      id: 'kommentieren',
      title: { de: 'Handeln erklären', tr: 'Yaptığını anlatma', en: 'Explaining what I do', fa: 'توضیح کاری که می‌کنم', ar: 'شرح ما أقوم به' },
      items: [
        ['Als Erstes verschaffe ich mir einen Überblick.', 'Ich schaue erst mal, was los ist.', 'İlk olarak genel duruma bakıyorum.', 'First I get an overview.', 'نخست وضعیت کلی را بررسی می‌کنم.', 'أولًا آخذ نظرة عامة على الوضع.'],
        ['Ich führe nun … durch, weil …', 'Ich mache jetzt …, weil …', 'Şimdi … yapıyorum, çünkü …', 'I am now performing … because …', 'اکنون … را انجام می‌دهم، چون …', 'أقوم الآن بـ … لأن …'],
        ['Dabei achte ich besonders auf …', 'Dabei passe ich vor allem auf … auf.', 'Bunu yaparken özellikle … konusuna dikkat ediyorum.', 'In doing so, I pay particular attention to …', 'در این کار به‌ویژه به … توجه می‌کنم.', 'وأنتبه في ذلك خصوصًا إلى …'],
        ['Der Schritt ist abgeschlossen. Als Nächstes folgt …', 'Das ist fertig. Jetzt kommt …', 'Bu adım tamam. Sırada … var.', 'This step is complete. Next comes …', 'این مرحله تمام شد. بعدی … است.', 'انتهت هذه الخطوة. التالي هو …'],
        ['Ich überprüfe das Ergebnis noch einmal.', 'Ich schaue noch mal nach.', 'Sonucu bir kez daha kontrol ediyorum.', 'I check the result once more.', 'نتیجه را یک بار دیگر بررسی می‌کنم.', 'أتحقق من النتيجة مرة أخرى.'],
        ['Hier weiche ich vom Standard ab, da …', 'Hier mache ich es anders, weil …', 'Burada standarttan ayrılıyorum, çünkü …', 'I deviate from the standard here because …', 'در اینجا از روش استاندارد فاصله می‌گیرم، چون …', 'أخرج هنا عن الإجراء المعتاد لأن …'],
      ],
    },
    {
      id: 'arbeitsplatz',
      title: { de: 'Arbeitsplatz & Geräte', tr: 'Çalışma alanı ve cihazlar', en: 'Workplace & equipment', fa: 'محل کار و دستگاه‌ها', ar: 'مكان العمل والأجهزة' },
      items: [
        ['Ich überprüfe das Narkosegerät nach Checkliste und dokumentiere die Prüfung.', 'Ich checke das Gerät nach Liste und schreibe es auf.', 'Anestezi cihazını kontrol listesine göre inceler ve belgelerim.', 'I check the anaesthetic machine against the checklist and document it.', 'دستگاه بیهوشی را طبق چک‌لیست بررسی و ثبت می‌کنم.', 'أفحص جهاز التخدير وفق قائمة التحقق وأوثّق ذلك.'],
        ['Absaugung und Sauerstoffversorgung sind funktionsfähig.', 'Absaugung läuft, Sauerstoff ist da.', 'Aspiratör ve oksijen beslemesi çalışıyor.', 'Suction and oxygen supply are working.', 'ساکشن و منبع اکسیژن کار می‌کنند.', 'جهاز الشفط وإمداد الأكسجين يعملان.'],
        ['Ein separater Beatmungsbeutel liegt griffbereit.', 'Der Beatmungsbeutel liegt hier, falls wir ihn brauchen.', 'Ayrı bir ambu elimin altında hazır.', 'A separate resuscitation bag is within reach.', 'یک آمبوبگ جداگانه در دسترس است.', 'كيس التنفس اليدوي المنفصل في متناول اليد.'],
        ['Ich bereite das Material für den schwierigen Atemweg vor.', 'Ich lege alles bereit, falls die Intubation schwierig wird.', 'Zor hava yolu malzemesini hazırlıyorum.', 'I prepare the difficult airway equipment.', 'وسایل راه هوایی دشوار را آماده می‌کنم.', 'أُحضّر معدات مجرى الهواء الصعب.'],
        ['Alle Spritzen sind mit Wirkstoff und Konzentration beschriftet.', 'Auf jeder Spritze steht, was drin ist und wie stark.', 'Bütün enjektörlerde etken madde ve konsantrasyon yazılı.', 'All syringes are labelled with drug and concentration.', 'روی همهٔ سرنگ‌ها نام دارو و غلظت نوشته شده است.', 'جميع المحاقن مُعلَّمة باسم الدواء وتركيزه.'],
        ['Das Gerät weist einen Defekt auf. Ich sperre es und fordere Ersatz an.', 'Das Gerät ist kaputt. Das kommt weg, ich hole ein anderes.', 'Cihazda arıza var. Kullanım dışı bırakıp yedek istiyorum.', 'The device is faulty. I take it out of use and request a replacement.', 'دستگاه نقص دارد. آن را کنار می‌گذارم و جایگزین می‌خواهم.', 'يوجد عطل في الجهاز. أوقف استخدامه وأطلب بديلًا.'],
      ],
    },
    {
      id: 'patient',
      title: { de: 'Patient begrüßen', tr: 'Hastayı karşılama', en: 'Greeting the patient', fa: 'خوشامدگویی به بیمار', ar: 'استقبال المريض' },
      items: [
        ['Guten Tag, mein Name ist … Ich begleite Sie heute während der Anästhesie.', 'Hallo, ich bin … Ich bin heute bei Ihrer Narkose dabei.', 'İyi günler, adım … Bugün anestezi boyunca yanınızda olacağım.', 'Hello, my name is … I will be with you during the anaesthetic today.', 'روز بخیر، نام من … است. امروز هنگام بیهوشی همراه شما هستم.', 'مرحبًا، اسمي … سأرافقكم اليوم أثناء التخدير.'],
        ['Bitte nennen Sie mir Ihren vollständigen Namen und Ihr Geburtsdatum.', 'Sagen Sie mir bitte noch mal Ihren Namen und wann Sie geboren sind?', 'Lütfen adınızı soyadınızı ve doğum tarihinizi söyleyin.', 'Please tell me your full name and date of birth.', 'لطفاً نام کامل و تاریخ تولدتان را بگویید.', 'من فضلك اذكر اسمك الكامل وتاريخ ميلادك.'],
        ['Welcher Eingriff ist bei Ihnen geplant, und auf welcher Seite?', 'Was wird heute bei Ihnen gemacht, und auf welcher Seite?', 'Sizde hangi ameliyat planlandı ve hangi tarafta?', 'Which procedure are you having, and on which side?', 'چه عملی برای شما برنامه‌ریزی شده و در کدام سمت؟', 'ما العملية المقررة لك، وفي أي جهة؟'],
        ['Wann haben Sie zuletzt etwas gegessen und getrunken?', 'Wann haben Sie das letzte Mal was gegessen oder getrunken?', 'En son ne zaman bir şey yediniz ve içtiniz?', 'When did you last eat and drink?', 'آخرین بار کی چیزی خوردید و نوشیدید؟', 'متى أكلت وشربت آخر مرة؟'],
        ['Sind bei Ihnen Allergien oder Unverträglichkeiten bekannt?', 'Sind Sie gegen irgendwas allergisch?', 'Bilinen bir alerjiniz veya hassasiyetiniz var mı?', 'Do you have any known allergies or intolerances?', 'آیا آلرژی یا حساسیت شناخته‌شده‌ای دارید؟', 'هل لديك حساسية معروفة تجاه شيء ما؟'],
        ['Tragen Sie Zahnprothesen, Kontaktlinsen, Hörgeräte oder Schmuck?', 'Haben Sie ein Gebiss, Linsen, ein Hörgerät oder Schmuck an?', 'Takma diş, lens, işitme cihazı veya takı kullanıyor musunuz?', 'Do you have dentures, contact lenses, hearing aids or jewellery?', 'دندان مصنوعی، لنز، سمعک یا زیورآلات دارید؟', 'هل لديك أسنان صناعية أو عدسات أو سماعة أو حليّ؟'],
        ['Haben Sie lockere Zähne?', 'Wackelt bei Ihnen ein Zahn?', 'Sallanan dişiniz var mı?', 'Do you have any loose teeth?', 'دندان لق دارید؟', 'هل لديك أسنان متحركة؟'],
      ],
    },
    {
      id: 'beruhigen',
      title: { de: 'Beruhigen & informieren', tr: 'Sakinleştirme ve bilgilendirme', en: 'Reassuring & informing', fa: 'آرام کردن و آگاه کردن', ar: 'الطمأنة والإعلام' },
      items: [
        ['Ich kann gut nachvollziehen, dass Sie aufgeregt sind.', 'Klar sind Sie nervös, das geht vielen so.', 'Heyecanlı olmanızı çok iyi anlıyorum.', 'I can well understand that you are nervous.', 'کاملاً درک می‌کنم که نگران هستید.', 'أتفهم تمامًا أنك متوتر.'],
        ['Ich erkläre Ihnen jeden Schritt, bevor wir beginnen.', 'Ich sage Ihnen immer vorher, was kommt.', 'Başlamadan önce her adımı size açıklayacağım.', 'I will explain every step before we begin.', 'پیش از شروع هر مرحله را برایتان توضیح می‌دهم.', 'سأشرح لك كل خطوة قبل أن نبدأ.'],
        ['Ich lege Ihnen nun die Blutdruckmanschette an. Es wird kurz eng am Arm.', 'Jetzt drückt es gleich kurz am Arm.', 'Şimdi tansiyon manşonunu takıyorum. Kolunuz kısa süre sıkılacak.', 'I am now putting on the blood pressure cuff. It will feel tight for a moment.', 'اکنون کاف فشار خون را می‌بندم. بازویتان کمی فشرده می‌شود.', 'سأضع الآن سوار قياس الضغط. ستشعر بضغط قصير على ذراعك.'],
        ['Es folgt ein kurzer Einstich.', 'Achtung, das piekst jetzt kurz.', 'Şimdi kısa bir iğne batması hissedeceksiniz.', 'You will feel a short prick.', 'یک سوزش کوتاه احساس می‌کنید.', 'ستشعر بوخزة قصيرة.'],
        ['Bitte sagen Sie sofort Bescheid, wenn Sie sich unwohl fühlen.', 'Sagen Sie gleich, wenn was ist.', 'Kendinizi kötü hissederseniz lütfen hemen söyleyin.', 'Please tell us at once if you feel unwell.', 'اگر حالتان بد شد لطفاً فوراً بگویید.', 'أخبرنا فورًا إذا شعرت بأي انزعاج.'],
        ['Diese Frage beantwortet Ihnen die Ärztin / der Arzt. Ich gebe sie gern weiter.', 'Das fragen wir am besten die Ärztin / den Arzt.', 'Bu soruyu hekim yanıtlar. Memnuniyetle iletirim.', 'The doctor will answer that question. I will gladly pass it on.', 'این پرسش را پزشک پاسخ می‌دهد. با کمال میل منتقل می‌کنم.', 'هذا السؤال يجيب عنه الطبيب. يسعدني أن أنقله إليه.'],
        ['Möchten Sie noch eine warme Decke?', 'Ist Ihnen kalt? Ich hole Ihnen eine Decke.', 'Sıcak bir örtü ister misiniz?', 'Would you like a warm blanket?', 'یک پتوی گرم می‌خواهید؟', 'هل تريد بطانية دافئة؟'],
      ],
    },
    {
      id: 'einleitung',
      title: { de: 'Einleitung & Atemweg', tr: 'İndüksiyon ve hava yolu', en: 'Induction & airway', fa: 'القای بیهوشی و راه هوایی', ar: 'بدء التخدير ومجرى الهواء' },
      items: [
        ['Vor Beginn führen wir gemeinsam die Sicherheitscheckliste durch.', 'Bevor es losgeht, machen wir zusammen die Checkliste.', 'Başlamadan önce güvenlik kontrol listesini birlikte uygularız.', 'Before we start, we go through the safety checklist together.', 'پیش از شروع چک‌لیست ایمنی را با هم انجام می‌دهیم.', 'قبل البدء نراجع معًا قائمة السلامة.'],
        ['Ich gebe Ihnen jetzt Sauerstoff über die Maske. Atmen Sie bitte ruhig und tief ein und aus.', 'Jetzt kommt die Maske. Einfach ganz normal weiteratmen.', 'Şimdi maskeyle oksijen veriyorum. Lütfen sakin ve derin nefes alıp verin.', 'I am giving you oxygen through the mask. Please breathe calmly and deeply.', 'اکنون با ماسک اکسیژن می‌دهم. لطفاً آرام و عمیق نفس بکشید.', 'سأعطيك الأكسجين عبر القناع. تنفّس بهدوء وعمق من فضلك.'],
        ['Die Präoxygenierung ist abgeschlossen. Sind alle bereit für die Einleitung?', 'Genug Sauerstoff drin. Können wir?', 'Preoksijenasyon tamam. Herkes indüksiyona hazır mı?', 'Preoxygenation is complete. Is everyone ready for induction?', 'پره‌اکسیژناسیون کامل شد. همه برای القا آماده‌اند؟', 'اكتملت الأكسجة المسبقة. هل الجميع مستعد لبدء التخدير؟'],
        ['Ich reiche Ihnen das Laryngoskop und den Tubus an.', 'Hier, Laryngoskop. Und der Tubus.', 'Size laringoskopu ve tüpü uzatıyorum.', 'I am passing you the laryngoscope and the tube.', 'لارنگوسکوپ و لوله را به شما می‌دهم.', 'أناولكم منظار الحنجرة والأنبوب.'],
        ['Der Cuff ist geblockt. Ich kontrolliere den Cuffdruck.', 'Cuff ist geblockt, ich messe noch nach.', 'Kaf şişirildi. Kaf basıncını kontrol ediyorum.', 'The cuff is inflated. I am checking the cuff pressure.', 'کاف پر شد. فشار کاف را بررسی می‌کنم.', 'تم نفخ الكفة. أتحقق من ضغطها.'],
        ['Das Kapnogramm zeigt eine regelmäßige Kurve. Der Thorax hebt sich seitengleich.', 'CO₂ ist da, beide Seiten heben sich.', 'Kapnogram düzenli eğri gösteriyor. Göğüs iki tarafta eşit kalkıyor.', 'The capnogram shows a regular trace. The chest rises equally on both sides.', 'کاپنوگرام منحنی منظم نشان می‌دهد. قفسهٔ سینه دو طرف یکسان بالا می‌آید.', 'يُظهر مخطط ثاني أكسيد الكربون منحنى منتظمًا، والصدر يرتفع بالتساوي في الجانبين.'],
        ['Die Maskenbeatmung ist schwierig. Benötigen Sie weitere Hilfsmittel?', 'Mit der Maske geht es schlecht. Brauchen Sie noch was?', 'Maske ventilasyonu zor. Başka yardımcı malzeme gerekli mi?', 'Mask ventilation is difficult. Do you need further equipment?', 'تهویه با ماسک دشوار است. وسیلهٔ دیگری لازم دارید؟', 'التهوية بالقناع صعبة. هل تحتاجون إلى أدوات أخرى؟'],
      ],
    },
    {
      id: 'ueberwachung',
      title: { de: 'Überwachung während der OP', tr: 'Ameliyat sırasında takip', en: 'Monitoring during surgery', fa: 'پایش هنگام عمل', ar: 'المراقبة أثناء العملية' },
      items: [
        ['Die Vitalwerte sind derzeit stabil.', 'Im Moment sieht alles gut aus.', 'Yaşamsal bulgular şu an stabil.', 'Vital signs are currently stable.', 'علائم حیاتی در حال حاضر پایدار است.', 'العلامات الحيوية مستقرة حاليًا.'],
        ['Der Blutdruck fällt auf … Ich informiere die Anästhesistin / den Anästhesisten.', 'Der Druck geht runter auf …, ich sage Bescheid.', 'Tansiyon … değerine düşüyor. Anestezi hekimine haber veriyorum.', 'Blood pressure is falling to … I am informing the anaesthetist.', 'فشار خون به … افت می‌کند. به پزشک بیهوشی اطلاع می‌دهم.', 'ينخفض ضغط الدم إلى … أُبلغ طبيب التخدير.'],
        ['Ich kontrolliere Lagerung, Druckstellen und Zugänge regelmäßig.', 'Ich schaue immer wieder, ob der Patient gut liegt und die Zugänge laufen.', 'Pozisyonu, bası noktalarını ve damar yollarını düzenli kontrol ederim.', 'I regularly check positioning, pressure points and lines.', 'وضعیت بدن، نقاط فشار و رگ‌ها را مرتب بررسی می‌کنم.', 'أتحقق بانتظام من الوضعية ونقاط الضغط والقساطر الوريدية.'],
        ['Ich überwache die Körpertemperatur und setze aktive Wärmung ein.', 'Ich achte auf die Temperatur und halte den Patienten warm.', 'Vücut sıcaklığını izler ve aktif ısıtma uygularım.', 'I monitor body temperature and use active warming.', 'دمای بدن را پایش و از گرمایش فعال استفاده می‌کنم.', 'أراقب حرارة الجسم وأستخدم التدفئة الفعالة.'],
        ['Der Blutverlust beträgt bislang etwa … Milliliter.', 'Bis jetzt sind es ungefähr … Milliliter Blut.', 'Kan kaybı şu ana kadar yaklaşık … mililitre.', 'Blood loss so far is about … millilitres.', 'خونریزی تا کنون حدود … میلی‌لیتر است.', 'بلغ فقدان الدم حتى الآن نحو … مليلتر.'],
        ['Welche Medikamente soll ich als Nächstes vorbereiten?', 'Was soll ich als Nächstes aufziehen?', 'Sırada hangi ilaçları hazırlayayım?', 'Which medication should I prepare next?', 'داروی بعدی که باید آماده کنم چیست؟', 'ما الأدوية التي أُحضّرها تاليًا؟'],
      ],
    },
    {
      id: 'komplikation',
      title: { de: 'Notfall & klare Ansagen', tr: 'Acil durum ve net komutlar', en: 'Emergency & clear calls', fa: 'اورژانس و اعلام روشن', ar: 'الطوارئ والنداءات الواضحة' },
      items: [
        ['Achtung, die Sauerstoffsättigung fällt auf … Prozent!', 'Sättigung fällt! …!', 'Dikkat, oksijen satürasyonu yüzde … değerine düşüyor!', 'Attention, oxygen saturation is falling to … per cent!', 'توجه، اشباع اکسیژن به … درصد افت می‌کند!', 'انتباه، تشبع الأكسجين ينخفض إلى … بالمئة!'],
        ['Wir haben einen Notfall. Bitte rufen Sie sofort Verstärkung.', 'Notfall! Hol bitte sofort Hilfe!', 'Acil durum var. Lütfen hemen destek çağırın.', 'We have an emergency. Please call for help immediately.', 'وضعیت اورژانسی داریم. لطفاً فوراً کمک بخواهید.', 'لدينا حالة طارئة. اطلبوا الدعم فورًا من فضلكم.'],
        ['Ich bringe den Notfallwagen und den Defibrillator.', 'Ich hole den Notfallwagen und den Defi.', 'Acil arabasını ve defibrilatörü getiriyorum.', 'I am bringing the emergency trolley and the defibrillator.', 'ترالی اورژانس و دفیبریلاتور را می‌آورم.', 'أحضر عربة الطوارئ وجهاز الصدمات.'],
        ['Verstanden: … Milligramm … intravenös. Ich ziehe es jetzt auf.', 'Okay, … Milligramm … i.v., mache ich fertig.', 'Anlaşıldı: … miligram … damar içi. Şimdi çekiyorum.', 'Understood: … milligrams of … intravenously. I am drawing it up now.', 'متوجه شدم: … میلی‌گرم … وریدی. اکنون می‌کشم.', 'مفهوم: … ملليغرام من … وريديًا. أسحبه الآن.'],
        ['Das Medikament ist verabreicht, Uhrzeit …', '… ist drin, … Uhr.', 'İlaç verildi, saat …', 'The drug has been given at …', 'دارو داده شد، ساعت …', 'أُعطي الدواء، الساعة …'],
        ['Wer übernimmt die Leitung, und wer dokumentiert?', 'Wer sagt an, wer schreibt?', 'Kim yönetiyor, kim belgeliyor?', 'Who is leading, and who is documenting?', 'چه کسی رهبری و چه کسی ثبت می‌کند؟', 'من يتولى القيادة ومن يوثّق؟'],
        ['Die Werte haben sich stabilisiert. Ich überwache weiterhin engmaschig.', 'Es wird besser. Ich bleibe dran.', 'Değerler düzeldi. Yakından izlemeye devam ediyorum.', 'The values have stabilised. I continue to monitor closely.', 'مقادیر پایدار شد. همچنان از نزدیک پایش می‌کنم.', 'استقرت القيم. أواصل المراقبة عن كثب.'],
      ],
    },
    {
      id: 'ausleitung',
      title: { de: 'Ausleitung & Aufwachen', tr: 'Uyandırma', en: 'Emergence & waking up', fa: 'خروج از بیهوشی', ar: 'الإفاقة من التخدير' },
      items: [
        ['Die Operation ist beendet. Es ist alles vorbei.', 'Sie haben es geschafft!', 'Ameliyat bitti. Her şey tamamlandı.', 'The operation is over. It is all done.', 'عمل تمام شد. همه چیز به پایان رسید.', 'انتهت العملية. كل شيء انتهى.'],
        ['Bitte öffnen Sie die Augen und atmen Sie tief durch.', 'Machen Sie mal die Augen auf und atmen Sie tief ein.', 'Lütfen gözlerinizi açın ve derin nefes alın.', 'Please open your eyes and take a deep breath.', 'لطفاً چشم‌هایتان را باز کنید و نفس عمیق بکشید.', 'افتح عينيك من فضلك وتنفّس بعمق.'],
        ['Bitte drücken Sie meine Hand.', 'Drücken Sie mal meine Hand.', 'Lütfen elimi sıkın.', 'Please squeeze my hand.', 'لطفاً دستم را فشار دهید.', 'اضغط على يدي من فضلك.'],
        ['Haben Sie Schmerzen? Wie stark sind sie auf einer Skala von 0 bis 10?', 'Tut was weh? Von 0 bis 10, wie schlimm?', 'Ağrınız var mı? 0 ile 10 arasında ne kadar şiddetli?', 'Are you in pain? How strong is it from 0 to 10?', 'درد دارید؟ از ۰ تا ۱۰ چقدر شدید است؟', 'هل تشعر بألم؟ ما شدته من 0 إلى 10؟'],
        ['Ist Ihnen übel? Ich sage der Ärztin / dem Arzt Bescheid.', 'Ist Ihnen schlecht?', 'Mideniz bulanıyor mu? Hekime haber vereyim.', 'Do you feel sick? I will let the doctor know.', 'حالت تهوع دارید؟ به پزشک اطلاع می‌دهم.', 'هل تشعر بالغثيان؟ سأخبر الطبيب.'],
        ['Vor der Extubation prüfe ich, ob Absaugung und Maske bereitliegen.', 'Bevor der Tubus rauskommt: Absaugung und Maske da?', 'Ekstübasyondan önce aspiratör ve maskenin hazır olduğunu kontrol ederim.', 'Before extubation I check that suction and mask are ready.', 'پیش از خارج کردن لوله، آماده بودن ساکشن و ماسک را بررسی می‌کنم.', 'قبل نزع الأنبوب أتحقق من جاهزية جهاز الشفط والقناع.'],
      ],
    },
    {
      id: 'uebergabe',
      title: { de: 'Übergabe (SBAR)', tr: 'Hasta devri (SBAR)', en: 'Handover (SBAR)', fa: 'تحویل بیمار (SBAR)', ar: 'تسليم المريض (SBAR)' },
      items: [
        ['Situation: Ich übergebe Ihnen Frau / Herrn …, … Jahre alt, nach …', 'Ich bringe dir Frau / Herrn …, … Jahre, nach …', 'Durum: Size … ameliyatı sonrası … yaşındaki … Hanım’ı / Bey’i devrediyorum.', 'Situation: I am handing over Ms / Mr …, aged …, after …', 'وضعیت: خانم / آقای …، … ساله، پس از … را تحویل می‌دهم.', 'الوضع: أسلّمكم السيدة / السيد …، … سنة، بعد …'],
        ['Hintergrund: Bekannt sind …, Allergien: …', 'Vorgeschichte: …, Allergien: …', 'Öykü: Bilinen hastalıklar …, alerjiler: …', 'Background: known conditions are …, allergies: …', 'پیشینه: بیماری‌ها …، آلرژی‌ها: …', 'الخلفية: الأمراض المعروفة …، الحساسية: …'],
        ['Einschätzung: Kreislauf und Atmung sind stabil, die Schmerzen liegen bei … von 10.', 'Stand jetzt: stabil, Schmerzen … von 10.', 'Değerlendirme: Dolaşım ve solunum stabil, ağrı 10 üzerinden …', 'Assessment: circulation and breathing are stable, pain is … out of 10.', 'ارزیابی: گردش خون و تنفس پایدار است، درد … از ۱۰.', 'التقييم: الدورة الدموية والتنفس مستقران، والألم … من 10.'],
        ['Empfehlung: Bitte achten Sie besonders auf …', 'Pass bitte vor allem auf … auf.', 'Öneri: Lütfen özellikle … konusuna dikkat edin.', 'Recommendation: please pay particular attention to …', 'توصیه: لطفاً به‌ویژه به … توجه کنید.', 'التوصية: يرجى الانتباه خصوصًا إلى …'],
        ['Zuletzt verabreicht wurde … um … Uhr.', 'Zuletzt gab es … um …', 'En son saat … itibarıyla … verildi.', 'The last drug given was … at …', 'آخرین دارو … در ساعت … داده شد.', 'آخر ما أُعطي هو … الساعة …'],
        ['Könnten Sie die wichtigsten Punkte bitte kurz wiederholen?', 'Sagst du mir das Wichtigste noch mal kurz?', 'En önemli noktaları kısaca tekrar eder misiniz?', 'Could you briefly repeat the key points?', 'ممکن است نکات اصلی را کوتاه تکرار کنید؟', 'هل يمكنكم تكرار أهم النقاط باختصار؟'],
        ['Haben Sie noch Fragen zur Übergabe?', 'Noch Fragen?', 'Devirle ilgili sorunuz var mı?', 'Do you have any questions about the handover?', 'پرسشی دربارهٔ تحویل دارید؟', 'هل لديكم أسئلة حول التسليم؟'],
      ],
    },
    HYGIENE,
    {
      id: 'abschluss',
      title: { de: 'Dokumentation & Abschluss', tr: 'Belgeleme ve bitirme', en: 'Documentation & closing', fa: 'ثبت و پایان', ar: 'التوثيق والختام' },
      items: [
        ['Ich vervollständige das Protokoll mit Zeiten, Dosierungen und Besonderheiten.', 'Ich trage noch Zeiten, Dosen und alles Besondere ein.', 'Protokolü saatler, dozlar ve özel durumlarla tamamlıyorum.', 'I complete the record with times, doses and special events.', 'برگهٔ ثبت را با زمان‌ها، دوزها و موارد خاص کامل می‌کنم.', 'أُكمل السجل بالأوقات والجرعات والملاحظات الخاصة.'],
        ['Verbrauch und Verwurf der Betäubungsmittel dokumentiere ich mit Gegenzeichnung.', 'BtM-Reste werden zu zweit verworfen und aufgeschrieben.', 'Uyuşturucu ilaçların kullanımını ve imhasını ikinci imzayla belgelerim.', 'I document the use and disposal of controlled drugs with a countersignature.', 'مصرف و دورریز داروهای مخدر را با امضای دوم ثبت می‌کنم.', 'أوثّق استهلاك المواد المخدرة وإتلافها بتوقيع ثانٍ.'],
        ['Ich bereite den Arbeitsplatz nach Hygieneplan wieder auf.', 'Ich mache alles sauber und wieder startklar.', 'Çalışma alanını hijyen planına göre yeniden hazırlarım.', 'I prepare the workplace again according to the hygiene plan.', 'محل کار را طبق برنامهٔ بهداشت دوباره آماده می‌کنم.', 'أُعيد تجهيز مكان العمل وفق خطة النظافة.'],
        ['Rückblickend würde ich … anders machen.', 'Beim nächsten Mal würde ich … anders machen.', 'Geriye dönüp bakınca … kısmını farklı yapardım.', 'Looking back, I would do … differently.', 'اگر به عقب نگاه کنم، … را متفاوت انجام می‌دادم.', 'عند المراجعة، كنت سأقوم بـ … بشكل مختلف.'],
        ['Damit ist die Versorgung aus meiner Sicht abgeschlossen.', 'Von mir aus sind wir fertig.', 'Bence hastanın bakımı böylece tamamlandı.', 'From my side, the care is now complete.', 'از نظر من مراقبت در اینجا کامل شد.', 'من جهتي اكتملت الرعاية بهذا.'],
      ],
    },
  ],
};

/** Sınavın o anki adımına uyan grup. */
export const GROUP_FOR_STEP = {
  prep: 'einstieg', exam: 'struktur',
  vorbereitung: 'arbeitsplatz', einleitung: 'einleitung', aufrechterhaltung: 'ueberwachung', ausleitung: 'ausleitung',
};

export const PHRASE_NOTE = {
  oral: {
    de: 'Sprechen Sie vor der Kommission Hochdeutsch. Die Umgangssprache hilft beim Verstehen.',
    tr: 'Komisyona Hochdeutsch konuş. Umgangssprache, duyduğunu anlaman için.',
    en: 'Speak standard German to the examiners. The colloquial version helps you understand others.',
    fa: 'با هیئت ممتحن آلمانی معیار صحبت کنید. شکل محاوره‌ای برای فهمیدن دیگران است.',
    ar: 'تحدّث مع لجنة الامتحان بالألمانية الفصحى. الصيغة العامية تساعدك على فهم الآخرين.',
  },
  practical: {
    de: 'Mit der Kommission und bei der Übergabe Hochdeutsch. Mit Patienten und im Team passt manchmal auch Umgangssprache.',
    tr: 'Komisyonla ve hasta devrinde Hochdeutsch konuş. Hastayla ve ekip içinde bazen Umgangssprache de olur.',
    en: 'Use standard German with examiners and at handover. With patients and colleagues, colloquial German is sometimes fine.',
    fa: 'با ممتحنان و هنگام تحویل بیمار آلمانی معیار صحبت کنید. با بیمار و همکاران گاهی محاوره هم مناسب است.',
    ar: 'استخدم الألمانية الفصحى مع اللجنة وعند التسليم. ومع المرضى والزملاء تصلح العامية أحيانًا.',
  },
};
