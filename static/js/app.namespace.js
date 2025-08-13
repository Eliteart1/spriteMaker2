// Creates a single global namespace and shared state
(function () {
  const App = window.App || {};

  // Socket.IO (assumes <script src="/socket.io/socket.io.js"> loaded)
  App.socket = io();

  // Shared DOM refs holder
  App.domElements = {
    // Filled by initializeDOMElements()
  };

  // Shared data/state for sprite folders (not files)
  App.sourceSprites = { bodies: [], heads: [], hands: [] };

  App.characterAssembly = {
    canvas: null,
    ctx: null,
    availableParts: { bodies: [], heads: [], hands: [] },
    selectedParts: { body: null, head: null, hand: null },
    visibility: { body: true, head: true, hand: true }
  };

  App.individualEditor = {
    canvas: null,
    ctx: null,
    currentPartType: 'body',
    currentFolder: null,
    originalSprite: null,
    coloredSprite: null,
    selectedColorName: null,
    hasUnsavedChanges: false
  };

  window.App = App;
})();