// Public endpoint configuration only. Never put API keys, tokens or role maps here.
window.SRHR_CONFIG = {
  APPS_SCRIPT_URL: '', // Add only after the separately authenticated asset service is approved.
  PYTHON_API_URL: '',  // Do not expose a private Python origin to the browser.
  AUTH_API_URL: 'https://fieldinsight-access-proxy.samterrencekabatha.workers.dev'     // Cloudflare Worker origin, e.g. https://fieldinsight-access-proxy.<account>.workers.dev
};
