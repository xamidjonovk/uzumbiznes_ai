# Uzum Biznes AI

Uzum sotuvchisining savoliga mos bandni o‘zbekcha hujjatlardan topamiz. Masalan, «FBS buyurtmam qaytarildi. Mahsulotni qayerdan olib ketaman?» degan savolga javob berish uchun avval qo‘llanmadagi qaytarish tartibini topishimiz kerak.

## Darslar

| Dars | Nima qilamiz? | Natija |
| --- | --- | --- |
| [37 · Chunking](lessons/37_chunking/) | Sahifalar, jadvallar va e’lonlarni manbali bo‘laklarga ajratamiz. | `chunks.jsonl` |

Har dars bitta commit. Git tarixida dars oxiridagi kodni ko‘rish uchun `git log --oneline` buyrug‘ini ishlating. Oldingi darsni alohida papkada sinash uchun `git worktree add --detach ../uzum-37 37-dars` buyrug‘idan foydalaning.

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

## Arxitektura

```mermaid
flowchart LR
    A["HTML, CSV va e’lonlar"] --> B["corpus"]
    B --> C["sections.jsonl"]
    C --> D["chunking"]
    D --> E["chunks.jsonl"]
```

- [lessons/](lessons/) ichida dars buyruqlari va ularni izohlaydigan qo‘llanmalar bor.
- [src/uzumbiznes_ai/](src/uzumbiznes_ai/) ichida qayta ishlatiladigan Python modullari bor. `corpus` manbalarni o‘qiydi, `chunking` bo‘limlar chegarasini tanlaydi. `storage.py` fayl yozish va JSONL o‘qishni boshqaradi.
- [tests/](tests/) kichik, mahalliy misollarda kodni tekshiradi. Testlar uchun internet va Uzum akkaunti kerak emas.
- `.local/` ishga tushganda yaratiladi. Yuklangan manba nusxalari va hisoblangan natijalar Git’dan tashqarida turadi.

## Tekshirish

```powershell
python -m pip install -e ".[dev]"
python -m pytest
python -m ruff check src lessons tests
python -m ruff format --check src lessons tests
```

O‘quv loyihasi ochiq manbalar bilan ishlaydi. Muhim biznes qaroridan oldin topilgan bandning sanasi va rasmiy manbasini tekshiring. [Uzum sotuvchilari qo‘llanmasi](https://seller.uzum.uz/manual/uz/)
