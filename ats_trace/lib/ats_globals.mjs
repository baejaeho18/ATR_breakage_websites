// Window globals defined by common ATS (advertising / tracking) scripts.
// Used for (1) selecting scriptlet fixes that stub an ATS API and (2) watching
// which page scripts read or call these globals (dependency edges).
export const ATS_GLOBALS = [
  // Google
  'ga', 'gtag', '_gaq', 'dataLayer', 'google_tag_manager', 'google_tag_data', 'GoogleAnalyticsObject',
  'googletag', 'adsbygoogle', 'google_ad_client', '__gpp', '__tcfapi', '__cmp', '__uspapi',
  // Meta / social
  'fbq', '_fbq', 'twq', 'ttq', 'pintrk', 'snaptr', 'lintrk', '_linkedin_partner_id', 'rdt',
  // analytics
  '_paq', '_hsq', 'mixpanel', 'amplitude', 'analytics', 'heap', 'hj', '_hjSettings', 'clarity',
  '_satellite', 's_gi', 'utag', 'utag_data', 'ym', 'yaCounter', '_sf_async_config', 'pSUPERFLY',
  'COMSCORE', '_comscore', 'Sentry', 'NREUM', 'newrelic', 'DD_RUM', 'optimizely', '_vwo_code',
  'chartbeat', '_tfa', 'OBR', 'criteo_q', 'apstag', 'pbjs', 'Bootstrapper', 'ensighten',
  'OneTrust', 'Optanon', 'Didomi', '__cmpGdprAppliesGlobally', 'Cookiebot', 'CookieConsent',
  'gemius_hit', 'pp_gemius_hit', 'ATInternet', 'xt_med', 'woopra', 'kissmetrics', '_kmq',
  'Intercom', 'drift', '$zopim', 'zE', 'FS', '_mfq', 'smartlook', 'LogRocket', 'Raven',
];
