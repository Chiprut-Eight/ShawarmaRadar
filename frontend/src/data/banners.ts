import type { BannerItem } from '../components/AdBanner';

export const SHAWARMA_AD_WHATSAPP_URL = `https://wa.me/972523445081?text=${encodeURIComponent(
  'שלום! הגעתי מ-ShawarmaRadar ואני מעוניין לשמוע על אפשרויות הפרסום באתר 🥙'
)}`;

// Bon Ta'am campaign paused for now; asset kept at /banners/bon-taam-tlv.jpg
// export const BON_TAAM_TLV_BANNER: BannerItem = {
//   imageUrl: '/banners/bon-taam-tlv.jpg',
//   altText: 'שווארמה בון טעם - אלנבי 56, תל אביב',
//   linkUrl: 'https://www.google.com/maps/search/?api=1&query=%D7%A9%D7%95%D7%95%D7%90%D7%A8%D7%9E%D7%94+%D7%91%D7%95%D7%9F+%D7%98%D7%A2%D7%9D+%D7%90%D7%9C%D7%A0%D7%91%D7%99+56+%D7%AA%D7%9C+%D7%90%D7%91%D7%99%D7%91',
// };

export const SHAWARMA_SELF_PROMO_BANNER: BannerItem = {
  imageUrl: '/banners/advertise-shawarmaradar.jpg',
  altText: 'גלו כמה משתלם לפרסם בשווארמה רדאר',
  linkUrl: SHAWARMA_AD_WHATSAPP_URL,
  ctaText: '',
};

export const TOP_ADVERTISER_BANNERS: BannerItem[] = [SHAWARMA_SELF_PROMO_BANNER];

export const BOTTOM_ADVERTISER_BANNERS: BannerItem[] = [SHAWARMA_SELF_PROMO_BANNER];

export const REGIONAL_DEFAULT_BANNERS: BannerItem[] = [SHAWARMA_SELF_PROMO_BANNER];
