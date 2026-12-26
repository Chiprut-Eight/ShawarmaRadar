from datetime import datetime, timezone
from typing import Optional
import math
import re

# Comprehensive Israeli Shawarma Slang & Food Review Lexicon
POSITIVE_KEYWORDS = {
    "אש": 1.0, "פצצה": 1.0, "נדיר": 1.0, "נדירה": 1.0, "נדירים": 1.0,
    "עסיסי": 0.9, "עסיסית": 0.9, "מושלם": 0.9, "מושלמת": 0.9,
    "טעים": 0.8, "טעימה": 0.8, "טעימות": 0.8, "טעימים": 0.8, "טעים רצח": 1.0,
    "בשר איכותי": 0.9, "לאפה חמה": 0.8, "לאפות טריות": 0.8,
    "טרי": 0.8, "טריה": 0.8, "טרייה": 0.8, "טריים": 0.8,
    "מפנק": 0.9, "מפנקת": 0.9, "מפנקים": 0.9, "פינוק": 0.85, "פינקו": 0.9,
    "שירות מעולה": 0.9, "שירות עשר": 1.0, "אדיב": 0.8, "אדיבים": 0.8,
    "הכי טוב": 1.0, "הכי טובה": 1.0, "הכי טעים": 1.0, "הכי טעימה": 1.0,
    "מעולה": 0.85, "מעולים": 0.85, "מצוין": 0.85, "מצויין": 0.85, "מצוינת": 0.85,
    "מדהים": 0.9, "מדהימה": 0.9, "אלוף": 0.9, "אלופים": 0.9,
    "שווה": 0.7, "ממליץ בחום": 0.9, "מומלץ מאוד": 0.9, "מומלץ": 0.8,
    "תענוג": 0.85, "רמה גבוהה": 0.9, "ליגה": 0.9, "הצגה": 0.9, "טופ": 0.9,
    "שפע": 0.8, "בשפע": 0.85, "חם וטרי": 0.9, "אהבתי": 0.8,
    "נקי": 0.75, "נקיה": 0.75, "נקייה": 0.75, "מסודר": 0.65, "חוויה": 0.7
}

NEGATIVE_KEYWORDS = {
    "יבש": -0.8, "יבשה": -0.8, "קר": -0.7, "קרה": -0.7, "קמצנים": -0.9, "קמצן": -0.9,
    "קלקול קיבה": -1.0, "על הפנים": -1.0, "יקר": -0.6, "יקר מדי": -0.8,
    "מגעיל": -1.0, "מגעילה": -1.0, "אכזבה": -0.85, "מאכזב": -0.85, "מאכזבת": -0.85,
    "בשר לא עשוי": -0.9, "בשר לא מבושל": -0.9, "בשר קשה": -0.8, "גומי": -0.8,
    "מלוכלך": -0.9, "מזעזע": -1.0, "מזעזעת": -1.0, "גרוע": -0.9, "גרועה": -0.9, "נורא": -1.0,
    "לא להתקרב": -1.0, "לא ממליץ": -0.9, "לא אהבתי": -0.8, "סירחון": -1.0,
    "חמוץ": -0.8, "מקולקל": -1.0, "חשוד": -0.85, "שרוף": -0.8,
    "שמן מדי": -0.7, "איטי": -0.6, "שירות גרוע": -0.9, "לא שווה": -0.8, "חלש": -0.7,
    "עלוב": -0.9, "פח": -1.0, "בזיון": -1.0, "ביזיון": -1.0, "גועל נפש": -1.0,
    "מתחת לכל ביקורת": -1.0, "לא טרי": -0.9
}

NEGATION_WORDS = {"לא", "אין", "בלי", "אל", "אינו", "אינה", "אינם", "אינן", "שום"}
CLAUSE_BREAK_WORDS = {"אבל", "אך", "למרות", "חוץ", "אלא"}


def _is_negated(words: list[str], idx: int, window: int = 3) -> bool:
    """Checks up to `window` words backward within the same clause for an unconsumed negation word."""
    start = max(0, idx - window)
    for j in range(idx - 1, start - 1, -1):
        w = words[j]
        if w in CLAUSE_BREAK_WORDS:
            return False
        if w in NEGATION_WORDS:
            return True
        # Stop if an earlier word already carried a sentiment polarity (prevents "לא יקר והבשר טרי" from negating "טרי")
        if w in POSITIVE_KEYWORDS or w in NEGATIVE_KEYWORDS:
            return False
    return False


class RankingEngine:
    def __init__(self):
        pass

    def analyze_sentiment(self, text: str, star_rating: Optional[float] = None) -> float:
        """
        Analyzes real review text with Israeli shawarma lexicon & clause-aware negation handling,
        and blends with the reviewer's explicit star rating (1..5) when provided on that review.
        Returns a score between -1.0 (very negative) and 1.0 (very positive).
        """
        text_sentiment: Optional[float] = None
        if text:
            normalized = text.lower()
            score = 0.0
            matches = 0
            clauses = re.split(r"[.,!?;:\n]+", normalized)

            for clause in clauses:
                words = re.findall(r"[\w'-]+", clause)
                skip_next = False
                for i, word in enumerate(words):
                    if skip_next:
                        skip_next = False
                        continue

                    if i < len(words) - 1:
                        bigram = f"{word} {words[i + 1]}"
                        if bigram in POSITIVE_KEYWORDS:
                            negated = word not in NEGATION_WORDS and _is_negated(words, i)
                            val = -POSITIVE_KEYWORDS[bigram] if negated else POSITIVE_KEYWORDS[bigram]
                            score += val
                            matches += 1
                            skip_next = True
                            continue
                        if bigram in NEGATIVE_KEYWORDS:
                            negated = word not in NEGATION_WORDS and _is_negated(words, i)
                            val = 0.5 if negated else NEGATIVE_KEYWORDS[bigram]
                            score += val
                            matches += 1
                            skip_next = True
                            continue

                    if word in POSITIVE_KEYWORDS:
                        negated = _is_negated(words, i)
                        val = -0.7 if negated else POSITIVE_KEYWORDS[word]
                        score += val
                        matches += 1
                    elif word in NEGATIVE_KEYWORDS:
                        negated = _is_negated(words, i)
                        val = 0.5 if negated else NEGATIVE_KEYWORDS[word]
                        score += val
                        matches += 1

            if matches > 0:
                text_sentiment = max(-1.0, min(1.0, score / matches))

        star_sentiment: Optional[float] = None
        if star_rating is not None and 1.0 <= float(star_rating) <= 5.0:
            star_sentiment = max(-1.0, min(1.0, (float(star_rating) - 3.0) / 2.0))

        if text_sentiment is not None and star_sentiment is not None:
            return round(0.6 * text_sentiment + 0.4 * star_sentiment, 3)
        if text_sentiment is not None:
            return round(text_sentiment, 3)
        if star_sentiment is not None:
            return round(star_sentiment, 3)
        return 0.0

    def calculate_recency_weight(self, published_at: Optional[datetime]) -> float:
        """
        Calculates a weight multiplier based on review recency.
        Reviews from the last 24 hours receive up to 3x weight.
        """
        if not published_at:
            return 1.0

        now = datetime.now(timezone.utc)
        if published_at.tzinfo is None:
            published_at = published_at.replace(tzinfo=timezone.utc)

        age_hours = max(0.0, (now - published_at).total_seconds() / 3600)

        if age_hours <= 24:
            weight = 3.0 - (2.0 * (age_hours / 24.0))
            return max(1.0, weight)

        # Smooth decay down to 0.25 over 365 days (8760 hours) so real Google reviews keep fair weight
        decay_factor = math.exp(-(age_hours - 24) / 8760)
        return max(0.25, decay_factor)

    def calculate_social_buzz_score(
        self,
        social_buzz: Optional[dict],
        platform_score: float,
    ) -> float:
        """
        Calculates a calibrated 0-100 social buzz score using Bayesian shrinkage
        toward a platform-calibrated prior so venues without network buzz are not penalized.
        """
        prior = 0.55 * platform_score + 0.45 * 78.0
        if not social_buzz or not isinstance(social_buzz, dict):
            return prior

        distinct_posts = int(social_buzz.get("distinct_posts") or 0)
        if distinct_posts <= 0:
            return prior

        capped_pos = float(social_buzz.get("capped_pos") or 0.0)
        capped_neg = float(social_buzz.get("capped_neg") or 0.0)
        rec_pos = float(social_buzz.get("rec_pos") or 0.0)
        old_pos = float(social_buzz.get("old_pos") or 0.0)
        rec_neg = float(social_buzz.get("rec_neg") or 0.0)
        old_neg = float(social_buzz.get("old_neg") or 0.0)
        distinct_pos_posts = float(social_buzz.get("distinct_pos_posts") or 0.0)
        top3_share = float(social_buzz.get("top3_share") or 0.0)

        tot_p = rec_pos + old_pos
        rec_p_mult = (rec_pos + 0.5 * old_pos) / tot_p if tot_p > 0 else 0.75
        tot_n = rec_neg + old_neg
        rec_n_mult = (rec_neg + 0.5 * old_neg) / tot_n if tot_n > 0 else 0.75

        pos_w = capped_pos * rec_p_mult
        neg_w = capped_neg * rec_n_mult
        eff_distinct_pos_posts = distinct_pos_posts

        # Anti-spam concentration damping
        if top3_share > 0.65 and distinct_pos_posts <= 5:
            pos_w *= 0.7
            eff_distinct_pos_posts *= 0.7

        pos_ratio = (pos_w + 1.0) / (pos_w + neg_w + 1.5)
        if pos_ratio >= 0.80:
            ratio_score = 79.0 + ((pos_ratio - 0.80) / 0.20) * 14.0
        else:
            ratio_score = max(35.0, 79.0 - ((0.80 - pos_ratio) / 0.80) * 55.0)

        buzz_bonus = (
            7.0 * min(1.0, math.log1p(eff_distinct_pos_posts) / math.log1p(60))
            if pos_ratio >= 0.80
            else 0.0
        )
        observed_score = min(100.0, ratio_score + buzz_bonus)

        evidence_weight = distinct_posts / (distinct_posts + 8.0)
        return (1.0 - evidence_weight) * prior + evidence_weight * observed_score

    def calculate_final_radar_score(
        self,
        google_rating: float,
        google_ratings_total: int,
        recent_reviews: list,
        wolt_rating: float = 0.0,
        tenbis_rating: float = 0.0,
        social_volume: int = 0,
        social_buzz: Optional[dict] = None,
    ) -> float:
        """
        Calculates the Final Radar Score (0-100%):
        - 60% Platform Quality Score:
          - 24% Official Google rating (Bayesian anchored by total review count)
          - 18% Wolt delivery rating (regression-calibrated fallback if absent)
          - 9% 10Bis customer review rating (regression-calibrated fallback if absent)
          - 9% Bayesian-smoothed review sentiment (real Google + 10Bis customer reviews)
        - 40% Calibrated Network/Community Buzz Score (Bayesian shrinkage to calibrated prior)
        """
        if not google_rating:
            google_rating = 3.5
        if not google_ratings_total:
            google_ratings_total = 0

        confidence_threshold = 40
        global_avg_rating = 3.5

        bayesian_rating = (
            (google_ratings_total / (google_ratings_total + confidence_threshold)) * google_rating
        ) + (
            (confidence_threshold / (google_ratings_total + confidence_threshold)) * global_avg_rating
        )
        google_score = (bayesian_rating / 5.0) * 40.0
        calibrated_fallback_5 = 0.55 * bayesian_rating + 0.45 * 4.15

        if wolt_rating and wolt_rating > 0:
            wolt_score = (wolt_rating / 10.0) * 30.0
        else:
            wolt_score = (calibrated_fallback_5 / 5.0) * 30.0

        if tenbis_rating and tenbis_rating > 0:
            tenbis_score = (tenbis_rating / 5.0) * 15.0
        else:
            tenbis_score = (calibrated_fallback_5 / 5.0) * 15.0

        sentiment_points = 7.5
        if recent_reviews:
            total_weight = 0.0
            weighted_sentiment = 0.0
            for r in recent_reviews:
                published_at = getattr(r, "published_at", None)
                live_weight = self.calculate_recency_weight(published_at) if published_at else 1.0
                total_weight += live_weight
                sentiment_score = float(getattr(r, "sentiment_score", 0.0) or 0.0)
                weighted_sentiment += sentiment_score * live_weight

            if total_weight > 0:
                prior_weight = 4.0
                smoothed_sentiment = weighted_sentiment / (total_weight + prior_weight)
                sentiment_points = ((smoothed_sentiment + 1.0) / 2.0) * 15.0

        platform_score = google_score + wolt_score + tenbis_score + sentiment_points
        buzz_score = self.calculate_social_buzz_score(social_buzz, platform_score)
        final_score = 0.60 * platform_score + 0.40 * buzz_score
        return round(min(100.0, max(0.0, final_score)), 1)

    def calculate_net_sentiment_score(self, reviews: list) -> float:
        if not reviews:
            return 50.0

        total_weight = 0.0
        weighted_score = 0.0

        for review in reviews:
            weight = float(getattr(review, "weight", 1.0) or 1.0)
            sentiment = float(getattr(review, "sentiment_score", 0.0) or 0.0)
            total_weight += weight
            weighted_score += sentiment * weight

        if total_weight == 0:
            return 50.0

        normalized_average = weighted_score / total_weight
        return round(((normalized_average + 1) / 2) * 100, 1)
