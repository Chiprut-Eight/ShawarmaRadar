import React, { useState, useEffect, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import './Home.css';
import { Crown, Flame, LocateFixed, Navigation } from 'lucide-react';
import { getNationalRankings, getBundledNationalRankings, type Restaurant } from '../services/firebase';
import {
  buildFaqJsonLd,
  buildRestaurantListJsonLd,
  buildWebsiteJsonLd,
  usePageSeo,
} from '../utils/seo';
import { SHAWARMA_FAQ_EN, SHAWARMA_FAQ_HE } from '../utils/shawarmaFaq';
import NavigationModal from '../components/NavigationModal';
import OpeningHoursLine from '../components/OpeningHoursLine';
import { RateRowChip } from '../components/RateBusinessButton';

const Home: React.FC = () => {
  const { t, i18n } = useTranslation();
  const initial = getBundledNationalRankings();
  const [nationalKing, setNationalKing] = useState<Restaurant | null>(initial.king);
  const [runnersUp, setRunnersUp] = useState<Restaurant[]>(initial.runnersUp);

  // Real-time clock for the header
  const [time, setTime] = useState(new Date());
  const [selectedRestaurant, setSelectedRestaurant] = useState<Restaurant | null>(null);

  const topList = useMemo(
    () => (nationalKing ? [nationalKing, ...runnersUp] : runnersUp),
    [nationalKing, runnersUp]
  );

  usePageSeo({
    title:
      i18n.language === 'he'
        ? 'ShawarmaRadar — מכ"ם השווארמה של ישראל | הדירוג החי'
        : 'ShawarmaRadar - Top Ranked Shawarma Spots in Israel',
    description:
      i18n.language === 'he'
        ? 'איפה אוכלים היום את השווארמה הכי טובה בארץ? היכנסו למכ"ם החי של ישראל — דירוג יומי ואובייקטיבי של השווארמיות המובילות לפי ביקורות אמת, אזור וקרבה אליכם.'
        : 'Craving the best shawarma in Israel? Explore the live daily ranking of top shawarma spots by real reviews, city, region, and GPS near you.',
    path: '/',
    jsonLd: [
      buildWebsiteJsonLd(),
      buildRestaurantListJsonLd({
        name: '10 השווארמיות המובילות בישראל',
        description: 'טבלת הדירוג הארצית של שווארמיות בישראל לפי ShawarmaRadar',
        path: '/',
        restaurants: topList,
      }),
      buildFaqJsonLd(i18n.language === 'he' ? SHAWARMA_FAQ_HE : SHAWARMA_FAQ_EN),
    ],
  });

  useEffect(() => {
    let cancelled = false;

    const fetchData = async () => {
      try {
        const rankData = await getNationalRankings();
        if (!cancelled && rankData.king) {
          setNationalKing(rankData.king);
          setRunnersUp(rankData.runnersUp || []);
        }
      } catch (error) {
        console.error('Failed to fetch rankings:', error);
      }
    };

    void fetchData();
    const dataInterval = setInterval(() => {
      void fetchData();
    }, 60000);
    const clockInterval = setInterval(() => setTime(new Date()), 1000);

    return () => {
      cancelled = true;
      clearInterval(dataInterval);
      clearInterval(clockInterval);
    };
  }, []);

  const formatDate = (date: Date) => {
    return `${date.getDate().toString().padStart(2, '0')}.${(date.getMonth() + 1).toString().padStart(2, '0')}.${date.getFullYear()}`;
  };

  const formatTime = (date: Date) => {
    return date.toTimeString().split(' ')[0];
  };

  return (
    <div className="home-container" dir={i18n.language === 'he' ? 'rtl' : 'ltr'}>
      {/* King Radar Section (Top) */}
      <div className="king-radar-container" style={{ position: 'relative' }}>
        <h2 className="king-radar-title">{t('home_king_title')}</h2>
        <div className="king-radar-time">
          {formatTime(time)} • {formatDate(time)}
        </div>

        {nationalKing ? (
          <div
            className="radar-display clickable-radar"
            onClick={() => setSelectedRestaurant(nationalKing)}
            title={t('click_to_navigate')}
          >
            <div className="radar-sweep"></div>
            <div style={{ zIndex: 3, userSelect: 'none' }}>
              <Crown size={48} color="#facc15" />
            </div>
            <div className="king-radar-name">{nationalKing.name}</div>
            {nationalKing.address && nationalKing.address !== nationalKing.city ? (
              <div className="king-radar-address">
                {nationalKing.city} • {nationalKing.address}
              </div>
            ) : (
              <div className="king-radar-address">{nationalKing.city}</div>
            )}
            <OpeningHoursLine openingHours={nationalKing.opening_hours} variant="radar" />
            <div className="king-radar-score">{nationalKing.bayesian_average.toFixed(1)}%</div>
            <div className="radar-nav-cta" style={{ zIndex: 2 }}>
              <Navigation size={14} />
              <span>{t('click_to_navigate')}</span>
            </div>
            <RateRowChip restaurant={nationalKing} variant="radar" />
          </div>
        ) : (
          <div className="radar-display">
            <div className="radar-sweep"></div>
            <div>{t('no_data')}</div>
          </div>
        )}
      </div>

      {/* Gamification Promo Card */}
      <Link to="/play" className="game-promo-card">
        <div className="game-promo-content">
          <h3 className="game-promo-title">
            <Flame size={19} className="game-promo-title-icon" />
            <span>{t('game_promo_title')}</span>
          </h3>
          <p className="game-promo-desc">{t('game_promo_desc')}</p>
        </div>
        <span className="game-promo-cta">{t('game_promo_cta')}</span>
      </Link>

      {/* Near Me Quick Button */}
      <Link to="/near-me" className="nearme-home-btn">
        <LocateFixed size={17} className="nearme-home-btn-icon" />
        <span>{t('home_nearme_btn')}</span>
      </Link>

      <div className="signals-panel">
        <h2 className="signals-section-title">{t('home_runners_title')}</h2>

        {/* Runners Up Data Signals */}
        {runnersUp.map((place, idx) => (
          <div
            className="signal-card clickable-card"
            key={place.id}
            onClick={() => setSelectedRestaurant(place)}
          >
            <div className="signal-icon-box">#{idx + 2}</div>

            <div className="signal-content">
              <div className="signal-title-row">
                <h3>{place.name}</h3>
                <span className="live-tag hide-mobile">LIVE</span>
              </div>
              <p className="signal-sub">
                {place.city} {place.address && place.address !== place.city ? `• ${place.address}` : ''}
              </p>
              <OpeningHoursLine openingHours={place.opening_hours} variant="card" />
            </div>

            <div className="signal-graph hide-mobile">
              <svg viewBox="0 0 100 30" className="sparkline green">
                <polyline points="0,20 20,20 30,10 40,25 50,15 60,5 70,15 80,10 90,20 100,10" />
              </svg>
            </div>

            <div className="signal-end-col">
              <div className="signal-score">{place.bayesian_average.toFixed(1)}%</div>
              <div className="signal-row-actions">
                <RateRowChip restaurant={place} />
                <span className="nav-chip">
                  <Navigation size={12} />
                  <span>{t('navigate_btn')}</span>
                </span>
              </div>
            </div>
          </div>
        ))}

        {!nationalKing && runnersUp.length === 0 && (
          <div style={{ color: '#888', textAlign: 'center', padding: '2rem' }}>{t('no_data')}</div>
        )}
      </div>

      <NavigationModal
        restaurant={selectedRestaurant}
        onClose={() => setSelectedRestaurant(null)}
      />
    </div>
  );
};

export default Home;
