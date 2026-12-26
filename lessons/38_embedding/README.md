# 38-dars · Embedding va vektorli qidiruv

**Savol.** “FBS buyurtmam qaytarildi. Mahsulotni qayerdan olib ketaman?”

37-darsda qo‘llanmani `chunks.jsonl` fayliga ajratdik. Endi shu fayldan savolga mos bandni topamiz. Sotuvchi “olib ketaman” deb yozgan. Qo‘llanmada “qaytarish joyi” degan ibora ishlatilishi mumkin. Bu ikki matnni mazmuni bo‘yicha solishtirishga harakat qilamiz.

## Vektor qanday ishlaydi?

**Vektor** — tartiblangan sonlar ro‘yxati. `[3, 4]` ikki o‘lchamli vektor. Uni chizish uchun 3 katak o‘ngga, 4 katak yuqoriga yuring. **Embedding** — matn mazmunini ifodalash uchun model hisoblagan vektor.

Chap grafikda qaysi o‘q savol bilan bir tomonga qaragan? Qaysi o‘q eng uzun?

![Savol q va A bir yo‘nalishda. B uzunroq. Normallashdan keyin q va A bir nuqtada tugaydi.](assets/38-vektor-yo-nalishi.png)

O‘quv misolida savol `q = [3, 4]`, birinchi band `A = [6, 8]`, ikkinchi band `B = [20, 0]`. Skalyar ko‘paytma uchun mos koordinatalarni ko‘paytirib, natijalarni qo‘shamiz. `q · A = 50`, `q · B = 60`. Uzunroq B katta ball oldi.

Savolning uzunligi `√(3² + 4²) = 5`. Har bir qiymatni 5 ga bo‘lsak, `[0.6, 0.8]` chiqadi. Shu usulda barcha vektorlar uzunligini 1 ga keltiramiz. Bu **normallash** deyiladi. Endi skalyar ko‘paytma ikki o‘q orasidagi burchak kosinusini beradi. A uchun 1, B uchun 0.6 chiqadi. Kichik burchak katta o‘xshashlik balini beradi.

## Modelni qayerdan olamiz?

Hugging Face Hub — model, ma’lumotlar to‘plami va demolar joylashadigan platforma. Model kartasida tillar, ishlatish usuli, baholash natijalari va cheklovlar ko‘rsatiladi. **Files** bo‘limida vaznlar va tokenizer fayllarini ko‘ring. Darsda aniq nusxani qayta olish uchun kodda `revision` belgilangan. [UzEmbedder kartasi](https://huggingface.co/Dkmitc/uz-embedder-568m) · [Hugging Face Hub](https://huggingface.co/docs/hub/models-the-hub)

UzEmbedder `BAAI/bge-m3` asosida moslashtirilgan. O‘zbek va qoraqalpoq tillarining lotin va kirill yozuvlarini, ruscha va inglizchani qo‘llaydi. 568 million — model parametrlari soni, 8 192 — bitta matnning token chegarasi, 1 024 — bitta matn vektoridagi sonlar soni.

## Tajriba

Quyidagi buyruqlar repo ildizidan bajariladi. O‘z matnlaringizni solishtirish uchun 37-darsdagi fayl kerak emas.

```powershell
python -m pip install -e ".[embedding]"
python lessons/38_embedding/taqqoslash.py
```

Birinchi urinishda taxminan 1.16 GB model va tokenizer `.local/hub/` papkasiga yuklanadi. Model lokal ishlaydi. PyTorch CUDA’ni topganda GPU, boshqa hollarda CPU ishlatiladi. CUDA uchun qurilmangizga mos PyTorch paketini o‘rnating. [PyTorch o‘rnatish yo‘riqnomasi](https://pytorch.org/get-started/locally/)

[taqqoslash.py](taqqoslash.py) ichidagi `texts` ro‘yxatini o‘zgartiring. [Encoder](../../src/uzumbiznes_ai/embedding/encoder.py) bir marta yuklanadi. `encode(texts)` har bir gap uchun bitta qator qaytaradi. `vectors @ vectors.T` barcha juftlarning kosinus o‘xshashligini hisoblaydi. Masalan, `scores[0, 1]` birinchi va ikkinchi gapning bali. Faqat ballar kerak bo‘lsa, `encoder.compare(texts)` ni chaqiring.

Faylni tahrirlamasdan ham kamida ikkita matnni solishtirish mumkin. Har birini alohida qo‘shtirnoqqa oling.

```powershell
python lessons/38_embedding/embedding.py taqqosla "Tovarni qayerdan olaman?" "Mahsulotni qaysi joydan olib ketaman?" "Rasmni qanday yuklayman?"
python lessons/38_embedding/embedding.py --offline --dim 256 taqqosla "Salom" "Salom"
python lessons/38_embedding/embedding.py namuna
```

**Taxmin qiling.** Lotincha savolga qaysi matn yaqinroq? Qaysi matn savolga javob beradi?

![FBS lotincha bandi 0.7953, foto talabi 0.5108, kirillcha FBS savoli 0.8631.](assets/38-uzembedder-ballari.png)

Kirillcha savol eng yuqori ball oldi. Javob uchun kerakli ma’lumot lotincha bandda. Ball matnlarni tartiblaydi. Javob uchun bandni o‘qib, dalilni tekshiramiz.

Qo‘llanmada qidirish uchun [37-darsni](../37_chunking/) bajaring yoki tayyor `chunks.jsonl` faylini `.local/corpus/` ichiga joylang.

```powershell
python lessons/38_embedding/embedding.py tayyorla
python lessons/38_embedding/embedding.py sora "FBS buyurtmam qaytarildi. Mahsulotni qayerdan olib ketaman?" --preview 1500
```

Sinovdagi 1 652 ta chunk orasidan `manual-08:181:1` birinchi chiqdi. Uning matnida ombor sozlamalarida tanlangan qaytarish joyi ko‘rsatilgan. Korpus yangilansa yoki qurilma almashsa, ballar va tartib o‘zgarishi mumkin. [Uzum qo‘llanmasi, 8.4-band](https://seller.uzum.uz/manual/uz/8.fbs/#_8-4-fbs-qaytarishlari-qanday-ishlaydi)

## Brauzerda qidirish

Python 3.11 virtual muhitida loyiha ildizidan ishlang. `chunks.jsonl` tayyor bo‘lsa, dastlabki ikki yuklash va chunklash buyrug‘ini o‘tkazib yuboring.

```powershell
python -m pip install -e ".[embedding]"
python lessons/37_chunking/01_yuklash.py
python lessons/37_chunking/02_chunking.py
python lessons/38_embedding/embedding.py web
```

Terminalda server ishga tushgach, [http://127.0.0.1:7860](http://127.0.0.1:7860) manzilini oching. Savol yozing va Enter bosing yoki **Qidirish** tugmasini tanlang. **To‘liq matn** uzun parchani ochadi. **Manba** havolasi asl sahifaga olib boradi. Ctrl+C serverni to‘xtatadi.

**Birinchi ishga tushirish.** `web` har bir chunkni kodlab, indeksni saqlaydi. Indeks mavjud bo‘lsa, dastur uni korpus va modelga mosligini tekshirib yuklaydi. Yangi savol uchun faqat savol vektori hisoblanadi. Korpus yangilanganda serverni to‘xtating, `tayyorla` va `web` buyruqlarini qayta bajaring.

**Sinov.** FBS qaytarish savoli bilan boshlang. Darsdagi nusxada 1 652 ta parcha orasidan `manual-08:181:1` 0,7765 ball bilan birinchi chiqdi. Manba havolasida 8.4-bandni tekshiring. Keyin shtrixkod haqida so‘rang. Hujjatlar yangilansa, parcha soni va ballar o‘zgaradi.

**Boshqa o‘lcham.** `python lessons/38_embedding/embedding.py --offline --dim 256 web --port 7861` buyrug‘i model keshda bo‘lsa, 256 o‘lchamli indeks bilan ishlaydi. Brauzerda yangi portni oching.

## Kodni qanday o‘qiymiz?

1. [Encoder](../../src/uzumbiznes_ai/embedding/encoder.py) tokenlarni raqamlarga aylantiradi. Transformer har token uchun 1 024 qiymat hisoblaydi. `states[:, 0, :self.dimension]` har matn uchun birinchi token qatorini oladi. Bu **CLS pooling**. So‘ng har bir vektor normallanadi.
2. [Indeks](../../src/uzumbiznes_ai/retrieval/index.py) matnlarni guruhlab hisoblaydi. Har vektorni asl chunk turgan qatorga yozadi. `.npz` faylda vektorlar, ID’lar, model nusxasi va korpus izi saqlanadi. Korpus o‘zgarganda `tayyorla`ni qayta bajaring.
3. [Qidiruv](../../src/uzumbiznes_ai/retrieval/search.py) savol vektorini barcha qatorlar bilan solishtiradi. `vectors @ question` har chunk uchun bitta ball hisoblaydi. Dastur eng yuqori ballarni manba havolasi bilan chiqaradi.
4. [Dars buyrug‘i](embedding.py) bu qadamlarni birlashtiradi. `sora` keyingi savollar uchun mavjud indeksni o‘qiydi va yangi savolni vektorga aylantiradi.
5. [Web API](../../src/uzumbiznes_ai/web/app.py) `POST /api/search` orqali savolni oladi. `SearchEngine.ask()` terminal va web uchun bir xil qidiruvni bajaradi. `GET /api/index` ekrandagi parcha sonini va vektor o‘lchamini beradi.
6. [Brauzer kodi](../../src/uzumbiznes_ai/web/static/search.js) matnlarni `textContent` orqali chiqaradi. Savol o‘zgarsa, avvalgi so‘rov bekor qilinadi. Kech kelgan javob yangi natijani almashtirmaydi.

## Mustaqil sinov

[Belebele qidiruv sinovi](belebele.py) har bir tilda 900 ta savol va 488 ta parchani ishlatadi. Dastur o‘zbek, rus va ingliz tillarida birinchi o‘rindagi to‘g‘ri natijalar sonini va nDCG@10 balini chiqaradi. Birinchi ishga tushirishda [ma’lumotlar](https://huggingface.co/datasets/mteb/belebele) `.local/belebele/` papkasiga yuklanadi.

```powershell
python lessons/38_embedding/belebele.py
```

Savolni boshqa so‘zlar bilan yozing. Keyin 256 o‘lchamli indeksni alohida quring va bir xil savolni ikkalasiga ham bering.

```powershell
python lessons/38_embedding/embedding.py --offline --dim 256 tayyorla
python lessons/38_embedding/embedding.py --offline --dim 256 sora "FBS qaytgan tovarni qayerdan olaman?"
python lessons/38_embedding/embedding.py --offline sora "FBS qaytgan tovarni qayerdan olaman?"
```

`--offline` model keshda bo‘lganda ishlaydi. `--dim`, `--device`, `--chunks` va `--index` buyruqdan oldin yoziladi. `--top-k` va `--preview` esa `sora`dan keyin beriladi.

Ikkala natijadagi eng yaxshi bandni va indeks fayllari hajmini yozib oling. Yangi mavzuda, masalan, “Qadoq ustiga shtrixkodni qayerga yopishtiraman?” savoli bilan tajribani takrorlang. Qaysi bandda joylashuv aniq aytilganini tekshiring.
