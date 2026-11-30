// The statistics stay blank until a real backend is connected.
// Later, set API_URL to your backend endpoint.
const API_URL = "";

async function loadCommunityStats() {
  if (!API_URL) return;

  const status = document.getElementById("stats-status");
  status.textContent = "Loading community statistics…";

  try {
    const response = await fetch(`${API_URL}/api/public/stats`);
    if (!response.ok) throw new Error("Could not load statistics");
    const stats = await response.json();

    document.getElementById("donations").textContent = formatNumber(stats.donationsCoordinated);
    document.getElementById("donors").textContent = formatNumber(stats.communityDonors);
    document.getElementById("hospitals").textContent = formatNumber(stats.hospitalPartners);
    document.getElementById("active-donors").textContent = formatNumber(stats.activeLocalDonors);
    status.textContent = "";
  } catch (error) {
    status.textContent = "Community statistics are temporarily unavailable.";
  }
}

function formatNumber(value) {
  return Number.isFinite(Number(value)) ? Number(value).toLocaleString("en-US") : "—";
}

loadCommunityStats();
/* ---------- Open Overview after blood request submission ---------- */

const pageParams = new URLSearchParams(window.location.search);

if (pageParams.get("openOverview") === "true") {
  session.loggedIn = true;
  session.name = "there";

  updateNav();
  openDashboard("overview");
}
