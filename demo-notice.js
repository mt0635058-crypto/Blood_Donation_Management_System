// Display a warning only on the explicitly configured public demo.
fetch("/api/health", {cache: "no-store"}).then(r => r.ok ? r.json() : null).then(data => {
  if (!data?.demo) return;
  const notice = document.createElement("div");
  notice.className = "demo-notice";
  notice.setAttribute("role", "note");
  notice.textContent = "Educational demo. Use fictional information only. Not for medical care or emergencies.";
  document.body.prepend(notice);
}).catch(() => {});
