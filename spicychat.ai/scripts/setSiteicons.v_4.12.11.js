const SPICYCHAT_DOMAIN = "spicychat.ai";
const PIXELCHAT_DOMAIN = "pixelchat.ai";
const SECRETMATE_DOMAIN = "secretmate.ai";
const ADULTTIME_DOMAIN = "roleplay.adulttime.com";
const EVIL_ANGEL_DOMAIN = "roleplay.evilangel.com";
const ASG_MAX_DOMAIN = "roleplay.asgmax.com";
const SPICYCHAT_PAGES_DEV_DOMAIN = "spicychat-frontend.pages.dev";
const SECRETMATE_PAGES_DEV_DOMAIN = "secretmate.pages.dev";
const Localhost_DOMAIN = "localhost";

const SPICYCHAT_APPLICATION_ID = "spicychat";
const PIXELCHAT_APPLICATION_ID = "pixelchat";
const SECRETMATE_APPLICATION_ID = "secretmate";
const ADULTTIME_APPLICATION_ID = "adulttime_application";
const EVIL_ANGEL_APPLICATION_ID = "evil_angel";
const ASG_MAX_APPLICATION_ID = "asg_max";

const VERSION = "1.1.0"; // Update this version when icons are updated to bust cache and rename the folder to match the version

// List of icon sizes
const sizes = ["57x57", "72x72", "76x76", "114x114", "120x120", "144x144", "152x152", "180x180"];

const APPLICATION_DOMAIN_TO_ID = {
  [SPICYCHAT_DOMAIN]: SPICYCHAT_APPLICATION_ID,
  [PIXELCHAT_DOMAIN]: PIXELCHAT_APPLICATION_ID,
  [SECRETMATE_DOMAIN]: SECRETMATE_APPLICATION_ID,
  [ADULTTIME_DOMAIN]: ADULTTIME_APPLICATION_ID,
  [EVIL_ANGEL_DOMAIN]: EVIL_ANGEL_APPLICATION_ID,
  [ASG_MAX_DOMAIN]: ASG_MAX_APPLICATION_ID,
  [SPICYCHAT_PAGES_DEV_DOMAIN]: SPICYCHAT_APPLICATION_ID, // for Cloudflare Pages
  [SECRETMATE_PAGES_DEV_DOMAIN]: SECRETMATE_APPLICATION_ID, // for Cloudflare Pages
  [Localhost_DOMAIN]: SPICYCHAT_APPLICATION_ID, // for localhost
};

function getApplicationFromLocation() {
  const domain = window.location.hostname;
  for (const application of Object.entries(APPLICATION_DOMAIN_TO_ID)) {
    const [applicationDomain, applicationId] = application;
    if (domain.includes(applicationDomain)) {
      return applicationId;
    }
  }
  return undefined;
}

// NX-15673: non-production environments share one coloured icon set so tabs are
// easy to tell apart. Production keeps the per-brand icons. Staging and uat hosts
// start with a staging/uat alias (staging., uat., staging-external., main-uat.,
// staging.<project>.pages.dev, ...); release previews are
// release-vX.Y.Z.<project>.pages.dev aliases; dev hosts are localhost and the
// remaining *.pages.dev previews.
const STAGING_UAT_ICON_NAME = "purple";
const DEV_ICON_NAME = "yellow";

function isDevHostname(hostname) {
  return (
    hostname === "localhost" || hostname === "127.0.0.1" || hostname === "[::1]" || hostname.startsWith("dev.") || hostname.endsWith(".pages.dev")
  );
}

function isReleasePreviewHostname(hostname) {
  const labels = hostname.split(/[.-]/);
  return hostname.endsWith(".pages.dev") && labels[0] === "release";
}

// Staging/uat aliases are the leftmost host label matched as a whole value, so a
// dev preview whose branch slug merely contains "uat" or "staging"
// (fix-nx-8655-fix-uat-org-code.<project>.pages.dev) stays yellow.
function isStagingUatHostname(hostname) {
  const firstLabel = hostname.split(".")[0];
  return (
    firstLabel === "staging" ||
    firstLabel === "uat" ||
    firstLabel === "main-uat" ||
    firstLabel.startsWith("staging-") ||
    firstLabel.startsWith("uat-")
  );
}

function getEnvironmentIconName() {
  const hostname = window.location.hostname.toLowerCase();
  if (isStagingUatHostname(hostname) || isReleasePreviewHostname(hostname)) {
    return STAGING_UAT_ICON_NAME;
  }
  if (isDevHostname(hostname)) {
    return DEV_ICON_NAME;
  }
  return undefined;
}

const injectAppleTouchIcons = (applicationName) => {
  if (!applicationName) {
    return;
  }
  // Remove existing apple-touch-icon links to avoid duplicates
  document.querySelectorAll('link[rel="apple-touch-icon"]').forEach((el) => el.remove());

  // Add each icon size
  sizes.forEach((size) => {
    const link = document.createElement("link");
    link.rel = "apple-touch-icon";
    link.sizes = size;
    link.href = `/Assets/siteicons/${VERSION}/${applicationName}/apple-touch-icon-${size}.png`;
    document.head.appendChild(link);
  });

  // Add default icon (no size)
  const defaultLink = document.createElement("link");
  defaultLink.rel = "apple-touch-icon";
  defaultLink.href = `/Assets/siteicons/${VERSION}/${applicationName}/apple-touch-icon.png`;
  document.head.appendChild(defaultLink);
};

const injectFavicon = (applicationName) => {
  if (!applicationName) {
    return;
  }

  // Remove existing favicon links to avoid duplicates
  document.querySelectorAll('link[rel="icon"]').forEach((el) => el.remove());

  // Add favicon link
  const faviconLink = document.createElement("link");
  faviconLink.rel = "icon";
  faviconLink.type = "image/x-icon";
  faviconLink.href = `/Assets/siteicons/${VERSION}/${applicationName}/favicon.ico`;
  faviconLink.sizes = "32x32";
  document.head.appendChild(faviconLink);
};

// TEST-ONLY: e2e builds set data-site-test-override="enabled" on this script tag
// (from VITE_SITE_TEST_OVERRIDE), so the icons follow the e2e site switch:
// `?site=` first, then the site the app saved under "load-app-as". Mirrors
// client/common-core/src/infra/constants/siteTestOverride.ts.
const SITE_TEST_OVERRIDE_SITES = [SPICYCHAT_APPLICATION_ID, PIXELCHAT_APPLICATION_ID, SECRETMATE_APPLICATION_ID];

function getApplicationFromSiteTestOverride() {
  const script = document.currentScript;
  if (!script || script.dataset.siteTestOverride !== "enabled") {
    return undefined;
  }

  const requestedSite = (new URLSearchParams(window.location.search).get("site") || "").trim().toLowerCase();
  if (requestedSite === "auto") {
    return undefined;
  }
  if (SITE_TEST_OVERRIDE_SITES.includes(requestedSite)) {
    return requestedSite;
  }

  try {
    const storedSite = (localStorage.getItem("load-app-as") || "").toLowerCase();
    return SITE_TEST_OVERRIDE_SITES.includes(storedSite) ? storedSite : undefined;
  } catch {
    return undefined;
  }
}

// The e2e site override wins over the environment icon so e2e builds can still
// assert per-brand icons; it is inert outside e2e builds.
const iconName = getApplicationFromSiteTestOverride() || getEnvironmentIconName() || getApplicationFromLocation();

// set apple touch icons
injectAppleTouchIcons(iconName);

// set favicon
injectFavicon(iconName);
