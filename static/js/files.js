// File management - Refactored for sprite folders
(function () {
  const { App, showStatus } = window;

  function loadSourceSprites() {
    console.log('[Files] Loading source sprites...');
    showStatus('Loading source sprites...', 'info');
    App.socket.emit('get_source_sprites');
  }

  // Compatibility wrapper for old function name
  function loadSourceFiles() {
    loadSourceSprites();
  }

  App.loadSourceSprites = loadSourceSprites;
  App.loadSourceFiles = loadSourceFiles; // Keep for compatibility
  App.updateFileDropdown = () => {
    // This is now handled in individualEditor.js
    // Kept as no-op for compatibility
  };
})();