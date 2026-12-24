# 37-dars amaliyoti · Uzum yo‘riqnomasini chunklash

Uzum sotuvchisi FBO bo‘yicha ombordan qaytgan tovarini olib ketmoqchi. Jadvalda bir xil tovar o‘lchami uchun ikki xil narx ko‘rsatilgan. Narxning yonida **toifa, xizmat turi va amal qilish davri** qolmasa, keyingi qidiruv to‘g‘ri raqamni topib, uni noto‘g‘ri holatga qo‘llashi mumkin.

**Chunk** — qidiruvda qaytarish mumkin bo‘lgan hujjat parchasi. Masalan, jadval satri uchun ustun sarlavhasi va tarif qachondan amal qilishi ham parchaga kiradi. Ushbu mashg‘ulotda manbani yuklaymiz va chunk tayyorlaymiz.

```mermaid
flowchart LR
    A["Rasmiy HTML va CSV"] --> B["Matn, sarlavha va jadval satri"]
    B --> C["Token chegarasida chunk"]
    C --> D["Manbasi yozilgan JSONL"]
```

## Ishga tushirish

Python 3.11 virtual muhitida, repo ildizidan bajaring.

```powershell
python -m pip install -e .
python lessons/37_chunking/01_yuklash.py
python lessons/37_chunking/02_chunking.py --demo
python lessons/37_chunking/02_chunking.py
```

Yuklovchi 15 bob, oferta, sotuvchi sahifasi, rasmiy e’lon, tarif ilovalari va sotuvchilar kanalining to‘rttagacha ommaviy sahifasini oladi. Kalkulyatorning CSV nusxasi faqat xom namuna sifatida saqlanadi. Kalkulyator ichidagi misol narxlari chunk korpusiga kirmaydi.

| Fayl | Nimani o‘qiymiz? |
| --- | --- |
| `.local/corpus/raw/` | O‘zgartirilmagan HTML va CSV fayllar |
| `.local/corpus/manifest.json` | Har faylning URL’i, olingan vaqti, hajmi va SHA‑256 izi |
| `.local/corpus/sections.jsonl` | Sarlavha yo‘li, xatboshi, ro‘yxat va ustunlari saqlangan jadval satri |
| `.local/corpus/chunks.jsonl` | Har satrda bitta chunk va uning manba ma’lumoti |
| `.local/corpus/chunks-report.json` | Chunklar soni, eng uzun chunk va manba turlari bo‘yicha hisobot |

Manba mazmuni o‘zgarsa, yangi yuklashdagi sonlar ham o‘zgarishi mumkin. Bir xil `sections.jsonl`, tokenizer va token chegarasidan takroriy ishga tushirish bir xil chunklar beradi.

## Darsda ko‘rsatish tartibi

1. Brauzerda [qaytarish tariflari bo‘limini](https://seller.uzum.uz/manual/uz/7.work/#qaytarishlarni-saqlash-va-yig-ishga-tariflar) oching. O‘quvchilardan **KGT, O‘GT, YGT** sarlavhalari va ikkita sana bilan belgilangan jadvalni topishni so‘rang.
2. `python lessons/37_chunking/02_chunking.py --demo` buyrug‘idagi birinchi natijani ko‘rsating. 220 belgilik oynada sonlar keladi, lekin ustun nomlari tushib qoladi va tarixiy hamda keyingi davr bitta oynaga aralashadi.
3. Ikkinchi natijada shu bo‘limning sarlavhasi, jadval ustunlari, sana va bevosita havola borligini toping. O‘quvchi [corpus/html.py](../../src/uzumbiznes_ai/corpus/html.py) dagi `table_units()` orqali jadvaldan qaysi birlik chiqishini, [chunking/split.py](../../src/uzumbiznes_ai/chunking/split.py) dagi `units_as_text()` orqali u qidiruv matniga qanday aylanishini ko‘radi.
4. `section_chunks()` da keyingi birlik qo‘shilsa limitdan oshadigan joyni ko‘rsating. Shu yerda hozirgi chunk yopiladi, yangi chunk esa sarlavhani qaytadan oladi. Limit **384 model tokeni**, belgilar soni emas. Hisobga `passage:` prefiksi va tokenizerning maxsus tokenlari ham kiradi.
5. `chunks.jsonl` ichidan bitta yozuvni oching. `text` qidiruvga beriladigan matn, `source_url` dalilga olib boradigan havola, `source_units` esa chunk qaysi asl birliklardan chiqqanini ko‘rsatadi.

### Koddagi asosiy qaror

```python
if texts and count(body_for([*texts, short])) > budget:
    flush()
    short = fragment
texts.append(short)
```

`short` jadval izohi shu chunkning oldingi xatboshisida bor paytdagi ixcham variant. Yangi chunk ochilganda `fragment` ishlatiladi. Shunda jadval izohi yangi chunkning o‘zida ham qoladi. Juda uzun jadval satrini bo‘lishga to‘g‘ri kelsa, satr identifikatori va ustun yorlig‘i takrorlanadi.

### O‘quvchi sinovi

```powershell
python lessons/37_chunking/02_chunking.py --budget 256 --output .local/budget-256/chunks.jsonl
```

256 va 384 tokenli natijada chunk sonini solishtiring. Bir xil tarif satrini toping va toifa, sana hamda manbani uning o‘zidan aniqlasa bo‘lishini tekshiring. Kichikroq chunk ko‘payganda sarlavha qayta ko‘proq yoziladi. Qidiruv sifati esa keyingi tajribada o‘lchanadi.

Sanalar darsdagi jadvalning konteksti. Amaldagi tarifni bilish uchun rasmiy sahifaning oxirgi tahririni tekshiring. Rasmiy matnning to‘liq nusxasi mahalliy papkaga yuklanadi.

[Uzum sotuvchilar yo‘riqnomasi](https://seller.uzum.uz/manual/uz/) · [Vositachilik shartnomasi](https://seller.uzum.uz/seller/agreement/uz/) · [Tokenizer manbasi](https://huggingface.co/intfloat/multilingual-e5-small)
