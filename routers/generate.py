import traceback
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from services.repo_service import fetch_files
from services.analyzer import analyze
from services.ai_service import generate_sections
from services.doc_service import build_doc

router = APIRouter(tags=["Documentation"])

class GenerateRequest(BaseModel):
    url: str      
    token: str    

@router.post("/generate-doc")
async def generate_doc(payload: GenerateRequest):
    try:
        print(f"Fetching repo files  url={payload.url}")
        files = await fetch_files(payload.url, payload.token)

        if not files:
            raise HTTPException(status_code=422,detail="No source files found. Check the URL and token.")

        print(f"Analysing {len(files)} files…")
        symbols = analyze(files)

        print("Calling Azure OpenAI…")
        sections = await generate_sections(symbols, repo_url=payload.url)

        print("Building .docx…")
        doc_bytes = build_doc(sections, repo_url=payload.url)

        return StreamingResponse(
            doc_bytes,
            media_type=(
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            ),
            headers={"Content-Disposition": "attachment; filename=documentation.docx"},
        )

    except Exception as exc:
        print("Unexpected error generating documentation")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(exc)) from exc
