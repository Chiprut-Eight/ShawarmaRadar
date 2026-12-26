import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { MapPin, Navigation, Trophy } from 'lucide-react';
import './RegionalDashboard.css';
import { getRegionalRankings, getBundledRegionalRankings, type Restaurant } from '../services/firebase';
import { buildRestaurantListJsonLd, usePageSeo } from '../utils/seo';
import NavigationModal from '../components/NavigationModal';
import OpeningHoursLine from '../components/OpeningHoursLine';
import { RateRowChip } from '../components/RateBusinessButton';
import AdBanner, { type BannerItem } from '../components/AdBanner';
import { REGIONAL_DEFAULT_BANNERS } from '../data/banners';

const RegionalDashboard: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { t, i18n } = useTranslation();
  
  const [restaurants, setRestaurants] = useState<Restaurant[]>(() => getBundledRegionalRankings(id || 'center'));
  const [selectedRestaurant, setSelectedRestaurant] = useState<Restaurant | null>(null);

  // Regional Advertiser Banners per region (if empty for a region, displays the default placeholder banner)
  const regionalAdvertiserBanners: Record<string, BannerItem[]> = {
    north: [],
    center: [],
    south: [],
    sharon: [],
    shfela: [],
  };

  const defaultRegionalBanner: BannerItem[] = REGIONAL_DEFAULT_BANNERS;

  const activeRegionalBanners =
    id && regionalAdvertiserBanners[id] && regionalAdvertiserBanners[id].length > 0
      ? regionalAdvertiserBanners[id]
      : defaultRegionalBanner;

  const regionNameMap: Record<string, string> = {
    north: t('region_north'),
    center: t('region_center'),
    south: t('region_south'),
    sharon: t('region_sharon'),
    shfela: t('region_shfela'),
  };

  const currentRegionName = id ? regionNameMap[id] : '';

  usePageSeo({
    title:
      i18n.language === 'he'
        ? `השווארמיות המומלצות באזור ${currentRegionName} | ShawarmaRadar`
        : `Best Shawarma in ${currentRegionName} | ShawarmaRadar`,
    description:
      i18n.language === 'he'
        ? `טבלת דירוג השווארמיות המובילות באזור ${currentRegionName} — עדכון יומי חי לפי גוגל, וולט, תן ביס וניתוח ביקורות.`
        : `Daily live ranking of top shawarma spots in ${currentRegionName}.`,
    path: `/region/${id || 'center'}`,
    jsonLd: buildRestaurantListJsonLd({
      name: `השווארמיות המומלצות באזור ${currentRegionName}`,
      description: `דירוג השווארמיות באזור ${currentRegionName} לפי ShawarmaRadar`,
      path: `/region/${id || 'center'}`,
      restaurants,
    }),
  });

  useEffect(() => {
    if (!id) return;
    let cancelled = false;

    const fetchRegionalRankings = async () => {
      try {
        const data = await getRegionalRankings(id);
        if (!cancelled && data && data.length > 0) {
          setRestaurants(data);
        }
      } catch (error) {
        console.error('Failed to fetch regional rankings:', error);
      }
    };

    void fetchRegionalRankings();
    const interval = setInterval(() => {
      void fetchRegionalRankings();
    }, 60000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, [id]);

  const localKing = restaurants.length > 0 ? restaurants[0] : null;

  return (
    <div className="regional-container" dir={i18n.language === 'he' ? 'rtl' : 'ltr'}>
      <h2 className="region-title" style={{textAlign: 'center', marginBottom: '20px', fontSize: '2em', fontWeight: 'bold'}}>
        <MapPin className="region-icon" style={{display: 'inline-block', verticalAlign: 'middle', marginLeft: '8px'}} />
        {currentRegionName}
      </h2>

      {/* Local King Radar Section */}
      <div className="king-radar-container">
        <h2 className="king-radar-title">{t('region_king_title')}</h2>
        
        {localKing ? (
          <div
            className="radar-display clickable-radar"
            onClick={() => setSelectedRestaurant(localKing)}
            title={t('click_to_navigate')}
          >
            <div className="radar-sweep"></div>
            {localKing.national_rank && (
              <div className="nearme-king-badges" style={{ zIndex: 2 }}>
                <span className="national-rank-pill">
                  <Trophy size={13} />
                  {t('national_table_place', { rank: localKing.national_rank })}
                </span>
              </div>
            )}
            <div className="king-radar-name">{localKing.name}</div>
            {localKing.address && localKing.address !== localKing.city ? (
               <div className="king-radar-address">{localKing.city} • {localKing.address}</div>
            ) : (
               <div className="king-radar-address">{localKing.city}</div>
            )}
            <OpeningHoursLine openingHours={localKing.opening_hours} variant="radar" />
            <div className="king-radar-score">{localKing.bayesian_average.toFixed(1)}%</div>
            <div className="radar-nav-cta" style={{ zIndex: 2 }}>
              <Navigation size={14} />
              <span>{t('click_to_navigate')}</span>
            </div>
            <RateRowChip restaurant={localKing} variant="radar" />
          </div>
        ) : (
          <div className="radar-display">
            <div className="radar-sweep"></div>
            <div>{t('region_no_data')}</div>
          </div>
        )}
      </div>

      {/* Regional Dedicated Banner — Directly below the Regional King and above the Leaderboard Table */}
      <AdBanner banners={activeRegionalBanners} rotationInterval={5000} />

      <div className="signals-panel" style={{marginTop: '30px'}}>
        <h2 className="signals-section-title">{t('region_leaders')} {currentRegionName}</h2>
          
          {restaurants.slice(1).map((place, idx) => (
            <div
              className="signal-card clickable-card"
              key={place.id}
              onClick={() => setSelectedRestaurant(place)}
            >
              <div className="signal-icon-box">
                #{idx + 2}
              </div>
              
              <div className="signal-content">
                <div className="signal-title-row">
                  <h3>{place.name}</h3>
                </div>
                <p className="signal-sub">
                  {place.city} {place.address && place.address !== place.city ? `• ${place.address}` : ''}
                </p>
                <OpeningHoursLine openingHours={place.opening_hours} variant="card" />
                {place.national_rank && (
                  <div className="signal-meta-badges">
                    <span className="national-rank-tag">
                      🏆 #{place.national_rank} {t('in_israel_short')}
                    </span>
                  </div>
                )}
              </div>

              <div className="signal-graph hide-mobile">
                <svg viewBox="0 0 100 30" className="sparkline green">
                  <polyline points="0,20 20,20 30,10 40,25 50,15 60,5 70,15 80,10 90,20 100,10" />
                </svg>
              </div>

              <div className="signal-end-col">
                <div className="signal-score">
                   {place.bayesian_average.toFixed(1)}%
                </div>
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
          
          {!localKing && restaurants.length <= 1 && (
             <div style={{color: '#888', textAlign: 'center', padding: '2rem'}}>{t('region_no_more_data')}</div>
          )}
        </div>

      <NavigationModal
        restaurant={selectedRestaurant}
        onClose={() => setSelectedRestaurant(null)}
      />
    </div>
  );
};

export default RegionalDashboard;
