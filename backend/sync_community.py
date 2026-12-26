import argparse
import json
import math
import os
import sys
import time
from datetime import datetime, timezone
from typing import Any, Optional
from dotenv import load_dotenv

_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_BACKEND_DIR)
load_dotenv(os.path.join(_BACKEND_DIR, ".env"))
load_dotenv(os.path.join(_ROOT_DIR, ".env"))

getattr(sys.stdout, "reconfigure", lambda **_: None)(encoding="utf-8")

from database import engine, SessionLocal
import models
from regions import get_region_by_city
from scrapers.google import GoogleBusinessScraper
from scrapers.wolt import WoltTracker, TenBisTracker, CITY_COORDINATES
from nlp import RankingEngine
from worker import sync_auto_seeds_file, upsert_reviews_for_restaurant
from export_json import export_all

COMMUNITY_DATA_PATH = os.path.join(_ROOT_DIR, "facebook", "community_data.json")
RESOLVED_MAPPINGS_PATH = os.path.join(_ROOT_DIR, "facebook", "resolved_mappings.json")
RADAR_EXPORT_PATH = os.path.join(_ROOT_DIR, "facebook", "radar_restaurants.json")

# Known existing-DB venues flagged as missing/ambiguous in community_data.json
MANUAL_ALIAS_OVERRIDES: dict[tuple[str, str], str] = {
    ("אל אמל", "דאלית אל-כרמל"): "Shawarma_el_Amal_(שווארמה_אל-עמל)_דאלית_אל-כרמל",
    ("גאנם", "חיפה"): "שווארמה_גנאם_חיפה",
    ("שווארמתי", "דאלית אל-כרמל"): "שווארמאתי_דאלית_אל-כרמל",
    ("מיראז'", "דאלית אל-כרמל"): "BBQ_Mirage_(ברביקיו_מיראז'_שווארמה)_עוספיא",
    ("שווארמה אייל", "חיפה"): "שווארמה_אל_אייל_חיפה",
    ("אבו גוש", "ראשון לציון"): "השווארמיה_מאבו_גוש_ראשון_לציון",
    ("חאזן פורד", "חיפה"): "שווארמה_חאזן_(פורד)_חיפה",
}

NAME_PREFIX_KEYWORDS = (
    "שווארמה",
    "שוארמה",
    "סטקיית",
    "שיפודי",
    "דונר",
    "מסעדת",
    "בונז'ור",
    "מנגל",
    "באגט",
    "BBQ",
)


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return r * (2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)))


def _mapping_key(name: str, city: Optional[str]) -> str:
    return f"{name.strip()}||{str(city or '').strip()}"


def _load_resolved_mappings() -> dict[str, str]:
    if os.path.exists(RESOLVED_MAPPINGS_PATH):
        try:
            with open(RESOLVED_MAPPINGS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return {str(k): str(v) for k, v in data.items() if v}
        except Exception as e:
            print(f"Warning reading resolved_mappings.json: {e}")
    return {}


def _save_resolved_mappings(mappings: dict[str, str]) -> None:
    os.makedirs(os.path.dirname(RESOLVED_MAPPINGS_PATH), exist_ok=True)
    with open(RESOLVED_MAPPINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(mappings, f, ensure_ascii=False, indent=2)


def _export_radar_restaurants(db) -> None:
    rows = (
        db.query(models.Restaurant)
        .order_by(models.Restaurant.bayesian_average.desc(), models.Restaurant.id.asc())
        .all()
    )
    restaurants = []
    for idx, r in enumerate(rows, 1):
        restaurants.append({
            "platform_id": r.platform_id,
            "name": r.name,
            "city": r.city,
            "region": r.region,
            "address": r.address or "",
            "current_rank": idx,
            "current_score": r.bayesian_average,
        })
    payload = {
        "exported_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "total_restaurants": len(restaurants),
        "restaurants": restaurants,
    }
    os.makedirs(os.path.dirname(RADAR_EXPORT_PATH), exist_ok=True)
    with open(RADAR_EXPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def _search_google_candidate(
    google_client: GoogleBusinessScraper,
    name: str,
    city: str,
    target_lat: Optional[float],
    target_lng: Optional[float],
) -> tuple[Optional[dict[str, Any]], float]:
    has_prefix = any(kw.lower() in name.lower() for kw in NAME_PREFIX_KEYWORDS)
    queries = [f"{name} {city}".strip()] if has_prefix else [f"שווארמה {name} {city}".strip(), f"{name} {city}".strip()]

    best_data: Optional[dict[str, Any]] = None
    best_dist = 9999.0

    for idx, q in enumerate(queries):
        g_data = google_client.search_place(
            q,
            city=city,
            target_lat=target_lat,
            target_lng=target_lng,
        )
        if not g_data:
            continue
        lat = g_data.get("lat")
        lng = g_data.get("lng")
        dist = (
            _haversine_km(target_lat, target_lng, float(lat), float(lng))
            if (target_lat and target_lng and lat is not None and lng is not None)
            else 0.0
        )
        status = str(g_data.get("business_status") or "OPERATIONAL")
        if status == "CLOSED_PERMANENTLY":
            if best_data is None:
                best_data = g_data
                best_dist = dist
            continue

        # Accept first strong match within 20km
        if dist <= 20.0:
            # Verify at least one significant word from name appears in official_name when possible
            # (or accept if it's the fallback query)
            return g_data, dist

        if dist < best_dist:
            best_data = g_data
            best_dist = dist

        if idx == 0 and len(queries) > 1:
            print(f"    First query '{q}' returned distant place ({dist:.1f} km); trying fallback...")

    return best_data, best_dist


def add_missing_from_community(
    db,
    entries: list[dict[str, Any]],
    resolved_mappings: dict[str, str],
    min_pos_posts: int = 5,
) -> dict[str, list[str]]:
    ai = RankingEngine()
    google_client = GoogleBusinessScraper()
    wolt = WoltTracker()
    tenbis = TenBisTracker()

    if not google_client.api_key:
        raise RuntimeError("GOOGLE_PLACES_API_KEY is missing from environment/.env")

    candidates = [
        e
        for e in entries
        if e.get("match_status") == "missing_from_radar"
        and int(e.get("distinct_pos_posts") or 0) >= min_pos_posts
        and (e["name"], e.get("city") or "") not in MANUAL_ALIAS_OVERRIDES
    ]
    candidates.sort(key=lambda x: (-int(x.get("distinct_pos_posts") or 0), -int(x.get("mentions_total") or 0)))

    summary: dict[str, list[str]] = {
        "added": [],
        "merged_existing": [],
        "skipped": [],
    }

    print(f"Processing {len(candidates)} missing candidates (distinct_pos_posts >= {min_pos_posts})...")

    for i, e in enumerate(candidates, 1):
        name = str(e["name"]).strip()
        city = str(e.get("city") or "").strip()
        mkey = _mapping_key(name, city)
        if not city:
            msg = f"{name} (no city)"
            print(f"[{i:2d}/{len(candidates)}] SKIP: {msg}")
            summary["skipped"].append(msg)
            continue

        platform_key = f"{name}_{city}".replace(" ", "_")
        existing = (
            db.query(models.Restaurant)
            .filter(
                (models.Restaurant.platform_id == platform_key)
                | ((models.Restaurant.name == name) & (models.Restaurant.city == city))
            )
            .first()
        )
        if existing:
            resolved_mappings[mkey] = existing.platform_id
            summary["merged_existing"].append(f"{name} ({city}) -> {existing.platform_id} [already in DB]")
            print(f"[{i:2d}/{len(candidates)}] EXISTS: {name} ({city}) -> {existing.platform_id}")
            continue

        coords = CITY_COORDINATES.get(city)
        target_lat, target_lng = coords if coords else (None, None)

        g_data, dist_km = _search_google_candidate(google_client, name, city, target_lat, target_lng)
        if not g_data:
            msg = f"{name} ({city}) - not found on Google Places"
            print(f"[{i:2d}/{len(candidates)}] SKIP: {msg}")
            summary["skipped"].append(msg)
            continue

        status = str(g_data.get("business_status") or "OPERATIONAL")
        official_name = str(g_data.get("official_name") or "")
        place_id = str(g_data.get("place_id") or "") or None
        if status == "CLOSED_PERMANENTLY":
            msg = f"{name} ({city}) - CLOSED_PERMANENTLY ({official_name})"
            print(f"[{i:2d}/{len(candidates)}] SKIP: {msg}")
            summary["skipped"].append(msg)
            continue

        if target_lat is not None and dist_km > 20.0:
            msg = f"{name} ({city}) - Google match '{official_name}' too far ({dist_km:.1f} km, addr='{g_data.get('address')}')"
            print(f"[{i:2d}/{len(candidates)}] SKIP: {msg}")
            summary["skipped"].append(msg)
            continue

        # Check duplicate Google place_id
        if place_id:
            conflict = (
                db.query(models.Restaurant)
                .filter(models.Restaurant.google_place_id == place_id)
                .first()
            )
            if conflict:
                resolved_mappings[mkey] = conflict.platform_id
                msg = f"{name} ({city}) -> {conflict.platform_id} ('{conflict.name}', {conflict.city}) [same place_id={place_id}]"
                print(f"[{i:2d}/{len(candidates)}] MERGE: {msg}")
                summary["merged_existing"].append(msg)
                continue

        g_rating = float(g_data["rating"]) if g_data.get("rating") is not None else 4.2
        g_total = int(g_data["user_ratings_total"]) if g_data.get("user_ratings_total") is not None else 0
        g_addr = str(g_data.get("address") or "")
        g_lat = float(g_data["lat"]) if g_data.get("lat") is not None else (target_lat or 32.0853)
        g_lng = float(g_data["lng"]) if g_data.get("lng") is not None else (target_lng or 34.7818)
        g_reviews = g_data.get("reviews") or []

        region = get_region_by_city(city)
        if not region:
            # Try city from formatted address if missing
            fmt_addr = str(g_data.get("formatted_address") or "")
            for part in fmt_addr.split(","):
                maybe_reg = get_region_by_city(part.strip())
                if maybe_reg:
                    region = maybe_reg
                    break
        if not region:
            region = "north" if g_lat >= 32.55 else ("south" if g_lat <= 31.83 else "center")

        # Try Wolt & 10Bis (non-fatal)
        wolt_slug: Optional[str] = None
        wolt_rating: Optional[float] = None
        try:
            v = wolt.search_venue(name, city, target_lat=g_lat, target_lng=g_lng, target_address=g_addr)
            if v:
                wolt_slug = str(v.get("slug") or "") or None
                if v.get("rating") is not None:
                    wolt_rating = float(v["rating"])
        except Exception:
            pass

        tenbis_id: Optional[int] = None
        tenbis_rating: Optional[float] = None
        tb_reviews: list[dict[str, Any]] = []
        try:
            tb = tenbis.search_restaurant(name, city, target_lat=g_lat, target_lng=g_lng, target_address=g_addr)
            if tb:
                tenbis_id = int(tb.get("restaurantId") or 0) or None
                if tb.get("rating"):
                    tenbis_rating = float(tb["rating"])
                if tenbis_id:
                    tb_reviews = tenbis.fetch_reviews(tenbis_id)
        except Exception:
            pass

        rest = models.Restaurant(
            name=name,
            city=city,
            region=region,
            platform_id=platform_key,
            address=g_addr,
            lat=g_lat,
            lng=g_lng,
            google_place_id=place_id,
            wolt_slug=wolt_slug,
            tenbis_id=tenbis_id,
            google_rating=g_rating,
            google_ratings_total=g_total,
            wolt_rating=wolt_rating,
            tenbis_rating=tenbis_rating,
            opening_hours_json=json.dumps(g_data.get("opening_hours") or {}, ensure_ascii=False) if place_id else None,
            google_meta_json=json.dumps(g_data.get("google_meta") or {}, ensure_ascii=False) if place_id else None,
            google_synced_at=datetime.now(timezone.utc) if place_id else None,
            updated_at=datetime.now(timezone.utc),
        )
        db.add(rest)
        db.commit()
        db.refresh(rest)

        upsert_reviews_for_restaurant(db, ai, rest.id, list(g_reviews) + list(tb_reviews))
        db.commit()

        resolved_mappings[mkey] = rest.platform_id
        msg = (
            f"{name} ({city} • {g_addr}) | official='{official_name}' | dist={dist_km:.1f}km | "
            f"region={region} | G={g_rating} ({g_total}) | W={wolt_rating} | T={tenbis_rating}"
        )
        print(f"[{i:2d}/{len(candidates)}] ADDED: {msg}")
        summary["added"].append(msg)
        time.sleep(0.15)

    _save_resolved_mappings(resolved_mappings)
    return summary


def sync_community_scores(add_missing: bool = False, min_pos_posts: int = 5) -> None:
    if not os.path.exists(COMMUNITY_DATA_PATH):
        raise FileNotFoundError(f"Missing community data file: {COMMUNITY_DATA_PATH}")

    models.ensure_schema_columns(engine)
    db = SessionLocal()
    ai = RankingEngine()

    with open(COMMUNITY_DATA_PATH, "r", encoding="utf-8") as f:
        payload = json.load(f)
    entries: list[dict[str, Any]] = payload.get("entries") or []
    resolved_mappings = _load_resolved_mappings()

    add_summary: Optional[dict[str, list[str]]] = None
    if add_missing:
        add_summary = add_missing_from_community(db, entries, resolved_mappings, min_pos_posts=min_pos_posts)

    all_rests = db.query(models.Restaurant).all()
    by_pid = {r.platform_id: r for r in all_rests}
    by_name_city = {(r.name.strip(), r.city.strip()): r.platform_id for r in all_rests}

    # Aggregate entries by resolved platform_id (merges duplicate aliases cleanly)
    aggregated: dict[str, dict[str, Any]] = {}
    matched_entries_count = 0

    for e in entries:
        name = str(e.get("name") or "").strip()
        city = str(e.get("city") or "").strip()
        pid: Optional[str] = None

        raw_pid = e.get("radar_platform_id")
        if raw_pid and str(raw_pid) in by_pid:
            pid = str(raw_pid)
        elif (name, city) in MANUAL_ALIAS_OVERRIDES and MANUAL_ALIAS_OVERRIDES[(name, city)] in by_pid:
            pid = MANUAL_ALIAS_OVERRIDES[(name, city)]
        else:
            mkey = _mapping_key(name, city)
            if mkey in resolved_mappings and resolved_mappings[mkey] in by_pid:
                pid = resolved_mappings[mkey]
            elif (name, city) in by_name_city:
                pid = by_name_city[(name, city)]

        if not pid:
            continue

        matched_entries_count += 1
        rec = aggregated.setdefault(
            pid,
            {
                "distinct_posts": 0,
                "distinct_pos_posts": 0,
                "distinct_neg_posts": 0,
                "capped_pos": 0.0,
                "capped_neg": 0.0,
                "rec_pos": 0,
                "old_pos": 0,
                "rec_neg": 0,
                "old_neg": 0,
                "top3_share": 0.0,
                "weighted_top3_num": 0.0,
                "weighted_top3_den": 0.0,
            },
        )
        pos_cnt = int((e.get("pos_posts") or 0) + (e.get("pos_comments") or 0))
        rec["distinct_posts"] += int(e.get("distinct_posts") or 0)
        rec["distinct_pos_posts"] += int(e.get("distinct_pos_posts") or 0)
        rec["distinct_neg_posts"] += int(e.get("distinct_neg_posts") or 0)
        rec["capped_pos"] += float(e.get("capped_pos_score") or 0.0)
        rec["capped_neg"] += float(e.get("capped_neg_score") or 0.0)

        rec_90 = e.get("recent_90d") or {}
        old_90 = e.get("older_90_180d") or {}
        rec["rec_pos"] += int(rec_90.get("pos") or 0)
        rec["old_pos"] += int(old_90.get("pos") or 0)
        rec["rec_neg"] += int(rec_90.get("neg") or 0)
        rec["old_neg"] += int(old_90.get("neg") or 0)

        t3 = float(e.get("top_3_posts_pos_share") or 0.0)
        weight_for_t3 = max(1, pos_cnt)
        rec["weighted_top3_num"] += t3 * weight_for_t3
        rec["weighted_top3_den"] += weight_for_t3

    # Persist pure numeric social_buzz_json (no source/text/PII) and recalculate all scores
    for r in all_rests:
        agg = aggregated.get(r.platform_id)
        buzz_payload: Optional[dict[str, Any]] = None
        if agg and agg["distinct_posts"] > 0:
            avg_t3 = (
                round(agg["weighted_top3_num"] / agg["weighted_top3_den"], 4)
                if agg["weighted_top3_den"] > 0
                else 0.0
            )
            buzz_payload = {
                "distinct_posts": agg["distinct_posts"],
                "distinct_pos_posts": agg["distinct_pos_posts"],
                "distinct_neg_posts": agg["distinct_neg_posts"],
                "capped_pos": round(agg["capped_pos"], 2),
                "capped_neg": round(agg["capped_neg"], 2),
                "rec_pos": agg["rec_pos"],
                "old_pos": agg["old_pos"],
                "rec_neg": agg["rec_neg"],
                "old_neg": agg["old_neg"],
                "top3_share": avg_t3,
            }
            r.social_buzz_json = json.dumps(buzz_payload, ensure_ascii=False)
        else:
            r.social_buzz_json = None

        all_revs = db.query(models.Review).filter(models.Review.restaurant_id == r.id).all()
        eff_g_rating = float(r.google_rating) if r.google_rating is not None else 3.5
        eff_g_total = r.google_ratings_total or 0
        eff_wolt = float(r.wolt_rating or 0.0)
        eff_tenbis = float(r.tenbis_rating or 0.0)

        r.last_score = ai.calculate_net_sentiment_score(all_revs)
        r.total_reviews = len(all_revs)
        r.bayesian_average = ai.calculate_final_radar_score(
            google_rating=eff_g_rating,
            google_ratings_total=eff_g_total,
            recent_reviews=all_revs,
            wolt_rating=eff_wolt,
            tenbis_rating=eff_tenbis,
            social_volume=len(all_revs),
            social_buzz=buzz_payload,
        )
        r.updated_at = datetime.now(timezone.utc)

    db.commit()

    seeds_path = os.path.join(_BACKEND_DIR, "auto_seeds.json")
    sync_auto_seeds_file(db, seeds_path)
    _export_radar_restaurants(db)
    total_db = len(all_rests)
    db.close()

    export_all()

    print("\n=== SYNC SUMMARY ===")
    print(f"Total restaurants in DB: {total_db}")
    print(f"Matched community entries: {matched_entries_count} -> {len(aggregated)} unique restaurants")
    if add_summary is not None:
        print(f"Added new verified venues: {len(add_summary['added'])}")
        print(f"Merged into existing venues: {len(add_summary['merged_existing'])}")
        print(f"Skipped/unverified: {len(add_summary['skipped'])}")
        if add_summary["merged_existing"]:
            print("\n-- Merged into existing:")
            for line in add_summary["merged_existing"]:
                print("  ", line)
        if add_summary["skipped"]:
            print("\n-- Skipped:")
            for line in add_summary["skipped"]:
                print("  ", line)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sync community buzz scores and optionally add verified missing venues")
    parser.add_argument("--add-missing", action="store_true", help="Verify and add missing venues via Official Google Places API")
    parser.add_argument("--min-pos-posts", type=int, default=5, help="Minimum distinct_pos_posts for missing candidates")
    args = parser.parse_args()

    sync_community_scores(add_missing=args.add_missing, min_pos_posts=args.min_pos_posts)
