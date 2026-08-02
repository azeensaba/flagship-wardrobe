"""Seed a rich local demo wardrobe for the development user.

Run inside the API container after migrations:

    python -m app.dev.seed_demo --reset

The seed is deterministic and only targets the configured development user
(default OIDC subject: ``demo``). It creates garment metadata, locally generated
catalog images in S3/MinIO, wear history, preference exemptions, completed AI
recommendations, and remodel outcomes.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import math
import random
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from io import BytesIO
from uuid import UUID, uuid4

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from sqlalchemy import delete, select

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.media.models import MediaAsset
from app.media.storage import storage
from app.recommendations.models import ItemPreference, Recommendation, RemodelEvent
from app.users.models import User
from app.wardrobe.models import ClothingItem
from app.wear_tracking.models import WearEvent

RNG = random.Random(20260821)
NOW = datetime.now(UTC).replace(microsecond=0)


@dataclass(frozen=True)
class GarmentSeed:
    name: str
    category: str
    color: str
    seasonality: str
    price: int
    purchased_days_ago: int
    wears: int
    last_worn_days_ago: int | None
    pattern: str = "regular"
    sentimental: bool = False
    seasonal_exempt: bool = False
    notes: str | None = None


GARMENTS: tuple[GarmentSeed, ...] = (
    # Tops: everyday workhorses through obvious dormant candidates.
    GarmentSeed("White Ribbed Tee", "tops", "white", "all_season", 28, 520, 58, 2, "heavy"),
    GarmentSeed("Black Boxy Tee", "tops", "black", "all_season", 32, 430, 44, 5, "heavy"),
    GarmentSeed("Oxford Blue Shirt", "tops", "blue", "all_season", 79, 610, 31, 8, "regular"),
    GarmentSeed("Sage Linen Shirt", "tops", "sage", "summer", 68, 410, 17, 35, "occasional"),
    GarmentSeed("Striped Breton Top", "tops", "navy", "spring", 55, 720, 12, 72, "occasional"),
    GarmentSeed("Burgundy Satin Blouse", "tops", "burgundy", "fall", 94, 480, 5, 116, "dormant"),
    GarmentSeed("Cream Turtleneck", "tops", "cream", "winter", 62, 700, 13, 104, "dormant", seasonal_exempt=True),
    GarmentSeed("Concert Graphic Tee", "tops", "charcoal", "all_season", 45, 970, 3, 190, "dormant", sentimental=True),
    # Bottoms.
    GarmentSeed("Straight Blue Jeans", "bottoms", "denim blue", "all_season", 110, 760, 64, 1, "heavy"),
    GarmentSeed("Black Tailored Trousers", "bottoms", "black", "all_season", 125, 580, 39, 4, "heavy"),
    GarmentSeed("Olive Cargo Pants", "bottoms", "olive", "fall", 88, 390, 21, 11, "regular"),
    GarmentSeed("Stone Wide-Leg Pants", "bottoms", "stone", "spring", 92, 360, 15, 48, "occasional"),
    GarmentSeed("Pleated Midi Skirt", "bottoms", "plum", "fall", 86, 680, 8, 67, "occasional"),
    GarmentSeed("White Denim Shorts", "bottoms", "white", "summer", 58, 540, 7, 126, "dormant", seasonal_exempt=True),
    GarmentSeed("Rust Corduroy Pants", "bottoms", "rust", "winter", 105, 820, 4, 154, "dormant"),
    GarmentSeed("Silver Party Skirt", "bottoms", "silver", "winter", 130, 440, 1, 212, "dormant"),
    # Dresses.
    GarmentSeed("Black Slip Dress", "dresses", "black", "all_season", 118, 690, 18, 14, "regular"),
    GarmentSeed("Navy Wrap Dress", "dresses", "navy", "spring", 145, 730, 12, 25, "regular"),
    GarmentSeed("Green Floral Midi", "dresses", "green", "summer", 96, 510, 9, 64, "occasional"),
    GarmentSeed("Chocolate Knit Dress", "dresses", "brown", "winter", 138, 620, 6, 83, "occasional"),
    GarmentSeed("Red Occasion Dress", "dresses", "red", "all_season", 240, 900, 3, 137, "dormant"),
    GarmentSeed("Champagne Formal Dress", "dresses", "champagne", "all_season", 310, 1200, 2, 248, "dormant", sentimental=True),
    GarmentSeed("Yellow Sundress", "dresses", "yellow", "summer", 82, 340, 4, 181, "dormant", seasonal_exempt=True),
    GarmentSeed("Unworn Printed Dress", "dresses", "teal", "spring", 124, 104, 0, None, "never"),
    # Outerwear.
    GarmentSeed("Camel Wool Coat", "outerwear", "camel", "winter", 390, 1050, 25, 96, "occasional", seasonal_exempt=True),
    GarmentSeed("Black Leather Jacket", "outerwear", "black", "all_season", 420, 1320, 37, 9, "regular"),
    GarmentSeed("Vintage Denim Jacket", "outerwear", "denim blue", "spring", 75, 1500, 14, 76, "occasional"),
    GarmentSeed("Olive Utility Jacket", "outerwear", "olive", "fall", 135, 520, 18, 19, "regular"),
    GarmentSeed("Cream Trench Coat", "outerwear", "cream", "spring", 260, 640, 11, 58, "occasional"),
    GarmentSeed("Purple Puffer", "outerwear", "purple", "winter", 185, 590, 10, 144, "dormant", seasonal_exempt=True),
    GarmentSeed("Oversized Check Blazer", "outerwear", "grey", "all_season", 210, 460, 3, 121, "dormant"),
    GarmentSeed("Cropped Bomber Jacket", "outerwear", "forest green", "fall", 170, 380, 2, 203, "dormant"),
    # Shoes.
    GarmentSeed("White Leather Sneakers", "shoes", "white", "all_season", 145, 680, 71, 1, "heavy"),
    GarmentSeed("Black Chelsea Boots", "shoes", "black", "fall", 220, 840, 32, 6, "heavy"),
    GarmentSeed("Tan Loafers", "shoes", "tan", "spring", 180, 560, 24, 16, "regular"),
    GarmentSeed("Grey Running Shoes", "shoes", "grey", "all_season", 165, 330, 52, 2, "heavy"),
    GarmentSeed("Red High-Top Sneakers", "shoes", "red", "all_season", 130, 470, 10, 68, "occasional"),
    GarmentSeed("Black Heeled Boots", "shoes", "black", "winter", 195, 720, 6, 118, "dormant"),
    GarmentSeed("Beige Espadrilles", "shoes", "beige", "summer", 105, 610, 5, 164, "dormant", seasonal_exempt=True),
    GarmentSeed("Metallic Party Heels", "shoes", "silver", "all_season", 225, 950, 2, 231, "dormant"),
    # Accessories.
    GarmentSeed("Black Crossbody Bag", "accessories", "black", "all_season", 160, 880, 49, 3, "heavy"),
    GarmentSeed("Brown Leather Belt", "accessories", "brown", "all_season", 72, 1000, 41, 7, "heavy"),
    GarmentSeed("Silk Printed Scarf", "accessories", "multicolor", "spring", 95, 760, 16, 22, "regular"),
    GarmentSeed("Navy Baseball Cap", "accessories", "navy", "summer", 38, 400, 20, 13, "regular"),
    GarmentSeed("Chunky Gold Necklace", "accessories", "gold", "all_season", 85, 620, 7, 63, "occasional"),
    GarmentSeed("Green Knit Beanie", "accessories", "green", "winter", 36, 510, 9, 133, "dormant", seasonal_exempt=True),
    GarmentSeed("Large Patterned Tote", "accessories", "orange", "all_season", 64, 450, 3, 109, "dormant"),
    GarmentSeed("Vintage Brooch", "accessories", "gold", "all_season", 55, 1800, 1, 287, "dormant", sentimental=True),
)

# Two dedicated remodel examples. Their wear histories are generated separately so the
# before/after comparison is predictable and interview-demo friendly.
REMODEL_SUCCESS = GarmentSeed(
    "Remodeled Patchwork Jacket", "outerwear", "indigo", "all_season", 150, 820, 0, None, "remodel_success"
)
REMODEL_FAILURE = GarmentSeed(
    "Remodeled Satin Skirt", "bottoms", "midnight", "all_season", 120, 760, 0, None, "remodel_failure"
)

COLOR_MAP: dict[str, tuple[int, int, int]] = {
    "white": (232, 232, 226), "black": (36, 38, 42), "blue": (77, 126, 167),
    "denim blue": (70, 101, 137), "sage": (128, 150, 129), "navy": (45, 57, 85),
    "burgundy": (114, 42, 57), "cream": (224, 215, 192), "charcoal": (70, 72, 76),
    "olive": (99, 106, 70), "stone": (172, 166, 151), "plum": (101, 58, 91),
    "rust": (167, 78, 46), "silver": (169, 173, 181), "green": (70, 126, 82),
    "brown": (105, 73, 53), "red": (174, 54, 53), "champagne": (207, 185, 147),
    "yellow": (220, 182, 64), "teal": (50, 125, 125), "camel": (177, 132, 83),
    "purple": (113, 83, 145), "grey": (128, 132, 136), "forest green": (51, 91, 69),
    "tan": (174, 127, 82), "beige": (204, 186, 157), "multicolor": (116, 118, 165),
    "gold": (190, 154, 64), "orange": (207, 105, 51), "indigo": (57, 70, 122),
    "midnight": (50, 48, 72),
}


def _safe_color(name: str) -> tuple[int, int, int]:
    return COLOR_MAP.get(name, (110, 120, 130))


def _lighten(rgb: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    return tuple(min(255, int(c + (255 - c) * amount)) for c in rgb)


def _darken(rgb: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    return tuple(max(0, int(c * (1 - amount))) for c in rgb)


def _draw_garment(draw: ImageDraw.ImageDraw, category: str, color: tuple[int, int, int], variant: int) -> None:
    """Draw a simple catalog-style garment silhouette with enough variation for testing."""
    cx = 360
    shadow = (25, 25, 28, 50)
    edge = _darken(color, 0.28)
    accent = _lighten(color, 0.22)

    if category == "tops":
        pts = [(265, 255), (205, 330), (245, 385), (285, 345), (285, 650), (435, 650), (435, 345), (475, 385), (515, 330), (455, 255), (405, 235), (390, 285), (330, 285), (315, 235)]
        draw.polygon([(x + 12, y + 18) for x, y in pts], fill=shadow)
        draw.polygon(pts, fill=color, outline=edge, width=5)
        draw.arc((325, 232, 395, 306), 0, 180, fill=accent, width=6)
        if variant % 3 == 0:
            draw.line((295, 430, 425, 430), fill=accent, width=12)
    elif category == "bottoms":
        pts = [(285, 245), (435, 245), (420, 650), (365, 650), (350, 420), (330, 650), (275, 650)]
        draw.polygon([(x + 12, y + 18) for x, y in pts], fill=shadow)
        draw.polygon(pts, fill=color, outline=edge, width=5)
        draw.line((290, 285, 430, 285), fill=accent, width=8)
        if variant % 2:
            draw.line((350, 300, 350, 410), fill=edge, width=4)
    elif category == "dresses":
        pts = [(320, 220), (400, 220), (425, 330), (500, 650), (220, 650), (295, 330)]
        draw.polygon([(x + 12, y + 18) for x, y in pts], fill=shadow)
        draw.polygon(pts, fill=color, outline=edge, width=5)
        draw.arc((330, 218, 390, 280), 0, 180, fill=accent, width=6)
        draw.line((285, 400, 435, 400), fill=accent, width=6)
    elif category == "outerwear":
        pts = [(285, 225), (435, 225), (475, 300), (520, 470), (475, 490), (430, 360), (430, 675), (290, 675), (290, 360), (245, 490), (200, 470), (245, 300)]
        draw.polygon([(x + 12, y + 18) for x, y in pts], fill=shadow)
        draw.polygon(pts, fill=color, outline=edge, width=5)
        draw.line((360, 260, 360, 665), fill=edge, width=7)
        draw.line((300, 455, 342, 455), fill=accent, width=7)
        draw.line((378, 455, 420, 455), fill=accent, width=7)
    elif category == "shoes":
        y = 470
        draw.rounded_rectangle((190, y, 510, y + 120), radius=45, fill=shadow)
        draw.rounded_rectangle((175, y - 18, 495, y + 95), radius=42, fill=color, outline=edge, width=5)
        draw.polygon([(440, y - 18), (525, y + 30), (510, y + 75), (460, y + 65)], fill=color, outline=edge)
        for x in range(250, 390, 35):
            draw.line((x, y + 20, x + 25, y + 45), fill=accent, width=5)
    else:  # accessories
        if variant % 2 == 0:
            draw.rounded_rectangle((230, 330, 490, 600), radius=28, fill=shadow)
            draw.rounded_rectangle((215, 312, 475, 580), radius=28, fill=color, outline=edge, width=5)
            draw.arc((265, 225, 425, 405), 180, 360, fill=edge, width=18)
            draw.rectangle((245, 420, 445, 455), fill=accent)
        else:
            draw.ellipse((245, 280, 475, 510), outline=color, width=32)
            draw.ellipse((300, 335, 420, 455), outline=accent, width=13)
            draw.ellipse((337, 372, 383, 418), fill=color, outline=edge, width=4)


def _render_image(item: GarmentSeed, variant: int) -> bytes:
    """Create a local synthetic product photo as JPEG, avoiding external dependencies."""
    base = _safe_color(item.color)
    bg = _lighten(base, 0.82)
    image = Image.new("RGB", (720, 900), bg)
    draw = ImageDraw.Draw(image, "RGBA")

    # Add subtle deterministic paper/fabric texture.
    texture_rng = random.Random(int(hashlib.sha256(item.name.encode()).hexdigest()[:8], 16))
    for _ in range(1400):
        x = texture_rng.randrange(720)
        y = texture_rng.randrange(900)
        shade = texture_rng.randrange(225, 250)
        draw.point((x, y), fill=(shade, shade, shade, 18))

    # Soft floor shadow.
    shadow_layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow_layer)
    sd.ellipse((175, 620, 545, 735), fill=(0, 0, 0, 45))
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(24))
    image = Image.alpha_composite(image.convert("RGBA"), shadow_layer).convert("RGB")
    draw = ImageDraw.Draw(image, "RGBA")

    _draw_garment(draw, item.category, base, variant)

    # Tiny catalog label to make images visually distinguishable in the closet grid.
    draw.rounded_rectangle((34, 770, 686, 856), radius=18, fill=(255, 255, 255, 215))
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 26)
        small = ImageFont.truetype("DejaVuSans.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
        small = font
    draw.text((58, 790), item.name, fill=(32, 33, 36), font=font)
    draw.text((58, 825), f"{item.category} · {item.seasonality} · {item.color}", fill=(85, 87, 92), font=small)

    out = BytesIO()
    image.save(out, format="JPEG", quality=88, optimize=True)
    return out.getvalue()


def _normal_wear_dates(item: GarmentSeed, created_at: datetime, index: int) -> list[datetime]:
    if item.wears <= 0 or item.last_worn_days_ago is None:
        return []

    last = NOW - timedelta(days=item.last_worn_days_ago)
    earliest = max(created_at + timedelta(days=3), NOW - timedelta(days=365))
    if last < earliest:
        earliest = max(created_at + timedelta(days=1), last - timedelta(days=max(30, item.wears * 14)))

    if item.wears == 1:
        return [last]

    span = max(1.0, (last - earliest).total_seconds())
    dates: list[datetime] = []
    local_rng = random.Random(1000 + index)
    power = {"heavy": 0.72, "regular": 0.9, "occasional": 1.08, "dormant": 1.0}.get(item.pattern, 1.0)
    for n in range(item.wears):
        ratio = n / (item.wears - 1)
        curved = math.pow(ratio, power)
        dt = earliest + timedelta(seconds=span * curved)
        # Small repeatable jitter while preserving the final explicit last-worn date.
        if n != item.wears - 1:
            dt += timedelta(hours=local_rng.randrange(0, 18))
        dates.append(min(dt, last))
    dates[-1] = last
    return sorted(dates)


def _remodel_wear_dates(kind: str, remodeled_at: datetime) -> list[datetime]:
    if kind == "remodel_success":
        before_offsets = (78, 31)
        after_offsets = (3, 10, 18, 27, 36, 45, 54, 63, 72, 80, 87, 89)
    else:
        before_offsets = (84, 72, 59, 46, 35, 24, 14, 5)
        after_offsets = (24, 76)
    before = [remodeled_at - timedelta(days=d) for d in before_offsets]
    after = [remodeled_at + timedelta(days=d) for d in after_offsets]
    return before + after


async def _upload_demo_image(item: GarmentSeed, user_id: UUID, item_id: UUID, index: int) -> MediaAsset:
    data = _render_image(item, index)
    key = f"users/{user_id}/demo/{item_id}.jpg"
    storage().upload(key, data, "image/jpeg")
    return MediaAsset(
        user_id=user_id,
        item_id=item_id,
        object_key=key,
        thumbnail_key=None,
        content_type="image/jpeg",
        size_bytes=len(data),
        status="ready",
    )


async def seed(subject: str, reset: bool) -> None:
    settings = get_settings()
    if settings.environment == "production":
        raise RuntimeError("Refusing to seed demo data in production")

    async with SessionLocal() as db:
        existing = await db.scalar(select(User).where(User.oidc_subject == subject))
        if existing and not reset:
            existing_count = len(
                list(
                    (
                        await db.scalars(
                            select(ClothingItem).where(ClothingItem.user_id == existing.id)
                        )
                    ).all()
                )
            )
            if existing_count:
                raise RuntimeError(
                    f"Development user '{subject}' already has {existing_count} items. "
                    "Run again with --reset to replace only that user's demo data."
                )

        if existing and reset:
            await db.execute(delete(User).where(User.id == existing.id))
            await db.commit()

        user = User(oidc_subject=subject, email=f"{subject}@local.invalid")
        db.add(user)
        await db.flush()

        item_map: dict[str, ClothingItem] = {}
        all_items = list(GARMENTS) + [REMODEL_SUCCESS, REMODEL_FAILURE]
        wear_total = 0

        for index, seed_item in enumerate(all_items):
            created_at = NOW - timedelta(days=seed_item.purchased_days_ago)
            item = ClothingItem(
                user_id=user.id,
                name=seed_item.name,
                category=seed_item.category,
                color=seed_item.color,
                purchase_price=Decimal(seed_item.price),
                purchase_date=date.today() - timedelta(days=seed_item.purchased_days_ago),
                seasonality=seed_item.seasonality,
                notes=seed_item.notes or f"Development demo garment: {seed_item.pattern.replace('_', ' ')} usage profile.",
                is_archived=False,
                created_at=created_at,
            )
            db.add(item)
            await db.flush()
            item_map[seed_item.name] = item

            db.add(await _upload_demo_image(seed_item, user.id, item.id, index))

            if seed_item.sentimental or seed_item.seasonal_exempt:
                db.add(
                    ItemPreference(
                        user_id=user.id,
                        item_id=item.id,
                        sentimental=seed_item.sentimental,
                        seasonal_exempt=seed_item.seasonal_exempt,
                        notes=(
                            "Demo exemption: sentimental item."
                            if seed_item.sentimental
                            else "Demo exemption: seasonal item currently excluded from underuse review."
                        ),
                    )
                )

            if seed_item.pattern.startswith("remodel_"):
                continue

            for wear_index, worn_at in enumerate(_normal_wear_dates(seed_item, created_at, index)):
                db.add(
                    WearEvent(
                        user_id=user.id,
                        item_id=item.id,
                        worn_at=worn_at,
                        idempotency_key=f"demo-{item.id}-{wear_index}",
                        source="demo_seed",
                        created_at=worn_at,
                    )
                )
                wear_total += 1

        # Seed two complete remodel stories with known before/after behavior.
        remodeled_at = NOW - timedelta(days=120)
        for seed_item, successful in ((REMODEL_SUCCESS, True), (REMODEL_FAILURE, False)):
            item = item_map[seed_item.name]
            recommendation = Recommendation(
                user_id=user.id,
                item_id=item.id,
                decision="reinvent",
                reason="Demo AI intervention used to measure post-remodel behavior.",
                target_style="streetwear" if successful else "minimalist",
                provider="demo-seed",
                model_id="mock-vision",
                prompt_version="reinvent-v1",
                structured_response={
                    "garment_summary": f"Demo analysis for {seed_item.name}.",
                    "recommendations": [
                        {
                            "difficulty": "no_sewing",
                            "title": "Restyle with removable details",
                            "instructions": ["Change proportion with styling.", "Add removable accents."],
                            "materials": ["pins", "belt"],
                            "why_it_works": "Creates a visibly different look without discarding the garment.",
                        },
                        {
                            "difficulty": "beginner_diy",
                            "title": "Add contrast details",
                            "instructions": ["Plan placement.", "Hand stitch reusable trim."],
                            "materials": ["trim", "needle", "thread"],
                            "why_it_works": "Adds a new visual focal point at low cost.",
                        },
                        {
                            "difficulty": "major_alteration",
                            "title": "Change the silhouette",
                            "instructions": ["Mark the new shape.", "Alter and finish seams."],
                            "materials": ["fabric scissors", "sewing machine"],
                            "why_it_works": "Changes proportion enough to create a distinct wardrobe role.",
                        },
                    ],
                },
                status="completed",
                latency_ms=12,
                user_outcome="remodeled",
                completed_at=remodeled_at - timedelta(days=2),
                created_at=remodeled_at - timedelta(days=2),
            )
            db.add(recommendation)
            await db.flush()
            db.add(
                RemodelEvent(
                    user_id=user.id,
                    item_id=item.id,
                    recommendation_id=recommendation.id,
                    remodeled_at=remodeled_at,
                    notes=(
                        "Demo success case: subsequent wear frequency increased."
                        if successful
                        else "Demo comparison case: subsequent wear frequency decreased."
                    ),
                    created_at=remodeled_at,
                )
            )
            for wear_index, worn_at in enumerate(_remodel_wear_dates(seed_item.pattern, remodeled_at)):
                db.add(
                    WearEvent(
                        user_id=user.id,
                        item_id=item.id,
                        worn_at=worn_at,
                        idempotency_key=f"demo-{item.id}-remodel-{wear_index}",
                        source="demo_seed",
                        created_at=worn_at,
                    )
                )
                wear_total += 1

        await db.commit()

    reinvention_candidates = sum(
        1
        for item in GARMENTS
        if not item.sentimental
        and not item.seasonal_exempt
        and item.last_worn_days_ago is not None
        and 60 <= item.last_worn_days_ago < 90
    )
    donation_candidates = sum(
        1
        for item in GARMENTS
        if not item.sentimental
        and not item.seasonal_exempt
        and (
            item.last_worn_days_ago >= 90
            if item.last_worn_days_ago is not None
            else item.purchased_days_ago >= 90
        )
    )
    never_worn = sum(1 for item in GARMENTS if item.wears == 0)
    exemptions = sum(1 for item in GARMENTS if item.sentimental or item.seasonal_exempt)

    print("Demo wardrobe seeded successfully.")
    print(f"User: {subject}")
    print(f"Garments: {len(all_items)}")
    print(f"Wear events: {wear_total}")
    print(f"60-89 day Reinvent candidates: {reinvention_candidates}")
    print(f"90+ day Donate/Reinvent candidates: {donation_candidates}")
    print(f"Never-worn items: {never_worn}")
    print(f"Seasonal/sentimental exemptions: {exemptions}")
    print("Remodel outcomes: 1 successful case + 1 unsuccessful comparison case")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed the local wardrobe demo user.")
    parser.add_argument("--user", default="demo", help="Development OIDC subject (default: demo)")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete and replace only this development user's existing data.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    asyncio.run(seed(args.user, args.reset))
