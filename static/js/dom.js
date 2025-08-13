// Collect DOM references - Refactored for new structure
(function () {
  const { App } = window;

  function byId(id) { return document.getElementById(id) || null; }

  function initializeDOMElements() {
    const d = App.domElements;

    // Individual Editor elements
    d.individualCanvas = byId('individual-canvas');
    d.individualPlaceholder = byId('individual-placeholder');
    d.individualPartInfo = byId('individual-part-info');
    d.individualFileSelect = byId('individual-file-select');
    
    // Color controls
    d.individualColor = byId('individual-color');
    d.individualHex = byId('individual-hex');
    d.individualColorsGrid = byId('individual-colors-grid');
    d.applyIndividualColor = byId('apply-individual-color');
    
    // Save controls
    d.partSaveName = byId('part-save-name');
    d.savePartBtn = byId('save-part-btn');
    d.exportPartPng = byId('export-part-png');
    d.saveStatus = byId('save-status');

    // Assembly tab elements
    d.assemblyCanvas = byId('assembly-canvas');
    d.assemblyPlaceholder = byId('assembly-placeholder');
    d.assemblyCharacterInfo = byId('assembly-character-info');

    d.assemblyBodySelect = byId('assembly-body-select');
    d.assemblyHeadSelect = byId('assembly-head-select');
    d.assemblyHandSelect = byId('assembly-hand-select');

    d.assemblyShowBody = byId('assembly-show-body');
    d.assemblyShowHead = byId('assembly-show-head');
    d.assemblyShowHand = byId('assembly-show-hand');

    d.refreshPartsBtn = byId('refresh-parts-btn');
    d.exportCharacterFinal = byId('export-character-final');
    d.characterExportName = byId('character-export-name');

    // General status
    d.statusMessage = byId('status-message');
  }

  function initializeTabNavigation() {
    // Tab navigation is handled inline in the HTML template
    // This function is kept for compatibility
  }

  App.initializeDOMElements = initializeDOMElements;
  App.initializeTabNavigation = initializeTabNavigation;
})();