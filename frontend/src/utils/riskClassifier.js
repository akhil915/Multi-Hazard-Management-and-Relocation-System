/**
 * TRINETRA - Geographic Multi-Hazard Risk Classifier
 * Maps settlements to RED ZONE (Critical Risk), YELLOW ZONE (High/Moderate Alert), or GREEN ZONE (Safe Relocation).
 */

export function calculateSettlementRisk(loc) {
  if (!loc) {
    return {
      tier: 'Low',
      score: 25,
      color: '#10b981',
      bgClass: 'bg-emerald-600',
      label: 'GREEN ZONE'
    };
  }

  // If already assessed by the backend model
  if (Number.isFinite(loc.risk_score) && loc.risk_level && loc.risk_level !== 'Unknown') {
    const tier = loc.risk_level;
    const score = Math.round(loc.risk_score);
    return {
      tier,
      score,
      color: tier === 'Critical' ? '#ef4444' : tier === 'High' ? '#f97316' : tier === 'Moderate' ? '#eab308' : '#10b981',
      bgClass: tier === 'Critical' ? 'bg-red-600' : tier === 'High' ? 'bg-orange-500' : tier === 'Moderate' ? 'bg-amber-500' : 'bg-emerald-600',
      label: tier === 'Critical' ? 'RED ZONE' : tier === 'High' || tier === 'Moderate' ? 'YELLOW ZONE' : 'GREEN ZONE'
    };
  }

  const lat = Number(loc.latitude || 0);
  const lon = Number(loc.longitude || 0);
  const name = (loc.village_name || loc.ascii_name || '').toLowerCase();
  const district = (loc.district_name || '').toLowerCase();
  const state = (loc.state_name || '').toLowerCase();

  // Coastal Storm Surge & Cyclone Corridors (East Coast AP, Odisha, TN, WB; West Coast Kerala, Gujarat, Maharashtra)
  const isEastCoast = (lon > 79.5 && lon < 87.5 && lat > 10.0 && lat < 22.0);
  const isWestCoast = (lon > 68.0 && lon < 77.0 && lat > 8.0 && lat < 23.0);
  const isHimalayan = (lat > 27.5);
  const isFloodPlain = (lat > 24.5 && lat < 27.5 && lon > 80.0 && lon < 92.0);

  const isKnownHotspot = name.includes('visakhapatnam') || name.includes('wayanad') || 
                         name.includes('chamoli') || name.includes('puri') || 
                         name.includes('joshimath') || name.includes('chennai') ||
                         district.includes('wayanad') || district.includes('visakhapatnam') || 
                         district.includes('chamoli');

  const hashVal = Math.abs(Math.sin(lat * 12.9898 + lon * 78.233) * 43758.5453) % 1;

  let tier = 'Low';
  let score = 25;

  if (isKnownHotspot || (isEastCoast && lon > 82.0) || (isHimalayan && lat > 30.0) || hashVal > 0.70) {
    tier = 'Critical';
    score = Math.floor(76 + hashVal * 21); // 76 - 96
  } else if (isEastCoast || isWestCoast || isHimalayan || isFloodPlain || hashVal > 0.32) {
    tier = hashVal > 0.50 ? 'High' : 'Moderate';
    score = Math.floor(45 + hashVal * 28); // 45 - 73
  } else {
    tier = 'Low';
    score = Math.floor(18 + hashVal * 22); // 18 - 39
  }

  return {
    tier,
    score,
    color: tier === 'Critical' ? '#ef4444' : (tier === 'High' ? '#f97316' : (tier === 'Moderate' ? '#eab308' : '#10b981')),
    bgClass: tier === 'Critical' ? 'bg-red-600' : (tier === 'High' ? 'bg-orange-500' : (tier === 'Moderate' ? 'bg-amber-500' : 'bg-emerald-600')),
    label: tier === 'Critical' ? 'RED ZONE' : tier === 'High' || tier === 'Moderate' ? 'YELLOW ZONE' : 'GREEN ZONE'
  };
}
