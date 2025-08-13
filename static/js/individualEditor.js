// Individual sprite editor - Refactored without anchor placement
(function () {
  const { App, showStatus } = window;

  function initializeIndividualEditor() {
    console.log('[IndividualEditor] Initializing...');
    
    // Canvas setup
    if (App.domElements.individualCanvas) {
      App.individualEditor.canvas = App.domElements.individualCanvas;
      App.individualEditor.ctx = App.domElements.individualCanvas.getContext('2d');
    }

    // Set default part type
    App.individualEditor.currentPartType = 'body';

    setupIndividualEventListeners();
    console.log('[IndividualEditor] Initialized');
  }

  function setupIndividualEventListeners() {
    // Part type selection
    const partTypeBtns = document.querySelectorAll('.part-type-btn');
    partTypeBtns.forEach(btn => {
      btn.addEventListener('click', (e) => {
        partTypeBtns.forEach(b => b.classList.remove('active'));
        e.target.classList.add('active');
        App.individualEditor.currentPartType = e.target.dataset.part;
        updateFileDropdown();
        clearIndividualCanvas();
      });
    });

    // File selection
    const fileSelect = App.domElements.individualFileSelect;
    if (fileSelect) {
      fileSelect.addEventListener('change', (e) => {
        if (e.target.value) {
          loadIndividualSprite(e.target.value);
        }
      });
    }

    // Color controls
    const colorPicker = App.domElements.individualColor;
    const hexInput = App.domElements.individualHex;
    
    if (colorPicker && hexInput) {
      colorPicker.addEventListener('change', (e) => {
        hexInput.value = e.target.value;
      });

      hexInput.addEventListener('input', (e) => {
        if (/^#[0-9A-Fa-f]{6}$/.test(e.target.value)) {
          colorPicker.value = e.target.value;
        }
      });
    }

    // Preset colors
    const colorGrid = App.domElements.individualColorsGrid;
    if (colorGrid) {
      colorGrid.addEventListener('click', (e) => {
        if (e.target.classList.contains('color-item')) {
          const color = e.target.dataset.color;
          const name = e.target.dataset.name;
          
          if (colorPicker) colorPicker.value = color;
          if (hexInput) hexInput.value = color;
          
          App.individualEditor.selectedColorName = name;
          
          // Update selected state
          colorGrid.querySelectorAll('.color-item').forEach(item => {
            item.classList.remove('selected');
          });
          e.target.classList.add('selected');
        }
      });
    }

    // Apply color button
    const applyColorBtn = App.domElements.applyIndividualColor;
    if (applyColorBtn) {
      applyColorBtn.addEventListener('click', applyColorToSprite);
    }

    // Save part button
    const savePartBtn = App.domElements.savePartBtn;
    if (savePartBtn) {
      savePartBtn.addEventListener('click', saveIndividualPart);
    }

    // Export PNG button
    const exportPngBtn = App.domElements.exportPartPng;
    if (exportPngBtn) {
      exportPngBtn.addEventListener('click', exportPartAsPng);
    }
  }

  function updateFileDropdown() {
    const fileSelect = App.domElements.individualFileSelect;
    if (!fileSelect) {
      console.log('[IndividualEditor] File select element not found');
      return;
    }

    const partType = App.individualEditor.currentPartType || 'body';
    console.log(`[IndividualEditor] Updating dropdown for part type: ${partType}`);
    console.log('[IndividualEditor] Available sourceSprites:', App.sourceSprites);
    
    const sprites = App.sourceSprites[partType === 'body' ? 'bodies' : 
                                     partType === 'head' ? 'heads' : 'hands'] || [];

    fileSelect.innerHTML = '<option value="">-- Choose Sprite Folder --</option>';
    sprites.forEach(folder => {
      const option = document.createElement('option');
      option.value = folder;
      option.textContent = folder;
      fileSelect.appendChild(option);
    });

    console.log(`[IndividualEditor] Updated file dropdown for ${partType}: ${sprites.length} folders (${sprites.join(', ')})`);
  }

  function loadIndividualSprite(folderName) {
    const partType = App.individualEditor.currentPartType || 'body';
    console.log(`[IndividualEditor] Loading sprite from folder: ${folderName}`);
    
    showStatus(`Loading sprite from ${folderName}...`, 'info');
    
    App.socket.emit('load_individual_sprite', {
      partType: partType,
      folderName: folderName
    });

    App.individualEditor.currentFolder = folderName;
  }

  function displayOriginalSprite() {
    const { canvas, ctx, originalSprite } = App.individualEditor;
    const { individualPlaceholder } = App.domElements;
    
    if (!canvas || !ctx || !originalSprite) return;

    const img = new Image();
    img.onload = function() {
      canvas.width = img.width;
      canvas.height = img.height;
      ctx.clearRect(0, 0, img.width, img.height);
      ctx.drawImage(img, 0, 0);
      
      canvas.style.display = 'block';
      if (individualPlaceholder) {
        individualPlaceholder.style.display = 'none';
      }

      updateIndividualInfo();
    };
    img.src = originalSprite;
  }

  function applyColorToSprite() {
    const colorPicker = App.domElements.individualColor;
    const partType = App.individualEditor.currentPartType || 'body';
    const folderName = App.individualEditor.currentFolder;

    if (!folderName) {
      showStatus('Please select a sprite first', 'error');
      return;
    }

    const color = colorPicker?.value || '#FF0000';
    
    console.log(`[IndividualEditor] Applying color ${color} to ${folderName}`);
    showStatus('Applying color...', 'info');

    // Make sure we preserve the folder name
    App.individualEditor.currentFolder = folderName;

    App.socket.emit('color_individual_sprite', {
      partType: partType,
      folderName: folderName,
      color: color
    });
  }

  function drawIndividualPreview() {
    const { canvas, ctx, coloredSprite } = App.individualEditor;
    
    if (!canvas || !ctx || !coloredSprite) return;

    const img = new Image();
    img.onload = function() {
      canvas.width = img.width;
      canvas.height = img.height;
      ctx.clearRect(0, 0, img.width, img.height);
      ctx.drawImage(img, 0, 0);
      
      updateIndividualInfo();
      App.individualEditor.hasUnsavedChanges = true;
      updateSaveStatus();
    };
    img.src = coloredSprite;
  }

  function updateIndividualInfo() {
    const partInfo = App.domElements.individualPartInfo;
    if (partInfo) {
      const partType = App.individualEditor.currentPartType || 'none';
      const folder = App.individualEditor.currentFolder || 'none';
      partInfo.textContent = `Part: ${partType} - ${folder}`;
    }
  }

  function updateSaveStatus() {
    const saveStatus = App.domElements.saveStatus;
    if (saveStatus) {
      if (App.individualEditor.hasUnsavedChanges) {
        saveStatus.className = 'status-indicator status-unsaved';
        saveStatus.textContent = 'Unsaved changes';
      } else {
        saveStatus.className = 'status-indicator status-saved';
        saveStatus.textContent = 'Saved';
      }
    }
  }

  function saveIndividualPart() {
    const nameInput = App.domElements.partSaveName;
    const colorPicker = App.domElements.individualColor;
    const partType = App.individualEditor.currentPartType || 'body';
    const folderName = App.individualEditor.currentFolder;
    const coloredSprite = App.individualEditor.coloredSprite;

    console.log('[IndividualEditor] Attempting to save part:');
    console.log('  - partType:', partType);
    console.log('  - folderName:', folderName);
    console.log('  - partName:', nameInput?.value);
    console.log('  - hasColoredSprite:', !!coloredSprite);

    if (!nameInput || !nameInput.value.trim()) {
      showStatus('Please enter a part name', 'error');
      return;
    }

    if (!coloredSprite) {
      showStatus('Please apply a color first', 'error');
      return;
    }

    if (!folderName) {
      showStatus('Error: No source folder tracked. Please reload sprite and apply color again.', 'error');
      return;
    }

    const partName = nameInput.value.trim();
    const color = colorPicker?.value || '#FF0000';

    console.log(`[IndividualEditor] Saving part: ${partName} from folder: ${folderName}`);
    showStatus('Saving part...', 'info');

    App.socket.emit('save_individual_part', {
      partType: partType,
      partName: partName,
      folderName: folderName,
      color: color,
      spriteData: coloredSprite
    });
  }

  function exportPartAsPng() {
    const { canvas } = App.individualEditor;
    const nameInput = App.domElements.partSaveName;
    
    if (!canvas) {
      showStatus('No sprite to export', 'error');
      return;
    }

    const partName = nameInput?.value.trim() || 'sprite';
    
    canvas.toBlob((blob) => {
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${partName}.png`;
      a.click();
      URL.revokeObjectURL(url);
      
      showStatus('PNG exported', 'success');
    }, 'image/png');
  }

  function clearIndividualCanvas() {
    const { canvas, ctx } = App.individualEditor;
    const { individualPlaceholder } = App.domElements;
    
    if (canvas && ctx) {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      canvas.style.display = 'none';
    }
    
    if (individualPlaceholder) {
      individualPlaceholder.style.display = 'block';
    }

    App.individualEditor.originalSprite = null;
    App.individualEditor.coloredSprite = null;
    App.individualEditor.currentFolder = null;
    App.individualEditor.hasUnsavedChanges = false;
    
    updateIndividualInfo();
    updateSaveStatus();
  }

  // Expose functions
  App.initializeIndividualEditor = initializeIndividualEditor;
  App.displayOriginalSprite = displayOriginalSprite;
  App.drawIndividualPreview = drawIndividualPreview;
  App.updateIndividualInfo = updateIndividualInfo;
  App.updateFileDropdown = updateFileDropdown;
  
  // Also expose directly to window for socket access
  window.displayOriginalSprite = displayOriginalSprite;
  window.drawIndividualPreview = drawIndividualPreview;
  window.updateIndividualInfo = updateIndividualInfo;
  window.updateFileDropdown = updateFileDropdown;
})();