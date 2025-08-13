// Character assembly - Refactored for hands instead of weapons
(function () {
  const { App, showStatus } = window;

  function initializeCharacterAssembly() {
    console.log('[Assembly] Initializing character assembly...');

    if (App.domElements.assemblyCanvas) {
      App.characterAssembly.canvas = App.domElements.assemblyCanvas;
      App.characterAssembly.ctx = App.domElements.assemblyCanvas.getContext('2d');
    }

    setupAssemblyEventListeners();

    console.log('[Assembly] Character assembly initialized');
  }

  function setupAssemblyEventListeners() {
    // Part selection
    ['body', 'head', 'hand'].forEach(partType => {
      const key = `assembly${partType.charAt(0).toUpperCase() + partType.slice(1)}Select`;
      const select = App.domElements[key];
      if (select) {
        select.addEventListener('change', (e) => {
          App.characterAssembly.selectedParts[partType] = e.target.value || null;
          console.log(`[Assembly] ${partType} selected:`, App.characterAssembly.selectedParts[partType]);
          requestAssemblyPreview();
          updateAssemblyInfo();
        });
      }
    });

    // Visibility controls
    ['body', 'head', 'hand'].forEach(partType => {
      const key = `assemblyShow${partType.charAt(0).toUpperCase() + partType.slice(1)}`;
      const checkbox = App.domElements[key];
      if (checkbox) {
        checkbox.addEventListener('change', (e) => {
          App.characterAssembly.visibility[partType] = e.target.checked;
          console.log(`[Assembly] ${partType} visibility:`, App.characterAssembly.visibility[partType]);
          requestAssemblyPreview();
        });
      }
    });

    // Controls
    if (App.domElements.refreshPartsBtn) {
      App.domElements.refreshPartsBtn.addEventListener('click', loadPartLibrary);
    }

    if (App.domElements.exportCharacterFinal) {
      App.domElements.exportCharacterFinal.addEventListener('click', exportFinalCharacter);
    }
  }

  function loadPartLibrary() {
    console.log('[Assembly] Loading part library...');
    showStatus('Loading part library...', 'info');
    App.socket.emit('get_part_library');
  }

  function updatePartDropdowns() {
    const { assemblyBodySelect, assemblyHeadSelect, assemblyHandSelect } = App.domElements;
    const { availableParts } = App.characterAssembly;

    // Body
    if (assemblyBodySelect) {
      assemblyBodySelect.innerHTML = '<option value="">-- No Body --</option>';
      (availableParts.bodies || []).forEach(part => {
        const opt = document.createElement('option');
        opt.value = part;
        opt.textContent = part;
        assemblyBodySelect.appendChild(opt);
      });
    }

    // Head
    if (assemblyHeadSelect) {
      assemblyHeadSelect.innerHTML = '<option value="">-- No Head --</option>';
      (availableParts.heads || []).forEach(part => {
        const opt = document.createElement('option');
        opt.value = part;
        opt.textContent = part;
        assemblyHeadSelect.appendChild(opt);
      });
    }

    // Hand
    if (assemblyHandSelect) {
      assemblyHandSelect.innerHTML = '<option value="">-- No Hand/Weapon --</option>';
      (availableParts.hands || []).forEach(part => {
        const opt = document.createElement('option');
        opt.value = part;
        opt.textContent = part;
        assemblyHandSelect.appendChild(opt);
      });
    }

    console.log('[Assembly] Part dropdowns updated');
  }

  function requestAssemblyPreview() {
    const request = {};
    const { selectedParts, visibility, canvas, ctx } = App.characterAssembly;
    const { assemblyPlaceholder } = App.domElements;

    for (const [type, name] of Object.entries(selectedParts)) {
      if (name && visibility[type]) request[type] = name;
    }

    if (Object.keys(request).length === 0) {
      if (ctx && canvas) {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        canvas.style.display = 'none';
        if (assemblyPlaceholder) assemblyPlaceholder.style.display = 'block';
      }
      return;
    }

    console.log('[Assembly] Requesting assembly preview:', request);
    showStatus('Generating character preview...', 'info');
    App.socket.emit('assemble_character_preview', request);
  }

  function displayAssemblyPreview(imageData) {
    const { canvas, ctx } = App.characterAssembly;
    const { assemblyPlaceholder } = App.domElements;
    if (!canvas || !ctx) return;

    const img = new Image();
    img.onload = function () {
      canvas.width = img.width;
      canvas.height = img.height;
      ctx.clearRect(0, 0, img.width, img.height);
      ctx.drawImage(img, 0, 0);

      canvas.style.display = 'block';
      if (assemblyPlaceholder) assemblyPlaceholder.style.display = 'none';

      console.log('[Assembly] Assembly preview displayed');
    };
    img.src = imageData;
  }

  function updateAssemblyInfo() {
    const infoEl = App.domElements.assemblyCharacterInfo;
    if (!infoEl) return;

    const selectedParts = Object.entries(App.characterAssembly.selectedParts)
      .filter(([_, part]) => part)
      .map(([type, part]) => `${type}: ${part}`);

    const info = selectedParts.length > 0
      ? `Character: ${selectedParts.join(', ')}`
      : 'No character assembled';

    infoEl.textContent = info;
  }

  function exportFinalCharacter() {
    const nameInput = App.domElements.characterExportName;
    const characterName = (nameInput?.value || '').trim();
    if (!characterName) {
      showStatus('Enter character name', 'error');
      return;
    }

    const selectedParts = Object.entries(App.characterAssembly.selectedParts)
      .filter(([_, part]) => part);

    if (selectedParts.length === 0) {
      showStatus('Select at least one part', 'error');
      return;
    }

    console.log('[Assembly] Exporting character:', characterName);
    showStatus('Exporting character...', 'info');

    App.socket.emit('export_final_character', {
      characterName,
      parts: App.characterAssembly.selectedParts
    });
  }

  // expose to App
  App.initializeCharacterAssembly = initializeCharacterAssembly;
  App.setupAssemblyEventListeners = setupAssemblyEventListeners;
  App.loadPartLibrary = loadPartLibrary;
  App.updatePartDropdowns = updatePartDropdowns;
  App.requestAssemblyPreview = requestAssemblyPreview;
  App.displayAssemblyPreview = displayAssemblyPreview;
  App.updateAssemblyInfo = updateAssemblyInfo;
  App.exportFinalCharacter = exportFinalCharacter;
  
  // Also expose to window for socket access
  window.updatePartDropdowns = updatePartDropdowns;
  window.displayAssemblyPreview = displayAssemblyPreview;
})();