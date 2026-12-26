"""Brauzer va Python qidiruvi orasidagi HTTP chegarasi."""

from pathlib import Path
from threading import Lock

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from ..retrieval.search import Hit, SearchEngine

STATIC = Path(__file__).with_name("static")


class Question(BaseModel):
    """Bo‘sh joylarni olib tashlab, modelga faqat mazmunli savol yuboramiz."""

    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=1000)


def create_app(engine: SearchEngine) -> FastAPI:
    """Bitta model va tekshirilgan indeksni barcha so‘rovlar uchun ulashamiz."""
    app = FastAPI(title="Uzum Biznes AI")
    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    model_lock = Lock()

    @app.get("/", include_in_schema=False)
    def home() -> FileResponse:
        """Qidiruv formasi va natijalar ro‘yxatini oching."""
        return FileResponse(STATIC / "index.html")

    @app.get("/api/index")
    def index_info() -> dict[str, int]:
        """Ekranda aynan yuklangan indeksning hajmini ko‘rsating."""
        count, dimension = engine.vectors.shape
        return {"chunks": count, "dimension": dimension}

    @app.post("/api/search")
    def find(request: Question) -> list[Hit]:
        """Savolni bir marta kodlang va eng yaqin uchta parchani to‘liq qaytaring.

        Bitta modelga bir vaqtda ikki hisob yuborilmasligi uchun so‘rovlar
        navbat bilan bajariladi. Brauzerga faqat matn, ball va manba chiqadi.
        """
        with model_lock:
            try:
                return engine.ask(request.question)
            except ValueError as error:
                raise HTTPException(422, detail=str(error)) from error
            except RuntimeError as error:
                raise HTTPException(503, detail="Model band. Qayta urinib ko‘ring.") from error

    return app


def serve(engine: SearchEngine, port: int) -> None:
    """Indeksni qayta o‘qimasdan, faqat shu kompyuterda web serverni ishga tushiring."""
    import uvicorn

    uvicorn.run(create_app(engine), host="127.0.0.1", port=port, access_log=False)
