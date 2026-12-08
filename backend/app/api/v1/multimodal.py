"""Multimodal image nameplate/fault analysis and audio transcription endpoints."""

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status


router = APIRouter(prefix="/multimodal", tags=["multimodal"])


@router.post("/analyze-image")
async def analyze_image(
    request: Request,
    file: UploadFile = File(...),
    prompt: str | None = Form(default=None),
):
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded image file is empty.")

    services = request.app.state.services
    try:
        return services.multimodal.analyze_image(
            filename=file.filename or "upload.jpg",
            content_bytes=contents,
            mime_type=file.content_type or "image/jpeg",
            prompt=prompt,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/transcribe")
async def transcribe_audio(request: Request, file: UploadFile = File(...)):
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded audio file is empty.")

    services = request.app.state.services
    try:
        return services.multimodal.transcribe_audio(
            filename=file.filename or "audio.wav",
            content_bytes=contents,
            mime_type=file.content_type or "audio/wav",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
