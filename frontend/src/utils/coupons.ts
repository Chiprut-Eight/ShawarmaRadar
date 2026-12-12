/**
 * Active navigation coupon campaigns for main-page advertisers.
 * Match by business name substring (e.g., "בון טעם") or exact restaurant ID.
 */
export interface CouponCampaign {
  matchName: string;
  couponTextHe: string;
  couponTextEn: string;
}

const ACTIVE_NAVIGATION_COUPONS: CouponCampaign[] = [
  // Example for main-page banner advertiser (uncomment or add businesses with active coupon add-on):
  // {
  //   matchName: 'שווארמה בון טעם',
  //   couponTextHe: 'הציגו מסך זה בקופה וקבלו פחית שתייה מתנה ברכישת מנה!',
  //   couponTextEn: 'Show this screen at the register for a free drink with your meal!'
  // }
];

export function getActiveNavigationCoupon(restaurantName: string): CouponCampaign | undefined {
  return ACTIVE_NAVIGATION_COUPONS.find((c) => restaurantName.includes(c.matchName));
}
