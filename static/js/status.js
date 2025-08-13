// Status helper - Refactored with better styling
(function () {
  const { App } = window;

  function showStatus(message, level = 'info') {
    // Log to console
    console[level === 'error' ? 'error' : 'log'](`[Status:${level}] ${message}`);

    const el = App?.domElements?.statusMessage;
    if (el) {
      el.textContent = message;
      el.className = `status-message status-${level}`;
      
      // Auto-hide success messages after 3 seconds
      if (level === 'success') {
        setTimeout(() => {
          if (el.textContent === message) {
            el.className = 'status-message';
            el.textContent = 'Ready';
          }
        }, 3000);
      }
    }
  }

  // expose globally for all modules
  window.showStatus = showStatus;
  App.showStatus = showStatus;
})();