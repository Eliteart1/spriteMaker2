// Bootstraps everything on DOMContentLoaded
(function () {
  const { App } = window;

  document.addEventListener('DOMContentLoaded', () => {
    console.log('[Init] Starting sprite character builder...');

    App.initializeDOMElements();
    App.initializeTabNavigation();
    App.initializeIndividualEditor();
    App.initializeCharacterAssembly();
    App.setupSocketListeners();

    // Load part library on start
    App.loadPartLibrary();

    // Wait for socket connection before loading sprites
    if (App.socket.connected) {
      App.loadSourceSprites();
    } else {
      App.socket.once('connect', () => {
        console.log('[Init] Socket connected, loading source sprites...');
        App.loadSourceSprites();
      });
    }

    console.log('[Init] Initialization complete');
  });
})();