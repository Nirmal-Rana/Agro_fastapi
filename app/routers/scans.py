import json
import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.ai_agent import analyze_crop_photo
from app.database import get_db
from app.models import Scan, User
from app.schemas import ScanOut
from app.security import get_current_user

router = APIRouter(prefix="/api/scans", tags=["scans"])
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}


def _to_out(scan: Scan) -> ScanOut:
    return ScanOut(
        id=scan.id,
        crop=scan.crop,
        disease=scan.disease,
        confidence=scan.confidence,
        severity=scan.severity,
        symptoms=scan.symptoms,
        solutions=json.loads(scan.solutions_json),
        preventions=json.loads(scan.preventions_json),
        image_url=f"/uploads/{scan.image_filename}",
        created_at=scan.created_at,
    )


@router.post("", response_model=ScanOut, status_code=status.HTTP_201_CREATED)
async def create_scan(
    photo: UploadFile = File(...),
    crop_hint: str = Form(""),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if photo.content_type not in ALLOWED_MIME:
        raise HTTPException(status_code=400, detail="Use JPEG, PNG, or WEBP")
    raw = await photo.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty upload")

    ext = Path(photo.filename or "leaf.jpg").suffix.lower() or ".jpg"
    filename = f"{uuid.uuid4().hex}{ext}"
    file_path = UPLOAD_DIR / filename
    file_path.write_bytes(raw)

    try:
        diag = analyze_crop_photo(raw, photo.content_type, crop_hint)
    except Exception as exc:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=502, detail=f"AI error: {exc}")

    scan = Scan(
        user_id=user.id,
        crop=diag.crop,
        disease=diag.disease,
        confidence=diag.confidence,
        severity=diag.severity,
        symptoms=diag.symptoms,
        solutions_json=json.dumps(diag.solutions),
        preventions_json=json.dumps(diag.preventions),
        image_filename=filename,
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return _to_out(scan)


@router.get("", response_model=List[ScanOut])
def list_scans(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Scan).filter(Scan.user_id == user.id).order_by(Scan.created_at.desc()).all()
    return [_to_out(r) for r in rows]


@router.delete("/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scan(scan_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scan = db.query(Scan).filter(Scan.id == scan_id, Scan.user_id == user.id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    (UPLOAD_DIR / scan.image_filename).unlink(missing_ok=True)
    db.delete(scan)
    db.commit()
