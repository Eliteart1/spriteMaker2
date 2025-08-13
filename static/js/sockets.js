// Socket.IO listeners - Refactored for new structure
(function () {
  const {
    App,
    showStatus,
    displayOriginalSprite,
    drawIndividualPreview,
    updateIndividualInfo,
    updateFileDropdown,
    updatePartDropdowns,
    displayAssemblyPreview
  } = window;

  function setupSocketListeners() {
    const socket = App.socket;
    console.log('[Socket] Setting up socket listeners...');

    // Connection
    socket.on('connect', () => {
      console.log('[Socket] Connected to server');
      showStatus('Connected to server', 'success');
    });

    socket.on('disconnect', () => {
      console.log('[Socket] Disconnected from server');
      showStatus('Disconnected from server', 'error');
    });

    // Source sprites (folders with anchors)
    socket.on('source_sprites_result', (data) => {
      console.log('[Socket] === SOURCE SPRITES RESULT ===');
      console.log('[Socket] Raw data received:', data);

      if (data.success) {
        App.sourceSprites = data.sprites;
        console.log('[Socket] Source sprites updated:', App.sourceSprites);

        updateFileDropdown();
        showStatus('Source sprites loaded', 'success');
      } else {
        console.error('[Socket] Failed to load source sprites:', data.error);
        showStatus('Failed to load source sprites: ' + (data.error || 'Unknown error'), 'error');
      }
    });

    // Individual sprite loading
    socket.on('individual_sprite_loaded', (data) => {
      console.log('[Socket] Individual sprite loaded result:', data);
      if (data.success) {
        App.individualEditor.originalSprite = data.image;
        
        // Preserve the folder name from the response
        if (data.folderName) {
          App.individualEditor.currentFolder = data.folderName;
          console.log('[Socket] Preserved folder name:', data.folderName);
        }
        
        displayOriginalSprite();
        console.log('[Socket] Individual sprite loaded successfully');
        showStatus('Sprite loaded - apply a color to continue', 'success');
      } else {
        console.error('[Socket] Failed to load sprite:', data.error);
        showStatus(`Failed to load sprite: ${data.error}`, 'error');
      }
    });

    // Colored sprite
    socket.on('individual_sprite_colored', (data) => {
      console.log('[Socket] Individual sprite colored result:', data);
      if (data.success) {
        App.individualEditor.coloredSprite = data.image;
        
        // Preserve the folder name from the response
        if (data.folderName) {
          App.individualEditor.currentFolder = data.folderName;
          console.log('[Socket] Preserved folder name:', data.folderName);
        }

        drawIndividualPreview();
        updateIndividualInfo();

        console.log('[Socket] Individual sprite colored successfully');
        showStatus('✅ Color applied! You can now save this part', 'success');
      } else {
        console.error('[Socket] Failed to apply color:', data.error);
        showStatus(`Failed to apply color: ${data.error}`, 'error');
      }
    });

    // Individual part saved
    socket.on('individual_part_saved', (data) => {
      if (data.success) {
        App.individualEditor.hasUnsavedChanges = false;
        const el = App.domElements.saveStatus;
        if (el) {
          el.className = 'status-indicator status-saved';
          el.textContent = 'Saved';
        }
        console.log('[Socket] Individual part saved:', data.partName);
        showStatus(`Part saved: ${data.partName}`, 'success');
        
        // Clear the part name input for next save
        const nameInput = App.domElements.partSaveName;
        if (nameInput) {
          nameInput.value = '';
        }
      } else {
        const el = App.domElements.saveStatus;
        if (el) {
          el.className = 'status-indicator status-error';
          el.textContent = 'Save failed';
        }
        showStatus(`Failed to save part: ${data.error}`, 'error');
      }
    });

    // Character Assembly
    socket.on('part_library_result', (data) => {
      if (data.success) {
        App.characterAssembly.availableParts = data.parts;
        updatePartDropdowns();
        console.log('[Socket] Part library loaded:', App.characterAssembly.availableParts);
        showStatus('Part library loaded', 'success');
      } else {
        showStatus('Failed to load part library', 'error');
      }
    });

    socket.on('assembly_preview_result', (data) => {
      if (data.success) {
        displayAssemblyPreview(data.image);
        showStatus('Assembly preview updated', 'success');
      } else {
        showStatus(`Assembly error: ${data.error}`, 'error');
      }
    });

    socket.on('final_character_exported', (data) => {
      if (data.success) {
        console.log('[Socket] Final character exported:', data.characterName);
        showStatus(`Character exported: ${data.characterName}`, 'success');
        
        // Clear the character name input
        const nameInput = App.domElements.characterExportName;
        if (nameInput) {
          nameInput.value = '';
        }
      } else {
        showStatus(`Export failed: ${data.error}`, 'error');
      }
    });

    console.log('[Socket] Socket listeners setup complete');
  }

  App.setupSocketListeners = setupSocketListeners;
})();