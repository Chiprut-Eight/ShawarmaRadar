import React, { useMemo } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ChevronDown } from 'lucide-react';
import { getAllRankedRestaurants } from '../services/firebase';
import { getIndexedCities } from '../utils/cities';
import { SHAWARMA_FAQ_EN, SHAWARMA_FAQ_HE } from '../utils/shawarmaFaq';
import './SeoFooterSection.css';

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
