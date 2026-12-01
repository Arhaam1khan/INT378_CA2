async function refreshDeployments() {
  try {
    const response = await fetch('/api/deployments', { credentials: 'same-origin' });
    if (!response.ok) return;
    const items = await response.json();
    for (const item of items) {
      const card = document.querySelector(`[data-id="${CSS.escape(item.id)}"]`);
      if (!card) continue;
      for (const key of ['branch', 'framework', 'stage', 'build', 'security', 'image', 'infrastructure', 'deployment', 'error', 'completed']) {
        const field = card.querySelector(`[data-field="${key}"]`);
        if (field && typeof item[key] === 'string') {
          field.textContent = item[key];
          if (key === 'error') field.hidden = !item[key];
        }
      }
      const badge = card.querySelector('.badge');
      if (badge) {
        badge.textContent = item.status;
        badge.className = `badge ${String(item.status).toLowerCase()}`;
      }
      if (item.url && /^https?:\/\//i.test(item.url) && !card.querySelector('[data-field="url"]')) {
        const link = document.createElement('a');
        link.className = 'app-link';
        link.dataset.field = 'url';
        link.href = item.url;
        link.target = '_blank';
        link.rel = 'noopener';
        link.textContent = 'Open deployed application ↗';
        card.append(link);
      }
    }
  } catch (_) {
    // Keep the last displayed state when the connection is temporarily unavailable.
  }
}

window.setInterval(refreshDeployments, 5000);
