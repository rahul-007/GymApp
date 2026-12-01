"""Attach images to the warm-up/cool-down exercises (idempotent).

Most come from Free Exercise DB (same approved source as the main exercises); the quad stretch uses a
US Marine Corps public-domain photo from Wikimedia Commons. Run from the repo root:
  python backend/scripts/exercise_warmup_media.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests  # noqa: E402
from sqlalchemy import select  # noqa: E402

import exercise_pipeline as ep  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.models import DataSource, Exercise, ExerciseMedia  # noqa: E402

# slug -> Free Exercise DB id (only where the pictured movement matches ours)
DATASET = {
    "arm-circles": "Arm_Circles",
    "bodyweight-squat": "Bodyweight_Squat",
    "cat-cow": "Cat_Stretch",
    "childs-pose": "Childs_Pose",
    "standing-calf-stretch": "Calf_Stretch_Hands_Against_Wall",
}
COMMONS = {
    "standing-quad-stretch": (
        "https://upload.wikimedia.org/wikipedia/commons/2/2c/USMC-09294.jpg",
        "Public domain (work of the US federal government), via Wikimedia Commons",
        "US Marine Corps photo, https://commons.wikimedia.org/wiki/File:USMC-09294.jpg",
    ),
    "standing-hamstring-stretch": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b5/Woman_stretching_her_hamstrings_and_glutes_on_a_log_in_nature.jpg/960px-Woman_stretching_her_hamstrings_and_glutes_on_a_log_in_nature.jpg",
        "CC BY 2.0, photo by Shixart1985 via Wikimedia Commons",
        "https://commons.wikimedia.org/wiki/File:Woman_stretching_her_hamstrings_and_glutes_on_a_log_in_nature.jpg",
    ),
}


def ok(url: str) -> bool:
    return requests.head(url, timeout=20, allow_redirects=True, headers={"User-Agent": "GymApp/1.0 (educational)"}).status_code == 200


def main() -> None:
    dataset = {e["id"]: e for e in requests.get(ep.DATA_URL, timeout=60).json()}
    with SessionLocal() as db:
        source = db.scalar(select(DataSource).where(DataSource.name == ep.SOURCE_NAME))
        for slug, ds_id in DATASET.items():
            e = db.scalar(select(Exercise).where(Exercise.slug == slug))
            if not e or e.media:
                print(f"= {slug} skipped")
                continue
            for img in dataset[ds_id].get("images", []):
                url = f"{ep.BASE}/exercises/{img}"
                if ok(url):
                    e.media.append(ExerciseMedia(
                        url=url, media_type="image", source_id=source.id,
                        license="Unlicense (as stated by Free Exercise DB; image provenance unverified)",
                        attribution=source.attribution_text,
                    ))
            print(f"+ {slug}: {len(e.media)} images")
        for slug, (url, lic, attribution) in COMMONS.items():
            e = db.scalar(select(Exercise).where(Exercise.slug == slug))
            if not e or e.media or not ok(url):
                print(f"= {slug} skipped")
                continue
            e.media.append(ExerciseMedia(url=url, media_type="image", license=lic, attribution=attribution))
            print(f"+ {slug}: 1 image")
        db.commit()


if __name__ == "__main__":
    main()
