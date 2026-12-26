# Uzum Biznes AI

Uzum sotuvchisining savoliga mos bandni o‘zbekcha hujjatlardan topamiz. Masalan, «FBS buyurtmam qaytarildi. Mahsulotni qayerdan olib ketaman?» degan savolga javob berish uchun avval qo‘llanmadagi qaytarish tartibini topishimiz kerak.

## Darslar

| Dars | Nima qilamiz? | Natija |
| --- | --- | --- |
| [37 · Chunking](lessons/37_chunking/) | Sahifalar, jadvallar va e’lonlarni manbali bo‘laklarga ajratamiz. | `chunks.jsonl` |
| [38 · Embedding](lessons/38_embedding/) | UzEmbedder yordamida matnni vektorga aylantirib, savolga eng yaqin bandlarni topamiz. | [Brauzerda qidiruv](lessons/38_embedding/#brauzerda-qidirish) va manbali natijalar |

Har darsning yakuniy kodi teg bilan belgilangan. Oldingi darsni alohida papkada sinash uchun `git worktree add --detach ../uzum-37 37-dars` buyrug‘idan foydalaning.

## Ishga tushirish

Python 3.11 bilan repo ildizida ishlang. Windows PowerShell uchun buyruqlar quyida. Linux va macOS’da virtual muhitni `source .venv/bin/activate` orqali yoqing.

```powershell
git clone https://github.com/xamidjonovk/uzumbiznes_ai.git
cd uzumbiznes_ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python lessons/37_chunking/01_yuklash.py
python lessons/37_chunking/02_chunking.py --demo
python lessons/37_chunking/02_chunking.py
```

Birinchi buyruqlar Uzum sahifalarini va 37-darsdagi token hisoblagichni internetdan oladi. Keyingi chunking tajribalarida mahalliy nusxalar ishlatiladi. Agar 37-darsdan `sections.jsonl` va `uzum-tokenizer.json` fayllaringiz tayyor bo‘lsa, ularni mos ravishda `.local/corpus/` va `.local/` ichiga olib, chunkingdan boshlashingiz mumkin.

38-dars uchun qo‘shimcha kutubxonalarni o‘rnating. Birinchi `namuna` buyrug‘i modelni yuklaydi. `tayyorla` buyrug‘i 37-darsdagi fayldan foydalanadi.

```powershell
python -m pip install -e ".[embedding]"
python lessons/38_embedding/taqqoslash.py
python lessons/38_embedding/embedding.py taqqosla "Tovarni qayerdan olaman?" "Mahsulotni qaysi joydan olib ketaman?"
python lessons/38_embedding/embedding.py namuna
python lessons/38_embedding/embedding.py tayyorla
python lessons/38_embedding/embedding.py sora "FBS buyurtmam qaytarildi. Mahsulotni qayerdan olib ketaman?"
python lessons/38_embedding/embedding.py web
```

[http://127.0.0.1:7860](http://127.0.0.1:7860) manzilida savol yozing. Qidiruv uchta eng yaqin parchani, kosinus balini va manba havolasini ko‘rsatadi. `chunks.jsonl` tayyor bo‘lsa, `web` buyrug‘i yetishmayotgan indeksni birinchi ishga tushishda o‘zi yaratadi. Serverni Ctrl+C bilan to‘xtating.

## Arxitektura

```mermaid
flowchart TD
    A["HTML, CSV va e’lonlar"] --> B["corpus"]
    B --> C["sections.jsonl"]
    C --> D["chunking"]
    D --> E["chunks.jsonl"]
    E --> F["UzEmbedder · chunk vektorlari"]
    F --> G["NPZ indeks"]
    H["O‘zbekcha savol"] --> I["UzEmbedder · savol vektori"]
    I --> J["Cosine bo‘yicha qidiruv"]
    G --> J
    E --> J
    J --> K["Eng yaqin band, ball va manba"]
    K --> L["Terminal yoki brauzer"]
```

- [lessons/](lessons/) ichida dars buyruqlari va ularni izohlaydigan qo‘llanmalar bor.
- [src/uzumbiznes_ai/](src/uzumbiznes_ai/) ichida qayta ishlatiladigan Python modullari bor. `corpus` manbalarni o‘qiydi, `chunking` bo‘limlar chegarasini tanlaydi. `storage.py` fayl yozish va JSONL o‘qishni boshqaradi. `embedding` matnni vektorga aylantiradi. `retrieval` vektorlarni saqlaydi, mosligini tekshiradi va qidiruv natijalarini tartiblaydi.
- [tests/](tests/) kichik, mahalliy misollarda kodni tekshiradi. Testlar uchun internet va Uzum akkaunti kerak emas.
- `.local/` ishga tushganda yaratiladi. Yuklangan manba nusxalari va hisoblangan natijalar Git’dan tashqarida turadi.

### Qaysi fayl qachon yangilanadi?

| O‘zgarish | Qayta ishga tushadigan qadam |
| --- | --- |
| Yangi savol | `sora` |
| Yangi token chegarasi | `02_chunking.py`, so‘ng `tayyorla` |
| Yangilangan manbalar | `01_yuklash.py`, `02_chunking.py`, so‘ng `tayyorla` |
| Yangi model yoki vektor o‘lchami | Shu model va o‘lcham bilan `tayyorla` |

## Tekshirish

```powershell
python -m pip install -e ".[dev]"
python -m pytest
python -m ruff check src lessons tests
python -m ruff format --check src lessons tests
```

O‘quv loyihasi ochiq manbalar bilan ishlaydi. Muhim biznes qaroridan oldin topilgan bandning sanasi va rasmiy manbasini tekshiring. [Uzum sotuvchilari qo‘llanmasi](https://seller.uzum.uz/manual/uz/)
