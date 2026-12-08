import React, { useMemo } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ChevronDown } from 'lucide-react';
import { getAllRankedRestaurants } from '../services/firebase';
import { getIndexedCities } from '../utils/cities';
import './SeoFooterSection.css';

export const SHAWARMA_FAQ_HE = [
  {
    question: 'איך ShawarmaRadar מחשב ומדרג את השווארמיות הטובות בישראל?',
    answer:
      'המכ"ם משקלל מדי יום מוניטין ארוך שנים בגוגל (40%), מדדי שביעות רצון ממשלוחים ב-Wolt (30%) וב-10Bis (15%), וניתוח סנטימנט בעברית (NLP) של ביקורות אמת אחרונות (15%), תוך כיול הוגן לשווארמיות מסורתיות שאינן עובדות עם אפליקציות משלוחים.',
  },
  {
    question: 'כל כמה זמן מתעדכן דירוג השווארמה באתר?',
    answer:
      'סריקת הרדאר פועלת מדי לילה באופן אוטונומי, מעדכנת ציונים ומנטרת מקומות שנסגרו, כך שהטבלה הארצית, דירוגי האזורים ודפי הערים משקפים את המצב העדכני ברחוב.',
  },
  {
    question: 'איך מוצאים שווארמה מומלצת קרוב אליי לפי עיר או GPS?',
    answer:
      'ניתן להיכנס לעמוד "קרוב אלי" לפי מיקום GPS מדויק, או לבחור באחד מדפי הערים והאזורים (תל אביב, חיפה, ירושלים, נתניה, פתח תקווה, באר שבע ועוד) ולנווט ישירות ב-Waze או ב-Google Maps.',
  },
  {
    question: 'איך בעל עסק יכול לשתף את הדירוג שלו בלי לחשוף מתחרים?',
    answer:
      'בלחיצה על כל שווארמיה בטבלה או בחיפוש ניתן להעתיק קישור זרקור אישי לעסק (?spot=...) ולהוריד תמונת כבוד ב-HD לסטורי — בחינם לכל עסק המופיע ברדאר.',
  },
];

export const SHAWARMA_FAQ_EN = [
  {
    question: 'How does ShawarmaRadar rank the best shawarma places in Israel?',
    answer:
      'ShawarmaRadar daily combines Bayesian Google reputation (40%), Wolt (30%) and 10Bis (15%) ratings with fair calibration for traditional non-delivery spots, plus live Hebrew NLP sentiment on recent customer reviews (15%).',
  },
  {
    question: 'How often are the shawarma rankings updated?',
    answer:
      'Our autonomous pipeline scans and recalculates rankings every night across 300+ authentic rotating-spit shawarma spots in Israel.',
  },
  {
    question: 'How can I find recommended shawarma near me?',
    answer:
      'Use the Near Me GPS finder or open any city page (Tel Aviv, Haifa, Jerusalem, Netanya, Petah Tikva, Beer Sheva, and more) with direct Waze and Google Maps links.',
  },
  {
    question: 'Can shawarma businesses share their ranking card?',
    answer:
      'Yes — tapping any venue gives a free direct Spotlight link (?spot=...) and an instant HD Story PNG card.',
  },
];

const SeoFooterSection: React.FC = () => {
  const { i18n } = useTranslation();
  const isHe = i18n.language === 'he';

  const cities = useMemo(() => {
    const all = getAllRankedRestaurants();
    return getIndexedCities(all, 3);
  }, []);

  const topCities = cities.slice(0, 10);
  const moreCities = cities.slice(10);
  const faqItems = isHe ? SHAWARMA_FAQ_HE : SHAWARMA_FAQ_EN;

  return (
    <section
      className="seo-footer-section"
      dir={isHe ? 'rtl' : 'ltr'}
      aria-label={isHe ? 'דירוג לפי ערים ושאלות נפוצות' : 'Cities and FAQ'}
    >
      {cities.length > 0 && (
        <div className="seo-cities-bar">
          <span className="seo-cities-label">
            {isHe ? 'שווארמה לפי עיר:' : 'Shawarma by City:'}
          </span>
          <div className="seo-cities-pills">
            {topCities.map((c) => (
              <Link key={c.slug} to={`/city/${c.slug}`} className="seo-city-pill">
                {c.city}
              </Link>
            ))}
          </div>

          {moreCities.length > 0 && (
            <details className="seo-more-cities">
              <summary className="seo-more-cities-summary">
                <span>
                  {isHe ? `עוד ערים (${moreCities.length})` : `More cities (${moreCities.length})`}
                </span>
                <ChevronDown size={13} />
              </summary>
              <div className="seo-cities-pills seo-more-pills">
                {moreCities.map((c) => (
                  <Link key={c.slug} to={`/city/${c.slug}`} className="seo-city-pill">
                    {c.city}
                  </Link>
                ))}
              </div>
            </details>
          )}
        </div>
      )}

      <details className="seo-faq-drawer">
        <summary className="seo-faq-drawer-summary">
          <span>{isHe ? 'שאלות נפוצות על דירוג השווארמה בישראל' : 'Frequently Asked Questions'}</span>
          <ChevronDown size={15} />
        </summary>
        <div className="seo-faq-list">
          {faqItems.map((item, idx) => (
            <details key={idx} className="seo-faq-item">
              <summary className="seo-faq-q">{item.question}</summary>
              <p className="seo-faq-a">{item.answer}</p>
            </details>
          ))}
        </div>
      </details>
    </section>
  );
};

export default SeoFooterSection;
